"""
build_labeler.py — reconstruct & validate the workflow-move labeler used by the
impostor study. The production prototype bundle is sealed with the corpus, so we
rebuild it from the PUBLIC taxonomy plus the 686 published (text, move) pairs.

Prototype_m = normalize( ALPHA_TEXT * embed(gloss+inclusion+exclusion_m)
                       + (1-ALPHA_TEXT) * centroid(published example embeddings for m) )

Validated by leave-one-out per-turn agreement against the published labels and by
marginal total-variation distance BEFORE the prototypes are used downstream.

Embedding model: all-MiniLM-L6-v2 ONNX (chromadb.utils.embedding_functions),
the same model the rest of the repo uses. Writes data/reconstructed_prototypes.npy.

Inputs (from the sealed research bundle / project artifacts, not this public repo):
  taxonomy_v0.json         public 13-move taxonomy
  moves_move_labels.jsonl  686 published (text_span, move) pairs
Run: python build_labeler.py --taxonomy taxonomy_v0.json --labels moves_move_labels.jsonl
"""
from __future__ import annotations
import os, json, argparse, numpy as np
os.environ.setdefault("PROTOCOL_BUFFERS_PYTHON_IMPLEMENTATION","python")
from chromadb.utils import embedding_functions as ef

ALPHA_TEXT=0.2

def embed(model, texts, B=256):
    out=np.zeros((len(texts),384),dtype=np.float32)
    for i in range(0,len(texts),B):
        out[i:i+B]=np.asarray(model(texts[i:i+B]),dtype=np.float32)
    out/=(np.linalg.norm(out,axis=1,keepdims=True)+1e-9)
    return out

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--taxonomy",default="taxonomy_v0.json")
    ap.add_argument("--labels",default="moves_move_labels.jsonl")
    ap.add_argument("--out",default="data/reconstructed_prototypes.npy")
    ap.add_argument("--onnx_cache",default=os.environ.get("ONNX_CACHE"))
    a=ap.parse_args()

    tax=json.load(open(a.taxonomy))["moves"]
    moves=[m["name"] for m in tax]; T={m["name"]:m for m in tax}
    ref=[json.loads(l) for l in open(a.labels)]
    ref_txt=[r["text_span"] for r in ref]; ref_move=[r["move"] for r in ref]

    model=ef.ONNXMiniLM_L6_V2()
    if a.onnx_cache:  # optional offline cache dir containing onnx/ (see README)
        from pathlib import Path; model.DOWNLOAD_PATH=Path(a.onnx_cache)

    Ptext=embed(model,[T[m]["gloss"]+" "+T[m]["inclusion"]+" "+T[m]["exclusion"] for m in moves])
    X=embed(model,[t[:800] for t in ref_txt])
    by={m:[i for i,mm in enumerate(ref_move) if mm==m] for m in moves}
    sums={m:X[by[m]].sum(0) for m in moves}; cnts={m:len(by[m]) for m in moves}

    # deploy prototypes (all examples)
    P=np.zeros((len(moves),384),dtype=np.float32)
    for j,m in enumerate(moves):
        cen=sums[m]/cnts[m]; cen/= (np.linalg.norm(cen)+1e-9)
        p=ALPHA_TEXT*Ptext[j]+(1-ALPHA_TEXT)*cen; P[j]=p/(np.linalg.norm(p)+1e-9)

    # leave-one-out validation
    correct=0; loo_pred=[]
    for i in range(len(ref)):
        mi=ref_move[i]; protos=np.zeros((len(moves),384),dtype=np.float32)
        for j,m in enumerate(moves):
            cen=(sums[m]-X[i])/(cnts[m]-1) if (m==mi and cnts[m]>1) else sums[m]/cnts[m]
            cen/=(np.linalg.norm(cen)+1e-9)
            p=ALPHA_TEXT*Ptext[j]+(1-ALPHA_TEXT)*cen; protos[j]=p/(np.linalg.norm(p)+1e-9)
        pr=moves[int(np.argmax(X[i]@protos.T))]; loo_pred.append(pr); correct+=(pr==mi)
    agree=correct/len(ref)
    from collections import Counter
    o=Counter(ref_move); q=Counter(loo_pred); N=len(ref)
    tvd=0.5*sum(abs(o[m]/N-q[m]/N) for m in moves)

    os.makedirs(os.path.dirname(a.out) or ".",exist_ok=True)
    np.save(a.out,P); json.dump(moves,open(os.path.join(os.path.dirname(a.out) or ".","moves.json"),"w"))
    print(json.dumps({"loo_agreement":round(agree,3),"marginal_tvd":round(tvd,3),
                      "alpha_text":ALPHA_TEXT,"n_ref":N,"saved":a.out},indent=1))

if __name__=="__main__": main()
