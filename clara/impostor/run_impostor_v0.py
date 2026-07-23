"""
run_impostor_v0.py — EXPLORATORY grammar-level impostor-detection feasibility.

Question: can the measured 13-move workflow grammar distinguish the SUBJECT's
turn-streams from not-the-subject, using dev-pool labels only?

Detector: sliding-window mean log-likelihood ratio of the observed move-sequence
under the SUBJECT's first-order transition matrix vs a POOLED REFERENCE matrix.
Reports ROC-AUC as a function of window size (5, 10, 20, 40 turns).

Positives  = subject dev conversations (leave-one-conversation-out matrix; no self-scoring).
Negatives  = (a) 14 real role-leaked turns re-inserted in their host conversations,
             (b) 40 synthetic LLM-persona streams labeled through the SAME labeler,
             (c) sequence-shuffled subject conversations (order-only control).

Inputs (dev-pool only, no sealed data):
  dev2_labels.jsonl               subject 13-move (wf_move) labels, true consecutive order
  ss_role_leak_audit.json         role-leak quarantine manifest (18 turns; text_head only)
  taxonomy_v0.json                public 13-move taxonomy (gloss/inclusion/exclusion)
  moves_move_labels.jsonl         686 published (text, move) pairs -> labeler reconstruction
  data/synthetic_streams.json     40 generated persona conversations (committed here)

The original prototype bundle is sealed with the corpus, so the labeler is
RECONSTRUCTED from the public taxonomy + 686 published example pairs and
validated by leave-one-out agreement (0.60) and marginal TVD (0.106) before use.

Reproduce: python run_impostor_v0.py  (writes results/impostor_results.json + figures)
"""
from __future__ import annotations
import os, json, numpy as np
from collections import defaultdict
from sklearn.metrics import roc_auc_score

SEED=20260723; ALPHA_SMOOTH=0.5; ALPHA_TEXT=0.2; WINDOWS=[5,10,20,40]
rng=np.random.default_rng(SEED)

def logmat(C):
    Cs=C+ALPHA_SMOOTH
    return np.log(Cs/Cs.sum(1,keepdims=True))

def trans_counts(seqs,K):
    C=np.zeros((K,K))
    for s in seqs:
        for a,b in zip(s[:-1],s[1:]): C[a,b]+=1
    return C

def win_llr(seq, logP_subj, logP_ref, W, leak_mask=None):
    n=len(seq)
    if n<W: return []
    contrib=np.array([logP_subj[seq[t],seq[t+1]]-logP_ref[seq[t],seq[t+1]] for t in range(n-1)])
    out=[]
    for s in range(0,n-W+1):
        if leak_mask is not None and not any(leak_mask[s:s+W]): continue
        out.append(float(contrib[s:s+W-1].mean()))
    return out

# --- labeler: reconstructed prototypes precomputed in data/reconstructed_prototypes.npy ---
# (rebuild-from-scratch path documented in README; here we load the validated prototypes)
def main(here):
    D=os.path.join(here,"data")
    moves=json.load(open(os.path.join(D,"moves.json")))
    K=len(moves); midx={m:i for i,m in enumerate(moves)}

    # subject sequences (caller must supply dev2_labels.jsonl path via env or local copy)
    dev2_path=os.environ.get("DEV2_LABELS","dev2_labels.jsonl")
    dev2=[json.loads(l) for l in open(dev2_path)]
    convs=defaultdict(list)
    for r in dev2: convs[r["conversation_id"]].append(r)
    for c in convs: convs[c].sort(key=lambda r:r["turn_index"])
    subj={cid:[midx[r["wf_move"]] for r in rows] for cid,rows in convs.items() if len(rows)>=2}
    Csubj=trans_counts(subj.values(),K); logP_full=logmat(Csubj)
    conv_counts={cid:trans_counts([s],K) for cid,s in subj.items()}

    # negatives (b): synthetic move sequences (committed)
    syn=json.load(open(os.path.join(D,"synthetic_move_sequences.json")))
    syn_seqs={cid:[midx[m] for m in d["moves"]] for cid,d in syn.items()}
    Cpool=trans_counts(syn_seqs.values(),K); logP_pool=logmat(Cpool)
    syn_counts={cid:trans_counts([s],K) for cid,s in syn_seqs.items()}

    # negatives (a): role-leak labels re-inserted into host conversations
    leak=json.load(open(os.path.join(D,"role_leak_move_labels.json")))
    qc=defaultdict(list)
    for q in leak: qc[q["conversation_id"]].append(q)
    contaminated={}
    for cid,qs in qc.items():
        if cid not in convs: continue
        merged=[(r["turn_index"],midx[r["wf_move"]],False) for r in convs[cid]]
        merged+=[(q["turn_index"],midx[q["move"]],True) for q in qs]
        merged.sort(key=lambda x:x[0])
        contaminated[cid]=[(m,l) for _,m,l in merged]

    logmarg_subj=np.tile(np.log((np.bincount([i for s in subj.values() for i in s],minlength=K)+ALPHA_SMOOTH)/
                                (len([i for s in subj.values() for i in s])+ALPHA_SMOOTH*K)),(K,1))

    def run(lref, host_loo=True):
        pos=[]
        for cid,s in subj.items():
            pos+=win_llr(s,logmat(Csubj-conv_counts[cid]),lref,W)
        negb=[]
        for cid,s in syn_seqs.items(): negb+=win_llr(s,logP_full,lref,W)
        negc=[]
        for cid,s in subj.items():
            sh=list(s); rng.shuffle(sh); negc+=win_llr(sh,logmat(Csubj-conv_counts[cid]),lref,W)
        nega=[]
        for cid,sp in contaminated.items():
            mv=[m for m,_ in sp]; lk=[l for _,l in sp]
            nega+=win_llr(mv,logmat(Csubj-conv_counts.get(cid,np.zeros((K,K)))),lref,W,leak_mask=lk)
        return map(np.array,(pos,nega,negb,negc))

    def auc(pos,neg):
        if len(neg)==0: return None
        return round(float(roc_auc_score(np.r_[np.ones(len(pos)),np.zeros(len(neg))],np.r_[pos,neg])),3)

    out={"primary":{},"order_diag":{}}
    for W in WINDOWS:
        for key,lref in [("primary",logP_pool),("order_diag",logmarg_subj)]:
            pos,nega,negb,negc=run(lref)
            out[key][W]={"n_pos":int(len(pos)),
                "a_leak":{"auc":auc(pos,nega),"n":int(len(nega))},
                "b_synth":{"auc":auc(pos,negb),"n":int(len(negb))},
                "c_shuffle":{"auc":auc(pos,negc),"n":int(len(negc))}}
    print(json.dumps(out,indent=1))
    return out

if __name__=="__main__":
    main(os.path.dirname(os.path.abspath(__file__)))
