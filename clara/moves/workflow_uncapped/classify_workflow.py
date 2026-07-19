"""
classify_workflow.py — apply the PR#47 13-move workflow classifier to the UNCAPPED
openai+claude user turns (true consecutive ordering). Same embedding-prototype
method as clara/moves/classify_moves.py: nearest move-prototype by cosine over the
repo's all-MiniLM-L6-v2 ONNX model. Deterministic, no LLM, no token ceiling.

Reads _wf_bundle.json, writes workflow_labels.jsonl (label set) and
heldout_workflow_labels.jsonl (untouched 20%, labeled for convenience only).
"""
from __future__ import annotations
import json
from pathlib import Path
import numpy as np
from chromadb.utils import embedding_functions as ef

HERE = Path(__file__).resolve().parent

def embed_unit(model, texts):
    B=512; out=np.zeros((len(texts),384),dtype=np.float32)
    for i in range(0,len(texts),B):
        out[i:i+B]=np.asarray(model(texts[i:i+B]),dtype=np.float32)
    out/=(np.linalg.norm(out,axis=1,keepdims=True)+1e-9)
    return out
def sigmoid(x): return 1/(1+np.exp(-x))

def main():
    b=json.loads((HERE/"_wf_bundle.json").read_text())
    moves=b["moves"]; model=ef.ONNXMiniLM_L6_V2()
    P=embed_unit(model,[b["prototypes"][m] for m in moves])
    def label(units,out):
        if not units: Path(out).write_text(""); return 0
        X=embed_unit(model,[u["text"][:800] for u in units])
        S=X@P.T; order=np.argsort(-S,axis=1)
        with open(out,"w") as f:
            for i,u in enumerate(units):
                top=order[i,0]; sec=order[i,1]; margin=float(S[i,top]-S[i,sec])
                conf=float(np.clip(0.5*sigmoid(12*margin)+0.5*sigmoid(6*(S[i,top]-0.15)),0,1))
                f.write(json.dumps({"conversation_id":u["conversation_id"],"source":u["source"],
                    "turn_index":u["turn_index"],"move":moves[top],"confidence":round(conf,3),
                    "timestamp":u.get("timestamp"),"text_span":u["text"][:300]})+"\n")
        return len(units)
    n1=label(b["units"],HERE/"workflow_labels.jsonl")
    n2=label(b["held_units"],HERE/"heldout_workflow_labels.jsonl")
    print(json.dumps({"label_set":n1,"heldout":n2}))

if __name__=="__main__": main()
