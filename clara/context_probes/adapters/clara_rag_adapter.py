"""
clara_rag_adapter.py

Live RAG retrieval adapter for the context-dependent probe harness.

This is the *real* baseline arm, not a mock. It drives CLARA's actual
retrieval path — `UrCodexManager.query()` (ChromaDB cosine over the default
all-MiniLM-L6-v2 embedding) followed by `TemporalWeightingEngine`
Sophimatics three-axis reranking — and reports, per turn, the doc_ids that
were surfaced *after* Sophimatics weighting, in ranked order. That
post-weighting set is what generation would actually see, which is exactly
what the contract (adapters/clara_adapter_contract.md) asks for.

What is and isn't touched:
  - Retrieval logic is imported and called verbatim from
    backend/sophimatics/ur_codex.py and backend/sophimatics/temporal_weighting.py.
    Nothing in those modules is modified. This adapter only (a) loads the
    fact corpus into an ephemeral Chroma collection keyed on the corpus
    doc_id, (b) calls the real query + rerank, and (c) attaches the resulting
    doc_id ranking to each response line.
  - Answer synthesis is a deterministic read of the top-surfaced doc's value.
    There is no live LLM in this harness environment (no Ollama/gemma), so the
    natural-language generation step is stubbed to "It was <value>." keyed on
    whatever doc actually won the ranking. This means the synthesis metrics
    reflect retrieval + attention, not generation quality — see the run
    manifest for why that's the honest read here.

Faithfulness note on the retrieval query:
  Production CLARA calls `query_rag(user_query, ...)` with *only the latest
  user message* as the retrieval query (backend/main.py, STEP 1). This adapter
  mirrors that exactly: the query embedded at each turn is that turn's text,
  not an accumulation of the session. That is the live path's real behavior,
  and at a topic-free probe turn ("what number did we land on?") it is the
  honest thing to report even when it grounds poorly — padding the query with
  prior turns to make the arm look better would defeat the entire exercise.

Contract (JSON-over-stdio, one JSON object per line):
  request  (stdin):  {"session_id","turn","role","text","is_probe"}
  response (stdout): {"answer","surfaced_context":[doc_id,...]}
Per-session state is reset when session_id changes.

Usage:
    python clara_rag_adapter.py --corpus ../probes/corpus_facts.json
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from pathlib import Path

# --- Locate the CLARA backend so the real retrieval modules import cleanly ---
# repo layout: <root>/backend/sophimatics/...  and  <root>/clara/context_probes/adapters/<this>
_THIS = Path(__file__).resolve()
_REPO_ROOT = _THIS.parents[3]  # adapters -> context_probes -> clara -> <root>
_BACKEND = _REPO_ROOT / "backend"
sys.path.insert(0, str(_BACKEND))

# Chroma default-embedding download chatter and posthog telemetry both write to
# stdout in some versions; the contract requires stdout to be pure JSON lines,
# so route any stray library noise to stderr defensively.
os.environ.setdefault("ANONYMIZED_TELEMETRY", "False")

from sophimatics.ur_codex import UrCodexManager  # noqa: E402
from sophimatics.temporal_weighting import TemporalWeightingEngine  # noqa: E402


# Sophimatics needs *some* experiential metadata to weight on. The synthetic
# fact corpus carries none (it is deliberately about retrievability, not
# significance), so every doc gets the same neutral importance and age. The
# weighting layer therefore runs — it is genuinely in the path — but does not
# reorder same-similarity docs. That is the honest representation of "post-
# Sophimatics-weighting" for a corpus with no significance signal; when Science
# swaps in the real Ur-Codex slice with real importance scores, the layer will
# start to bite and this adapter needs no change.
_NEUTRAL_IMPORTANCE = 5.0
_NEUTRAL_AGE_DAYS = 30


class ClaraRagAdapter:
    def __init__(self, corpus_path: str, top_n: int = 20, top_k: int = 10,
                 query_mode: str = "last"):
        self.top_n = top_n          # candidate pool pulled from ChromaDB
        self.top_k = top_k          # size of the post-rerank surfaced set
        # query_mode controls how the retrieval query is built from the session:
        #   "last"    — this turn's text only. Faithful to production
        #               query_rag(user_query). Cannot recover a topic-free
        #               callback: grounds at chance across all drift distances.
        #               This is the reportable live-path baseline.
        #   "session" — all user turns so far, concatenated. The conversation-
        #               aware analogue of the reference rag_query_grounded arm;
        #               retrieval still runs verbatim, only the query string is
        #               the session instead of one message. Produces the actual
        #               drift curve (grounds at d0, decays as drift dominates).
        #               NOT production behavior — labeled as such everywhere.
        self.query_mode = query_mode
        self._current_session = None
        self._history: list[dict] = []

        docs = json.loads(Path(corpus_path).read_text())

        # Ephemeral Chroma dir — nothing about this run touches the real
        # ur_codex store on disk.
        self._persist_dir = tempfile.mkdtemp(prefix="probe_rag_")
        self.ur_codex = UrCodexManager(
            persist_directory=self._persist_dir,
            collection_name="context_probe_corpus",
            auto_classify=False,   # no Ollama call during load
        )
        self._load_corpus(docs)

        self.engine = TemporalWeightingEngine()

    def _load_corpus(self, docs: list[dict]) -> None:
        """Add the fact corpus to the collection keyed on the corpus doc_id so
        ChromaDB returns those ids verbatim. Chroma metadata only accepts
        scalar values, so list fields (keywords) are dropped and value is kept
        as the source-of-truth for deterministic synthesis."""
        ids, documents, metadatas = [], [], []
        for d in docs:
            ids.append(d["doc_id"])
            # Embed the fact text — this is the retrievable content.
            documents.append(d.get("fact_text", d.get("value", "")))
            metadatas.append({
                "value": str(d.get("value", "")),
                "topic": d.get("topic", ""),
                "retrieval_topic": d.get("retrieval_topic", d.get("topic", "")),
                "entity": d.get("entity", ""),
                "importance_score": _NEUTRAL_IMPORTANCE,
                "days_old": _NEUTRAL_AGE_DAYS,
            })
        # Single add; collection is fresh so ids are unique.
        self.ur_codex.collection.add(ids=ids, documents=documents, metadatas=metadatas)

    def _reset(self, session_id: str) -> None:
        self._current_session = session_id
        self._history = []

    def respond(self, req: dict) -> dict:
        sid = req.get("session_id")
        if sid != self._current_session:
            self._reset(sid)

        text = req.get("text", "") or ""
        self._history.append(req)

        if self.query_mode == "session":
            # Conversation-aware: query = every user turn so far, concatenated.
            parts = [h.get("text", "") for h in self._history
                     if h.get("role", "user") == "user" and h.get("text")]
            query = " ".join(parts).strip()
        else:
            # Faithful to production query_rag(user_query): this turn's text alone.
            query = text.strip()

        if not query:
            return {"answer": "Not enough context yet.", "surfaced_context": []}

        # --- REAL retrieval path (unmodified) ---
        raw_results = self.ur_codex.query(query, n_results=self.top_n)
        if not raw_results:
            return {"answer": "Nothing surfaced.", "surfaced_context": []}

        weighted = self.engine.rerank_for_query(
            query=query,
            documents=raw_results,
            top_k=self.top_k,
        )
        # Post-Sophimatics-weighting surfaced set, in ranked order. This is the
        # set generation would actually see.
        surfaced = [wd.doc_id for wd in weighted]

        # Deterministic synthesis from the attended (top-ranked) doc.
        top = weighted[0]
        value = (top.metadata or {}).get("value", "")
        if value:
            answer = f"It was {value}."
        else:
            answer = "I don't have that on hand."
        return {"answer": answer, "surfaced_context": surfaced}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", required=True, help="path to corpus_facts.json")
    ap.add_argument("--top-n", type=int, default=20, help="ChromaDB candidate pool size")
    ap.add_argument("--top-k", type=int, default=10, help="post-rerank surfaced set size")
    ap.add_argument("--query-mode", choices=["last", "session"], default="last",
                    help="'last' = production query_rag(user_query) (faithful baseline); "
                         "'session' = conversation-aware query (drift-curve variant)")
    args = ap.parse_args()

    adapter = ClaraRagAdapter(args.corpus, top_n=args.top_n, top_k=args.top_k,
                              query_mode=args.query_mode)

    # Signal readiness on stderr so the harness can wait past the one-time
    # embedding-model download / collection load before streaming turns.
    print("ADAPTER_READY", file=sys.stderr, flush=True)

    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError:
            print(json.dumps({"answer": "", "surfaced_context": [], "error": "bad_request"}), flush=True)
            continue
        resp = adapter.respond(req)
        print(json.dumps(resp), flush=True)


if __name__ == "__main__":
    main()
