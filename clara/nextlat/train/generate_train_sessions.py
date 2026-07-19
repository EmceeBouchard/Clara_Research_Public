"""
generate_train_sessions.py — build the held-out NextLat training sessions.

Uses the repo's own generate_probe_scripts.generate() over the real corpus
topics to produce drift-style sessions, then GUARANTEES they are disjoint from
the 288 eval probe sessions (probes/probe_sessions.json):

  - eval set is seed 17, drift {0,1,3,6}. We use seeds 100..107 and drift 0..8.
  - every candidate session's content signature (target_doc_id + ordered turn
    texts) is checked against the eval signatures; any collision is dropped.
  - session ids carry the seed so they can never collide with eval ids.

Writes train/train_sessions.json  (~4.9k sessions).
"""
from __future__ import annotations
import json, sys, importlib.util
from pathlib import Path

HERE = Path(__file__).resolve().parent
CP = HERE.parents[1] / "context_probes"          # clara/context_probes
CORPUS = CP / "probes" / "corpus_facts.json"
EVAL = CP / "probes" / "probe_sessions.json"
GEN = CP / "probes" / "generate_probe_scripts.py"

SEEDS = list(range(100, 108))
DRIFTS = [0, 1, 2, 3, 4, 5, 6, 7, 8]

# real-topic drift questions (the committed DRIFT_TOPIC_TEXT only covers the 15
# synthetic topics; these mirror the map used to build the real eval set in PR#44)
REAL_DRIFT = {
 "ai_infrastructure": "How do you think about GPU memory versus throughput when serving a local model?",
 "showbusiness": "What makes a stage production's tech rehearsal run smoothly?",
 "creative_writing": "How do you keep a narrator's voice consistent across a long piece?",
 "humor_theory": "Why does the rule of three work so reliably in a joke's structure?",
 "ai_general": "Where do you draw the line between fine-tuning and prompt engineering?",
 "sophimatics": "How should a weighting layer balance recency against significance?",
 "geopolitics": "What shifts a regional trade dispute into a broader alignment question?",
 "clara_ai": "How should a personal assistant decide what to surface unprompted?",
 "business_strategy": "When is a moat about distribution rather than the product itself?",
 "technical": "What's your heuristic for when to add a cache versus fix the query?",
 "philosophy": "Does personal identity survive gradual replacement of its parts?",
 "web_design": "How do you decide grid breakpoints for a content-dense layout?",
}

def sig(s):
    return (s["target_doc_id"], tuple(t["text"] for t in s["turns"]))

def main():
    spec = importlib.util.spec_from_file_location("genp", GEN)
    genp = importlib.util.module_from_spec(spec); spec.loader.exec_module(genp)
    genp.DRIFT_TOPIC_TEXT = {**genp.DRIFT_TOPIC_TEXT, **REAL_DRIFT}

    corpus = json.loads(CORPUS.read_text())
    eval_sigs = {sig(s) for s in json.loads(EVAL.read_text())}
    eval_ids = {s["session_id"] for s in json.loads(EVAL.read_text())}

    out, seen = [], set()
    for seed in SEEDS:
        for s in genp.generate(corpus, DRIFTS, seed=seed):
            g = sig(s)
            if g in eval_sigs or g in seen:
                continue
            seen.add(g)
            s["session_id"] = f"train_{seed}_{s['target_doc_id']}_d{s['drift_distance']}"
            out.append(s)

    # hard guarantees
    train_sigs = {sig(s) for s in out}
    assert not (train_sigs & eval_sigs), "LEAKAGE: train/eval signature overlap"
    assert not ({s["session_id"] for s in out} & eval_ids), "LEAKAGE: id overlap"

    (HERE / "train_sessions.json").write_text(json.dumps(out))
    print(f"wrote {len(out)} held-out training sessions "
          f"(0 overlap with {len(eval_sigs)} eval probes)", file=sys.stderr)

if __name__ == "__main__":
    main()
