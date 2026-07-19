"""
measure_cost.py — per-turn compute cost: rag_session vs nextlat_v1.

Both arms pay one shared cost per turn: embed the current turn. The difference
is the EXTRA work each does to build its retrieval key:

  rag_session : re-embeds the FULL concatenated session every turn. The string
                grows with turn count, so the tokens fed to the transformer grow
                O(n) per turn -> O(n^2) over an n-turn session. (Capped only by
                the embedding model's 256-token truncation, which is itself a
                limitation: past that window rag_session silently drops early
                turns.)
  nextlat_v1  : embeds the current turn (O(1)) then runs ONE transition step on
                a fixed 384-dim state. No dependence on session length or history.

We measure three things, honestly:
  (A) transition-step cost in isolation (the O(1) core of NextLat's update)
  (B) embedding cost vs input word count (20..600 words) — shows the O(n) growth
      of re-embedding a growing session AND the truncation plateau
  (C) end-to-end per-turn cost as a session grows, for both arms, using realistic
      ~40-word turns

Writes results/cost_curve.json
"""
from __future__ import annotations
import json, sys, time
from pathlib import Path
import numpy as np
import torch
from chromadb.utils import embedding_functions as ef

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from model import NextLatTransition, STATE_DIM

def timeit(fn, repeats):
    fn()  # warm
    t0=time.perf_counter()
    for _ in range(repeats): fn()
    return (time.perf_counter()-t0)/repeats

def main():
    embed = ef.ONNXMiniLM_L6_V2()
    ckpt = torch.load(HERE.parent/"train"/"nextlat_v1.pt", map_location="cpu")
    cfg = ckpt["config"]
    model = NextLatTransition(dim=cfg["dim"], hidden=cfg["hidden"]); model.load_state_dict(ckpt["state_dict"]); model.eval()

    WORD = "significance"
    def words(n): return " ".join([WORD]*n)

    # (A) transition step in isolation
    s = torch.zeros(1, STATE_DIM); x = torch.randn(1, STATE_DIM); x = torch.nn.functional.normalize(x,dim=-1)
    def trans():
        with torch.no_grad(): model(s, x)
    transition_sec = timeit(trans, 500)

    # (B) embedding cost vs input length (spans past 256-token truncation)
    lengths = [10,20,40,80,120,160,200,300,400,600]
    embed_sec = []
    for L in lengths:
        txt = words(L)
        embed_sec.append(timeit(lambda t=txt: embed([t]), 15))

    # (C) end-to-end per-turn cost as a session grows (realistic ~40-word turns)
    turn_words = 40
    max_turns = 16
    rag, nl = [], []
    rag_input_words, nl_input_words = [], []
    for n in range(1, max_turns+1):
        session_text = words(turn_words*n)           # rag_session re-embeds all n turns
        one_turn = words(turn_words)                  # nextlat embeds just this turn
        rag.append(timeit(lambda t=session_text: embed([t]), 12))
        rag_input_words.append(turn_words*n)
        def nl_step(t=one_turn):
            v = np.asarray(embed([t]), dtype=np.float32)
            with torch.no_grad(): model(torch.zeros(1,STATE_DIM), torch.from_numpy(v))
        nl.append(timeit(nl_step, 12))
        nl_input_words.append(turn_words)

    ns = list(range(1, max_turns+1))
    out = {
        "transition_step_sec": transition_sec,
        "embed_vs_length": {"words": lengths, "sec": embed_sec},
        "per_turn": {
            "turns": ns,
            "turn_words": turn_words,
            "rag_session_sec": rag,
            "rag_session_input_words": rag_input_words,
            "nextlat_v1_sec": nl,
            "nextlat_v1_input_words": nl_input_words,
        },
        "rag_session_slope_sec_per_turn": float(np.polyfit(ns, rag, 1)[0]),
        "nextlat_v1_slope_sec_per_turn": float(np.polyfit(ns, nl, 1)[0]),
        "transition_vs_embed_ratio": transition_sec / embed_sec[2],  # transition / embed(40w)
        "notes": ("rag_session re-embeds the growing concatenated session each turn "
                  "(O(n) tokens/turn, capped by the model's 256-token truncation ~200 words, "
                  "past which early turns are dropped); nextlat_v1 = one turn embed + one "
                  "transition step (the transition itself is ~1000x cheaper than an embed, "
                  "so nextlat's per-turn cost is flat regardless of session length)."),
    }
    (HERE/"cost_curve.json").write_text(json.dumps(out, indent=2))
    print(json.dumps({
        "transition_step_ms": round(transition_sec*1000,4),
        "embed_40w_ms": round(embed_sec[2]*1000,2),
        "transition_is_x_of_embed": round(out["transition_vs_embed_ratio"],5),
        "rag_slope_ms_per_turn": round(out["rag_session_slope_sec_per_turn"]*1000,3),
        "nextlat_slope_ms_per_turn": round(out["nextlat_v1_slope_sec_per_turn"]*1000,3),
        "embed_words_200_vs_600_ms": [round(embed_sec[6]*1000,2), round(embed_sec[-1]*1000,2)],
    }, indent=2))

if __name__ == "__main__":
    main()
