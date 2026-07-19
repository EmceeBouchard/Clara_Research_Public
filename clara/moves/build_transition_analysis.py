"""
build_transition_analysis.py — transition matrix + go/no-go from move_labels.jsonl.

Builds P(next | current) over within-packet consecutive user messages (ordered by
exchange_index), tests it against the null that next-move is independent of
current-move via (a) a chi-square test and (b) a label-shuffle permutation test
that preserves marginals and packet lengths, checks that the signal survives
removing self-transitions, and renders the heatmap.

Writes results/transition_stats.json, results/transition_counts.npy,
results/transition_heatmap.png.
"""
from __future__ import annotations
import json
from collections import defaultdict
from pathlib import Path
import numpy as np
from scipy.stats import chi2 as chi2dist
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
SEED = 42
N_PERM = 2000

def main():
    labs = [json.loads(l) for l in (HERE/"move_labels.jsonl").read_text().splitlines() if l.strip()]
    moves = sorted({r["move"] for r in labs})
    idx = {m: i for i, m in enumerate(moves)}
    K = len(moves)

    byp = defaultdict(list)
    for r in labs: byp[r["packet_id"]].append(r)
    seqs = []
    for pid, rows in byp.items():
        rows = sorted(rows, key=lambda r: r["exchange_index"])
        if len(rows) >= 2:
            seqs.append([idx[r["move"]] for r in rows])

    def counts(seqs):
        T = np.zeros((K, K))
        for s in seqs:
            for a, b in zip(s, s[1:]): T[a, b] += 1
        return T
    def chi2_of(T):
        rt = T.sum(1, keepdims=True); ct = T.sum(0, keepdims=True); N = T.sum()
        E = rt @ ct / N; m = E > 0
        return float(((T - E)[m] ** 2 / E[m]).sum())

    T = counts(seqs)
    n_trans = int(T.sum())
    stat = chi2_of(T); dof = (K-1)*(K-1); p = float(chi2dist.sf(stat, dof))
    V = float(np.sqrt(stat / (T.sum() * (K-1))))

    # permutation null
    allm = [m for s in seqs for m in s]
    rng = np.random.default_rng(SEED)
    perm = np.empty(N_PERM)
    for k in range(N_PERM):
        pool = rng.permutation(allm); i = 0; ps = []
        for s in seqs:
            ps.append(list(pool[i:i+len(s)])); i += len(s)
        perm[k] = chi2_of(counts(ps))
    emp_p = float((1 + np.sum(perm >= stat)) / (1 + N_PERM))

    diag = float(np.trace(T))
    Toff = T.copy(); np.fill_diagonal(Toff, 0); chi2_off = chi2_of(Toff)

    # top-10 by P(next|cur), support>=3
    rt = T.sum(1, keepdims=True); marg = T.sum(0)/T.sum()
    rows_out = []
    for i in range(K):
        if T[i].sum() < 5: continue
        for j in range(K):
            if T[i, j] >= 3:
                pcond = T[i, j]/T[i].sum()
                rows_out.append((moves[i], moves[j], int(T[i, j]), round(float(pcond),3),
                                 round(float(pcond/marg[j]) if marg[j]>0 else 0, 2)))
    top = sorted(rows_out, key=lambda r: -r[3])[:10]

    verdict = "GO" if (p < 0.01 and emp_p < 0.01 and chi2_off > dof) else "NO-GO"
    stats = {"n_transitions": n_trans, "n_multi_msg_packets": len(seqs),
             "chi2_independence": round(stat,2), "dof": dof, "chi2_pvalue": p,
             "cramers_v": round(V,3), "permutation_empirical_p": emp_p,
             "permutation_z": round((stat-perm.mean())/perm.std(),2),
             "self_transition_rate": round(diag/n_trans,3), "offdiag_chi2": round(chi2_off,2),
             "verdict": verdict,
             "top10_by_conditional_prob": [
                 {"current":c,"next":n,"count":ct,"p_next_given_current":pp,"lift":lf}
                 for c,n,ct,pp,lf in top]}
    (HERE/"results").mkdir(exist_ok=True)
    (HERE/"results"/"transition_stats.json").write_text(json.dumps(stats, indent=2))
    np.save(HERE/"results"/"transition_counts.npy", T)

    # heatmap
    P = np.divide(T, rt, out=np.zeros_like(T), where=rt > 0)
    short = [m.replace("_", " ") for m in moves]
    fig, ax = plt.subplots(figsize=(9.2, 7.6))
    im = ax.imshow(P, cmap="magma", vmin=0, vmax=P.max(), aspect="auto")
    ax.set_xticks(range(K)); ax.set_yticks(range(K))
    ax.set_xticklabels(short, rotation=45, ha="right", fontsize=8)
    ax.set_yticklabels(short, fontsize=8)
    ax.set_xlabel("next move"); ax.set_ylabel("current move")
    for i in range(K):
        for j in range(K):
            if T[i, j] >= 3:
                ax.text(j, i, f"{P[i,j]:.2f}", ha="center", va="center",
                        color="white" if P[i,j] < 0.5*P.max() else "black", fontsize=6.5)
    cbar = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04); cbar.set_label("P(next | current)")
    ax.set_title(f"Epistemic-move transition matrix — {n_trans} transitions, {len(seqs)} packets\n"
                 f"chi2={stat:.0f} (dof {dof}, p~{p:.0e}); permutation p={emp_p:.4f}; "
                 f"Cramer's V={V:.2f}  ->  {verdict}", fontsize=10.5, fontweight="bold")
    fig.tight_layout()
    fig.savefig(HERE/"results"/"transition_heatmap.png", dpi=200, bbox_inches="tight")
    print(json.dumps({k: stats[k] for k in ("n_transitions","chi2_independence","chi2_pvalue",
                                            "permutation_empirical_p","cramers_v","offdiag_chi2","verdict")}, indent=2))

if __name__ == "__main__":
    main()
