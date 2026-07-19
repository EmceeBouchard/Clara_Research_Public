"""
nextlat_adapter.py — NextLat v1 external arm for the context-probe harness.

Speaks the same JSON-over-stdio contract as clara_rag_adapter.py
(adapters/clara_adapter_contract.md):
    request  (stdin):  {"session_id","turn","role","text","is_probe"}
    response (stdout): {"answer","surfaced_context":[doc_id,...]}

Difference from the RAG arms: retrieval is NOT on a text query. Per user turn
the adapter (1) embeds the turn with the SAME all-MiniLM-L6-v2 ONNX model the
live path uses, (2) updates a fixed-size recurrent state via the trained
transition net f(state, turn_embed) -> state (model.py), and (3) retrieves by
the predicted STATE VECTOR against the same ephemeral Chroma collection the RAG
adapter builds, then applies the identical Sophimatics rerank.

Per-turn cost is O(1) in session length: one turn embedding + one transition
step, regardless of how many turns preceded it. (The rag_session teacher
re-embeds the whole growing session every turn, which is O(session length).)

Nothing in backend/ is imported for the state update; the retrieval collection
and Sophimatics rerank are the same real modules the RAG adapter uses, unmodified.
"""
from __future__ import annotations
import argparse, json, os, sys, tempfile
from pathlib import Path
import numpy as np

_THIS = Path(__file__).resolve()
# adapters/ -> nextlat/ -> clara -> <root>
_NEXTLAT = _THIS.parents[1]              # clara/nextlat/  (holds model.py)
_REPO_ROOT = _THIS.parents[3]
_BACKEND = _REPO_ROOT / "backend"
sys.path.insert(0, str(_BACKEND))
sys.path.insert(0, str(_NEXTLAT))        # for model.py

os.environ.setdefault("ANONYMIZED_TELEMETRY", "False")

import torch
from model import NextLatTransition, STATE_DIM
from sophimatics.ur_codex import UrCodexManager
from sophimatics.temporal_weighting import TemporalWeightingEngine
from chromadb.utils import embedding_functions as _ef

_NEUTRAL_IMPORTANCE = 5.0
_NEUTRAL_AGE_DAYS = 30


class NextLatAdapter:
    def __init__(self, corpus_path, model_path, top_n=20, top_k=10):
        self.top_n, self.top_k = top_n, top_k
        docs = json.loads(Path(corpus_path).read_text())

        # Same real embedding model as the live path.
        self.embed = _ef.ONNXMiniLM_L6_V2()

        # Same ephemeral Chroma collection + real query/rerank the RAG adapter uses.
        self._persist_dir = tempfile.mkdtemp(prefix="probe_nextlat_")
        self.ur_codex = UrCodexManager(
            persist_directory=self._persist_dir,
            collection_name="context_probe_corpus_nextlat",
            auto_classify=False,
        )
        self._load_corpus(docs)
        self.engine = TemporalWeightingEngine()

        # Trained transition net.
        ckpt = torch.load(model_path, map_location="cpu")
        cfg = ckpt.get("config", {"dim": STATE_DIM, "hidden": 512})
        self.model = NextLatTransition(dim=cfg["dim"], hidden=cfg["hidden"])
        self.model.load_state_dict(ckpt["state_dict"])
        self.model.eval()

        self._current_session = None
        self._state = None  # torch [1, D]

    def _load_corpus(self, docs):
        ids, documents, metadatas = [], [], []
        for d in docs:
            ids.append(d["doc_id"])
            documents.append(d.get("fact_text", d.get("value", "")))
            metadatas.append({
                "value": str(d.get("value", "")),
                "topic": d.get("topic", ""),
                "retrieval_topic": d.get("retrieval_topic", d.get("topic", "")),
                "entity": d.get("entity", ""),
                "importance_score": _NEUTRAL_IMPORTANCE,
                "days_old": _NEUTRAL_AGE_DAYS,
            })
        self.ur_codex.collection.add(ids=ids, documents=documents, metadatas=metadatas)

    def _reset(self, sid):
        self._current_session = sid
        self._state = torch.zeros(1, STATE_DIM)

    def _embed_unit(self, text):
        v = np.asarray(self.embed([text]), dtype=np.float32)[0]
        v /= (np.linalg.norm(v) + 1e-9)
        return v

    def respond(self, req):
        sid = req.get("session_id")
        if sid != self._current_session:
            self._reset(sid)

        text = (req.get("text", "") or "").strip()
        if not text:
            return {"answer": "Not enough context yet.", "surfaced_context": []}

        # (1) embed turn  (2) O(1) recurrent state update
        x = torch.from_numpy(self._embed_unit(text)).unsqueeze(0)  # [1,D]
        with torch.no_grad():
            self._state = self.model(self._state, x)
        state_vec = self._state.squeeze(0).numpy().astype(np.float32)

        # (3) retrieve by the PREDICTED STATE VECTOR against the same collection
        res = self.ur_codex.collection.query(
            query_embeddings=[state_vec.tolist()],
            n_results=self.top_n,
            include=["documents", "metadatas", "distances"],
        )
        if not res["ids"] or not res["ids"][0]:
            return {"answer": "Nothing surfaced.", "surfaced_context": []}

        documents = []
        for i, doc_id in enumerate(res["ids"][0]):
            documents.append({
                "content": res["documents"][0][i],
                "id": doc_id,
                "metadata": res["metadatas"][0][i],
                "similarity": 1 - res["distances"][0][i],
            })

        # Identical Sophimatics rerank (neutral importance => order-preserving).
        weighted = self.engine.rerank_for_query(query=text, documents=documents, top_k=self.top_k)
        surfaced = [wd.doc_id for wd in weighted]

        top = weighted[0]
        value = (top.metadata or {}).get("value", "")
        answer = f"It was {value}." if value else "I don't have that on hand."
        return {"answer": answer, "surfaced_context": surfaced}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", required=True)
    ap.add_argument("--model", required=True, help="path to nextlat_v1.pt")
    ap.add_argument("--top-n", type=int, default=20)
    ap.add_argument("--top-k", type=int, default=10)
    args = ap.parse_args()

    adapter = NextLatAdapter(args.corpus, args.model, top_n=args.top_n, top_k=args.top_k)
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
        print(json.dumps(adapter.respond(req)), flush=True)


if __name__ == "__main__":
    main()
