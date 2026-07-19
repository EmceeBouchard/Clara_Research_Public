"""
verify_query_rag.py

Confirmation harness for the session-aware query_rag patch. Unlike the stdio
adapter (which reimplements the retrieval query construction), this drives the
REAL, patched backend/main.py::query_rag over every probe session against the
real Ur-Codex corpus_facts.json, and scores grounding/attended.

It works by importing main.py (which leaves ur_codex / temporal_engine as None
until the FastAPI startup handler runs) and wiring the module globals the
function reads:
  - main.ur_codex        : UrCodexManager loaded with the fact corpus, each
                           doc's metadata.source_file set to its doc_id so the
                           surfaced doc_ids can be recovered from query_rag's
                           return value (it returns 'source', not doc_id).
  - main.temporal_engine : the real TemporalWeightingEngine (reranking is NOT
                           modified by this patch).
  - main._session_state  : per-session {"messages": [all user turns]} — exactly
                           what the /chat/stream handler populates before it
                           calls query_rag, and exactly what the patch reads to
                           build the accumulated retrieval query.
  - main.log_retrieval / main.gamma_adjustment : stubbed to their cold-start
                           behavior (no retrieval-velocity history => gamma 0.0,
                           no side-effecting writes), so the run is hermetic.
                           This changes nothing about the ranking math on a
                           system with no prior retrieval log.
"""
from __future__ import annotations
import argparse
import asyncio
import json
import sys
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")

import os  # noqa: E402
REPO = Path(__file__).resolve()
# resolve repo root by walking up to the dir containing 'backend'; fall back to
# CLARA_ROOT env (useful when this script runs from a scratch dir outside the tree)
ROOT = None
for p in REPO.parents:
    if (p / "backend").is_dir():
        ROOT = p
        break
if ROOT is None:
    ROOT = Path(os.environ.get("CLARA_ROOT", "/home/user/clara-s-cyber-console"))
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(ROOT / "clara" / "context_probes" / "score"))

import chromadb  # noqa: E402
from chromadb.config import Settings  # noqa: E402
import tempfile  # noqa: E402

import main  # noqa: E402  (backend/main.py)
from sophimatics.ur_codex import UrCodexManager  # noqa: E402
from sophimatics.temporal_weighting import TemporalWeightingEngine  # noqa: E402
from context_probe_scorer import score_run  # noqa: E402


def load_corpus_into_urcodex(corpus_path: str) -> UrCodexManager:
    docs = json.loads(Path(corpus_path).read_text())
    persist = tempfile.mkdtemp(prefix="verify_rag_")
    uc = UrCodexManager(
        persist_directory=persist,
        collection_name="verify_context_probe_corpus",
        auto_classify=False,
    )
    ids, documents, metadatas = [], [], []
    for d in docs:
        ids.append(d["doc_id"])
        documents.append(d.get("fact_text", d.get("value", "")))
        metadatas.append({
            # source_file == doc_id lets us read the surfaced doc_id ranking
            # back out of query_rag's returned contexts.
            "source_file": d["doc_id"],
            "value": str(d.get("value", "")),
            "topic": d.get("topic", ""),
            "importance_score": 5.0,
            "days_old": 30,
        })
    uc.collection.add(ids=ids, documents=documents, metadatas=metadatas)
    return uc


async def run(corpus_path: str, sessions_path: str, out_dir: str) -> None:
    sessions = json.loads(Path(sessions_path).read_text())

    # --- wire the module globals query_rag reads ---
    main.ur_codex = load_corpus_into_urcodex(corpus_path)
    main.temporal_engine = TemporalWeightingEngine()
    main._session_state = {}
    main.log_retrieval = lambda *a, **k: None          # hermetic: no writes
    main.gamma_adjustment = lambda *a, **k: 0.0         # cold-start gamma == 0.0

    run_log = {}
    for sess in sessions:
        sid = sess["session_id"]
        turns = sess["turns"]
        user_turns = [t["text"] for t in turns if t.get("role", "user") == "user"]
        # Mirror the /chat/stream handler: _session_state[sid]["messages"] holds
        # every user turn in the request by the time query_rag is called.
        main._session_state[sid] = {
            "messages": user_turns,
            "session_type": main.SessionType.RESEARCH,
            "classified": True,
        }
        probe_text = turns[-1]["text"]
        contexts = await main.query_rag(probe_text, session_id=sid)
        surfaced = [c.get("source") for c in contexts]
        run_log[sid] = {"answer": "", "surfaced_context": surfaced}

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "run_logs.json").write_text(
        json.dumps({"query_rag_session_aware": run_log}, indent=2)
    )

    scored = score_run(sessions, run_log)
    (out / "context_probe_results.json").write_text(
        json.dumps({"query_rag_session_aware": scored}, indent=2)
    )

    # Reference session arm (rag_session) from the prior real_run, for side-by-side.
    ref_path = ROOT / "clara" / "context_probes" / "results" / "real_run" / "context_probe_results.json"
    ref = {}
    try:
        ref = json.loads(ref_path.read_text()).get("rag_session", {})
    except Exception:
        pass

    print("=== patched query_rag vs reference rag_session arm ===")
    print(f"{'drift':>5} | {'grounding':>9} {'attended':>9} {'gr!att':>7} | "
          f"{'ref_grnd':>8} {'ref_att':>8}  n")
    ok = True
    for dd in sorted(scored, key=int):
        m = scored[dd]
        r = ref.get(str(dd), {})
        print(f"{dd:>5} | {m['grounding_rate']:>9} {m['attended_rate']:>9} "
              f"{m['grounded_but_not_attended_rate']:>7} | "
              f"{r.get('grounding_rate','-'):>8} {r.get('attended_rate','-'):>8}  {m['n']}")
        # Target (two-decimal convention, matching how rag_session was reported):
        # grounding == 1.00 and attended >= 0.92 at every drift distance.
        if not (round(m["grounding_rate"], 2) >= 1.00 and round(m["attended_rate"], 2) >= 0.92):
            ok = False
    print("CONFIRMATION:", "PASS — reproduces the session-arm curve "
          "(grounding 1.0, attended >= 0.92 at every drift distance)" if ok
          else "FAIL — did not reproduce the session-arm curve")
    return ok


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", required=True)
    ap.add_argument("--sessions", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    ok = asyncio.run(run(args.corpus, args.sessions, args.out))
    sys.exit(0 if ok else 1)
