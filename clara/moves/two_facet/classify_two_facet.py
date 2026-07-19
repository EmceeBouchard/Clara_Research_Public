"""
classify_two_facet.py -- dual-facet turn labeling.

Every user turn gets TWO labels:
  workflow move (nearest of 13 prototypes, always assigned)
  reasoning move (nearest of 11 prototypes) OR 'none' if the max reasoning-prototype
    cosine similarity falls below a calibrated threshold tau (the epistemic-ledger gate:
    a turn only carries a reasoning move if it is semantically close enough to a
    claim-work prototype).

tau is calibrated on 60 LLM gold anchors to maximize none-vs-reasoning boundary
agreement; then full anchor agreement is reported for the reasoning facet.
Deterministic, no LLM at label time, no token ceiling.

Outputs: two_facet_labels.jsonl (label set), results/heldout_two_facet_labels.jsonl,
results/facet_calibration.json.
"""
from __future__ import annotations
import json
from pathlib import Path
import numpy as np
from chromadb.utils import embedding_functions as ef

HERE = Path(__file__).resolve().parent

def emb(model, texts):
    B = 512; out = np.zeros((len(texts), 384), dtype=np.float32)
    for i in range(0, len(texts), B):
        out[i:i+B] = np.asarray(model(texts[i:i+B]), dtype=np.float32)
    out /= (np.linalg.norm(out, axis=1, keepdims=True) + 1e-9)
    return out

def sig(x): return 1/(1+np.exp(-x))

def main():
    b = json.loads((HERE/"two_facet_bundle.json").read_text())
    model = ef.ONNXMiniLM_L6_V2()
    WF = b["wf_moves"]; RZ = b["rz_moves"]
    Pw = emb(model, [b["wf_prototypes"][m] for m in WF])
    Pr = emb(model, [b["rz_prototypes"][m] for m in RZ])

    # --- calibrate tau on anchors ---
    anc = b["anchors"]; Xa = emb(model, [a["text"][:800] for a in anc])
    Sar = Xa @ Pr.T; amax = Sar.max(1); apred_idx = Sar.argmax(1)
    gold = [a["gold_reasoning"] for a in anc]
    gold_is_none = np.array([g == "none" for g in gold])
    best = None
    for tau in np.linspace(0.05, 0.55, 101):
        pred_none = amax < tau
        bacc = float((pred_none == gold_is_none).mean())
        full = 0
        for i, g in enumerate(gold):
            if g == "none": full += pred_none[i]
            else: full += ((not pred_none[i]) and RZ[apred_idx[i]] == g)
        full = full/len(gold)
        if best is None or (bacc, full) > (best[1], best[2]): best = (float(tau), bacc, full)
    tau, bacc, full = best
    o2 = np.argsort(-Sar, axis=1)[:, :2]
    full2 = 0
    for i, g in enumerate(gold):
        if g == "none": full2 += (amax[i] < tau)
        else: full2 += ((amax[i] >= tau) and g in [RZ[o2[i,0]], RZ[o2[i,1]]])
    full2 /= len(gold)

    def label(units, out):
        if not units: Path(out).write_text(""); return 0, 0
        X = emb(model, [u["text"][:800] for u in units])
        Sw = X @ Pw.T; Sr = X @ Pr.T
        wo = Sw.argmax(1); rmax = Sr.max(1); ro = Sr.argmax(1); r2 = np.argsort(-Sr, axis=1)[:, 1]
        n_reason = 0
        with open(out, "w") as f:
            for i, u in enumerate(units):
                wf = WF[wo[i]]
                if rmax[i] < tau:
                    rz = "none"; rconf = float(np.clip(sig(8*(tau-rmax[i])), 0, 1))
                else:
                    rz = RZ[ro[i]]; margin = float(Sr[i, ro[i]] - Sr[i, r2[i]])
                    rconf = float(np.clip(0.5*sig(10*margin) + 0.5*sig(8*(rmax[i]-tau)), 0, 1)); n_reason += 1
                wmargin = float(np.sort(Sw[i])[-1] - np.sort(Sw[i])[-2])
                wconf = float(np.clip(0.5*sig(12*wmargin) + 0.5*sig(6*(Sw[i, wo[i]]-0.15)), 0, 1))
                f.write(json.dumps({"conversation_id": u["conversation_id"], "source": u["source"],
                    "turn_index": u["turn_index"], "timestamp": u.get("timestamp"),
                    "workflow": wf, "workflow_conf": round(wconf, 3),
                    "reasoning": rz, "reasoning_conf": round(rconf, 3),
                    "text_span": u["text"][:200]}) + "\n")
        return len(units), n_reason

    # EXPLORATORY RUN: dev split (label set) ONLY. The 20% hold-out is NOT labeled here;
    # it is reserved untouched for the pre-registered confirmatory strictness-sweep protocol.
    n1, r1 = label(b["label_units"], HERE/"two_facet_labels.jsonl")
    (HERE/"results").mkdir(exist_ok=True)
    cal = {"tau": round(tau, 4), "anchor_boundary_agreement": round(bacc, 3),
           "anchor_full_agreement_top1": round(full, 3), "anchor_full_agreement_top2": round(full2, 3),
           "n_anchors": len(anc), "anchor_none_rate": round(float(gold_is_none.mean()), 3),
           "labelset_none_rate": round(1-r1/n1, 3), "labelset_reasoning_rate": round(r1/n1, 3),
           "heldout": "UNTOUCHED (reserved for confirmatory protocol)",
           "tripwire_0.60_reasoning": ("UNDER" if r1/n1 < 0.60 else "OVER")}
    (HERE/"results"/"facet_calibration.json").write_text(json.dumps(cal, indent=2))
    print(json.dumps({"label": n1, **cal}))

if __name__ == "__main__":
    main()
