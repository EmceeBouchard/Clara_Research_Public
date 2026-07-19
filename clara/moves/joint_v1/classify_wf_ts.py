import json
from pathlib import Path
import numpy as np
from chromadb.utils import embedding_functions as ef
HERE=Path(__file__).resolve().parent
def emb(model,texts):
    B=512; out=np.zeros((len(texts),384),dtype=np.float32)
    for i in range(0,len(texts),B): out[i:i+B]=np.asarray(model(texts[i:i+B]),dtype=np.float32)
    out/=(np.linalg.norm(out,axis=1,keepdims=True)+1e-9); return out
def sig(x): return 1/(1+np.exp(-x))
def main():
    b=json.loads((HERE/"_wf_ts_bundle.json").read_text()); moves=b["moves"]; model=ef.ONNXMiniLM_L6_V2()
    P=emb(model,[b["prototypes"][m] for m in moves])
    def lab(units,out):
        if not units: Path(out).write_text(""); return 0
        X=emb(model,[u["text"][:800] for u in units]); S=X@P.T; o=np.argsort(-S,axis=1)
        with open(out,"w") as f:
            for i,u in enumerate(units):
                t=o[i,0]; s=o[i,1]; mg=float(S[i,t]-S[i,s])
                c=float(np.clip(0.5*sig(12*mg)+0.5*sig(6*(S[i,t]-0.15)),0,1))
                f.write(json.dumps({"conversation_id":u["conversation_id"],"source":u["source"],
                    "turn_index":u["turn_index"],"move":moves[t],"confidence":round(c,3),
                    "timestamp":u.get("timestamp"),"text_span":u["text"][:200]})+"\n")
        return len(units)
    n1=lab(b["units"],HERE/"workflow_ts_labels.jsonl")
    n2=lab(b["held_units"],HERE/"results"/"heldout_workflow_ts_labels.jsonl")
    print(json.dumps({"label":n1,"heldout":n2}))
if __name__=="__main__": 
    (HERE/"results").mkdir(exist_ok=True); main()
