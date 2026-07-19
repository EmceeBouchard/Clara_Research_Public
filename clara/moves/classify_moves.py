"""
classify_moves.py — deterministic epistemic-move labeler.

Embeds each move's prototype (gloss + inclusion + discovery examples) and each
user message with the same all-MiniLM-L6-v2 ONNX model the rest of the repo uses,
then assigns each message to the nearest prototype by cosine similarity.
confidence = a calibrated read of the cosine margin between the top and 2nd move.

Reads classifier_bundle.json (produced during taxonomy discovery), writes:
  - move_labels.jsonl              (label set: {packet_id, exchange_index, move, confidence, text_span})
  - results/heldout_labels.jsonl   (held-out 20%, labeled for future eval convenience but kept separate)
No LLM calls, no network beyond the one-time ONNX model cache. Fully reproducible.
"""
from __future__ import annotations
import json, sys
from pathlib import Path
import numpy as np
from chromadb.utils import embedding_functions as ef

HERE = Path(__file__).resolve().parent

def embed_unit(model, texts):
    v = np.asarray(model(texts), dtype=np.float32)
    v /= (np.linalg.norm(v, axis=1, keepdims=True) + 1e-9)
    return v

def sigmoid(x): return 1/(1+np.exp(-x))

def main():
    bundle = json.loads((HERE/"classifier_bundle.json").read_text())
    moves = bundle["moves"]
    model = ef.ONNXMiniLM_L6_V2()

    proto_txt = [bundle["prototypes"][m] for m in moves]
    P = embed_unit(model, proto_txt)                # [M, 384]

    def label(units, out_path):
        if not units:
            Path(out_path).write_text(""); return 0
        X = embed_unit(model, [u["text"][:800] for u in units])   # [N,384]
        S = X @ P.T                                                # cosine [N,M]
        order = np.argsort(-S, axis=1)
        rows = []
        for i, u in enumerate(units):
            top = order[i, 0]; second = order[i, 1]
            margin = float(S[i, top] - S[i, second])
            # confidence: blend absolute similarity and margin, squashed to (0,1)
            conf = float(np.clip(0.5*sigmoid(12*margin) + 0.5*sigmoid(6*(S[i,top]-0.15)) , 0, 1))
            rows.append({
                "packet_id": u["packet_id"],
                "exchange_index": u["exchange_index"],
                "move": moves[top],
                "confidence": round(conf, 3),
                "text_span": u["text"][:300],
            })
        with open(out_path, "w") as f:
            for r in rows: f.write(json.dumps(r)+"\n")
        return len(rows)

    n1 = label(bundle["label_units"], HERE/"move_labels.jsonl")
    (HERE/"results").mkdir(exist_ok=True)
    n2 = label(bundle["heldout_units"], HERE/"results"/"heldout_labels.jsonl")
    print(json.dumps({"label_set_labeled": n1, "heldout_labeled": n2, "n_moves": len(moves)}))

if __name__ == "__main__":
    main()
