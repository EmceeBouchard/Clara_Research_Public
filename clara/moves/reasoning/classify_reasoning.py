"""
classify_reasoning.py — deterministic reasoning-move labeler.

Same embedding-prototype method as the workflow classifier, over the 11-move
reasoning taxonomy. Embeds each move prototype (gloss + inclusion + discovery
examples) and each passage with the repo's all-MiniLM-L6-v2 ONNX model; assigns
by nearest cosine. Also emits validation: agreement with the 36 LLM gold anchors
and with the transfer-packets' self-announced free labels.

Reads reason_classifier_bundle.json; writes reasoning_labels.jsonl (label set),
results/heldout_reasoning_labels.jsonl (untouched 20%), and
results/classifier_validation.json.
"""
from __future__ import annotations
import json
from pathlib import Path
import numpy as np
from chromadb.utils import embedding_functions as ef

HERE=Path(__file__).resolve().parent
def embed(model,texts):
    B=256; out=np.zeros((len(texts),384),dtype=np.float32)
    for i in range(0,len(texts),B): out[i:i+B]=np.asarray(model(texts[i:i+B]),dtype=np.float32)
    out/=(np.linalg.norm(out,axis=1,keepdims=True)+1e-9); return out
def sigmoid(x): return 1/(1+np.exp(-x))

def main():
    b=json.loads((HERE/"reason_classifier_bundle.json").read_text())
    moves=b["moves"]; model=ef.ONNXMiniLM_L6_V2()
    P=embed(model,[b["prototypes"][m] for m in moves])
    def predict(units):
        X=embed(model,[u["text"][:800] for u in units]); S=X@P.T; order=np.argsort(-S,axis=1)
        out=[]
        for i,u in enumerate(units):
            top=order[i,0]; sec=order[i,1]; margin=float(S[i,top]-S[i,sec])
            conf=float(np.clip(0.5*sigmoid(10*margin)+0.5*sigmoid(6*(S[i,top]-0.15)),0,1))
            out.append((moves[top],round(conf,3)))
        return out
    def write(units,preds,path):
        with open(path,"w") as f:
            for u,(mv,c) in zip(units,preds):
                f.write(json.dumps({"doc_id":u["doc_id"],"source":u["source"],"unit_index":u["unit_index"],
                    "move":mv,"confidence":c,"date":u.get("date"),"text_span":u["text"][:300]})+"\n")
    lab=b["label_units"]; preds=predict(lab); write(lab,preds,HERE/"reasoning_labels.jsonl")
    hp=predict(b["heldout_units"]); write(b["heldout_units"],hp,HERE/"results"/"heldout_reasoning_labels.jsonl")

    # validation 1: agreement with LLM gold anchors
    ga=b["gold_anchors"]; gp=predict(ga)
    agree=sum(1 for a,(mv,_) in zip(ga,gp) if a["gold"]==mv)
    # top-2 agreement
    Xg=embed(model,[a["text"][:800] for a in ga]); Sg=Xg@P.T; o2=np.argsort(-Sg,axis=1)[:,:2]
    top2=sum(1 for i,a in enumerate(ga) if a["gold"] in [moves[o2[i,0]],moves[o2[i,1]]])
    # validation 2: free-label agreement (coarse mapping)
    FREEMAP={"deprecation":"strategic_deprecation_and_supersession","synthesis":"synthesis_integration",
             "pivot":"strategic_deprecation_and_supersession"}
    fl=b["free_label_units"]; flp=predict(fl) if fl else []
    fl_agree=sum(1 for u,(mv,_) in zip(fl,flp) if FREEMAP.get(u["free_label"])==mv)
    fl_eval=sum(1 for u in fl if u["free_label"] in FREEMAP)
    val={"gold_anchor_top1_agreement":round(agree/len(ga),3),"gold_anchor_top2_agreement":round(top2/len(ga),3),
         "n_gold_anchors":len(ga),
         "free_label_top1_agreement":round(fl_agree/fl_eval,3) if fl_eval else None,"n_free_label_eval":fl_eval}
    (HERE/"results"/"classifier_validation.json").write_text(json.dumps(val,indent=2))
    print(json.dumps({"label_set":len(lab),"heldout":len(b["heldout_units"]),**val}))

if __name__=="__main__": main()
