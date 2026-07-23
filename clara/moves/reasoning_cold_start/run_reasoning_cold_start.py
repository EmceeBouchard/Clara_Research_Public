#!/usr/bin/env python3
"""
run_reasoning_cold_start.py — cold-start learning-curve analysis for the
REASONING-register grammar (S3 facet labels), repeating the workflow cold-start
method verbatim so the two curves are directly comparable.

EXPLORATORY characterization. NO registry, NO hold-out contact, NO new labeling.
Uses the existing dev2 S3 labels only.

Method (identical to clara/moves cold-start on the workflow grammar):
  - Pool: dev2 turn labels (timestamped dev pool). Each turn already carries a
    workflow move (always), a reasoning argmax move (rz_move) and its max
    reasoning-prototype cosine (rz_amax). The S3 facet label is reconstructed
    deterministically as rz_move if rz_amax >= TAU_S3 else 'none' — the frozen
    strictness-registry operating point (S3, tau=0.195). No LLM, no new labels.
  - Target grammar: the within-reasoning storyline — consecutive NON-none
    reasoning moves within a conversation (none-excluded), K=11 reasoning moves.
    This is the "reasoning-register structure" whose detectability we curve.
  - Subsampling: nested random draws BY CONVERSATION at 2,5,10,20,35,50,75,100%.
    10 draws per size. Seed 20260719 (same as the workflow curve).
  - Battery per draw: P(next|current) over consecutive within-conversation
    reasoning moves; chi2; PER-DRAW label-shuffle permutation null -> z;
    Cramer's V = sqrt(chi2/(N*(K-1))); off-diagonal chi2 (survival beyond
    self-repetition). Detection threshold z>5. GO = emp_p<0.01 AND offdiag>dof.

For a matched-pool comparison (dev2 is a different, smaller pool than the
workflow_ts pool that produced the published 34/119/383 workflow benchmarks),
the same sweep is ALSO run on the workflow grammar of THIS dev2 pool, so the
reasoning crossing points can be read both against the published workflow
numbers and against a workflow curve on the identical pool.

Outputs (aggregate only; no text spans):
  reasoning_cold_start_curve.csv, reasoning_cold_start_results.json,
  reasoning_cold_start_curves.png
"""
import json, numpy as np
from collections import defaultdict
from pathlib import Path

SEED = 20260719
SIZES = [0.02, 0.05, 0.10, 0.20, 0.35, 0.50, 0.75, 1.00]
N_DRAWS = 10
N_PERM = 200
TAU_S3 = 0.195           # frozen strictness-registry S3 operating point
DETECT_Z = 5.0
POOL = Path("_pool/dev2_labels.jsonl")   # private; gitignored. See root README.

# Published workflow cold-start benchmarks (workflow_ts pool) for side-by-side.
WF_PUBLISHED = {
    "pool": "clara/moves/joint_v1/workflow_ts_labels.jsonl",
    "n_convs": 843, "n_transitions": 9620, "cramers_v": 0.166,
    "detection_convs_mean": 34, "detection_frac": 0.031,
    "detection_convs_every_draw": 119, "detection_frac_every_draw": 0.109,
    "stable_convs": 383, "stable_frac": 0.35, "stable_band": "+/-5% of V=0.166",
}


def load(pool):
    """Return per-conversation reasoning-move sequences (none-excluded) and
    workflow-move sequences (all turns), plus move indexers."""
    labs = [json.loads(l) for l in pool.read_text().splitlines() if l.strip()]
    for r in labs:
        r["ti"] = int(r["turn_index"])
        r["amax"] = float(r["rz_amax"])
        r["s3"] = r["rz_move"] if r["amax"] >= TAU_S3 else "none"
    rz_moves = sorted({r["rz_move"] for r in labs if r["rz_move"] != "none"})
    wf_moves = sorted({r["wf_move"] for r in labs})
    rz_idx = {m: i for i, m in enumerate(rz_moves)}
    wf_idx = {m: i for i, m in enumerate(wf_moves)}
    byc = defaultdict(list)
    for r in labs:
        byc[r["conversation_id"]].append(r)
    rz_seqs, wf_seqs = {}, {}
    for cid, rows in byc.items():
        rows = sorted(rows, key=lambda r: r["ti"])
        # none-excluded reasoning storyline: only reasoning-bearing turns, in order
        rz_seqs[cid] = [rz_idx[r["s3"]] for r in rows if r["s3"] != "none"]
        wf_seqs[cid] = [wf_idx[r["wf_move"]] for r in rows]
    return rz_seqs, wf_seqs, len(rz_moves), len(wf_moves)


def counts(seqs, K):
    T = np.zeros((K, K))
    for s in seqs:
        for a, b in zip(s, s[1:]):
            T[a, b] += 1
    return T


def chi2_of(T):
    rt = T.sum(1, keepdims=True); ct = T.sum(0, keepdims=True); N = T.sum()
    if N == 0:
        return 0.0
    E = rt @ ct / N; m = E > 0
    return float(((T - E)[m] ** 2 / E[m]).sum())


def battery(seqs, K, rng, n_perm=N_PERM):
    T = counts(seqs, K); n = int(T.sum())
    if n < 1:
        return None
    stat = chi2_of(T); V = float(np.sqrt(stat / (T.sum() * (K - 1))))
    allm = [m for s in seqs for m in s]; perm = np.empty(n_perm)
    for k in range(n_perm):
        pool = rng.permutation(allm); i = 0; ps = []
        for s in seqs:
            ps.append(list(pool[i:i + len(s)])); i += len(s)
        perm[k] = chi2_of(counts(ps, K))
    z = float((stat - perm.mean()) / perm.std()) if perm.std() > 0 else 0.0
    emp_p = float((1 + np.sum(perm >= stat)) / (1 + n_perm))
    Toff = T.copy(); np.fill_diagonal(Toff, 0)
    return dict(n_transitions=n, n_convs=len(seqs), chi2=stat, cramers_v=V,
                perm_z=z, emp_p=emp_p, offdiag_chi2=chi2_of(Toff),
                dof=(K - 1) * (K - 1))


def sweep(seqs, K):
    rng = np.random.default_rng(SEED)
    convs = np.array(list(seqs.keys())); n = len(convs); out = []
    for f in SIZES:
        k = max(1, int(round(f * n)))
        zs = []; Vs = []; ntr = []; gos = []; nc = []
        for _ in range(N_DRAWS):
            pick = rng.choice(convs, size=k, replace=False)
            ss = [seqs[c] for c in pick if len(seqs[c]) >= 2]
            r = battery(ss, K, rng)
            if r:
                zs.append(r["perm_z"]); Vs.append(r["cramers_v"])
                ntr.append(r["n_transitions"]); nc.append(r["n_convs"])
                gos.append(1 if r["emp_p"] < 0.01 and r["offdiag_chi2"] > r["dof"] else 0)
        out.append(dict(frac=f, k=k,
                        n_convs_med=int(np.median(nc)) if nc else 0,
                        n_trans_med=int(np.median(ntr)) if ntr else 0,
                        z_mean=float(np.mean(zs)) if zs else 0.0,
                        z_sd=float(np.std(zs)) if zs else 0.0,
                        z_min=float(np.min(zs)) if zs else 0.0,
                        V_mean=float(np.mean(Vs)) if Vs else 0.0,
                        V_sd=float(np.std(Vs)) if Vs else 0.0,
                        go=float(np.mean(gos)) if gos else 0.0))
    return out


def crossings(curve, V_full):
    """Interpolate the size (in fraction and #conversations) at which mean-z
    first clears DETECT_Z; where the weakest draw clears it; and where V_mean
    first enters and stays within +/-5% of V_full."""
    def interp_x(xs, ys, target):
        for i in range(1, len(xs)):
            if ys[i - 1] < target <= ys[i]:
                t = (target - ys[i - 1]) / (ys[i] - ys[i - 1])
                return xs[i - 1] + t * (xs[i] - xs[i - 1])
        return None
    fr = [c["frac"] for c in curve]
    zc = [c["z_mean"] for c in curve]
    zmin = [c["z_min"] for c in curve]
    Vm = [c["V_mean"] for c in curve]
    # convs axis uses total conversation count at 100%
    n_full = curve[-1]["k"]
    det_frac = interp_x(fr, zc, DETECT_Z)
    det_frac_every = interp_x(fr, zmin, DETECT_Z)
    lo, hi = 0.95 * V_full, 1.05 * V_full
    stable_frac = None
    for i, c in enumerate(curve):
        if lo <= c["V_mean"] <= hi and all(lo <= d["V_mean"] <= hi for d in curve[i:]):
            stable_frac = c["frac"]; break
    return dict(
        detection_frac=det_frac,
        detection_convs=round(det_frac * n_full) if det_frac else None,
        detection_frac_every_draw=det_frac_every,
        detection_convs_every_draw=round(det_frac_every * n_full) if det_frac_every else None,
        stable_frac=stable_frac,
        stable_convs=round(stable_frac * n_full) if stable_frac else None,
        stable_band="+/-5%% of V=%.3f" % V_full,
        n_convs_full=n_full,
    )


def plot(results, out_png):
    """Two-panel deliverable: (a) detection z vs conversations drawn,
    (b) Cramer's V stabilization vs conversations drawn. Reasoning (S3) vs the
    matched-pool workflow curve, with the published workflow benchmarks marked."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FixedLocator, NullLocator, FuncFormatter

    rz = results["reasoning"]; wf = results["workflow_dev2"]
    rzc, wfc = rz["curve"], wf["curve"]
    rzcr, wfcr = rz["crossings"], wf["crossings"]
    COL_RZ, COL_WF, GREY = "#c0392b", "#2c6fbb", "#8a8f99"

    def A(cv, k): return np.array([c[k] for c in cv])
    rz_k, wf_k = A(rzc, "k"), A(wfc, "k")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.8, 4.5))

    def clean_xlog(ax, ticks=(20, 50, 100, 200, 500)):
        ax.xaxis.set_major_locator(FixedLocator(ticks))
        ax.xaxis.set_minor_locator(NullLocator())
        ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{int(v)}"))

    # panel a — detection
    ax1.fill_between(rz_k, A(rzc, "z_min"), A(rzc, "z_mean") + A(rzc, "z_sd"), color=COL_RZ, alpha=0.12, lw=0)
    ax1.fill_between(wf_k, A(wfc, "z_min"), A(wfc, "z_mean") + A(wfc, "z_sd"), color=COL_WF, alpha=0.10, lw=0)
    ax1.plot(rz_k, A(rzc, "z_mean"), "-o", color=COL_RZ, ms=5, label="reasoning (S3)")
    ax1.plot(wf_k, A(wfc, "z_mean"), "-s", color=COL_WF, ms=4, label="workflow (same pool)")
    ax1.axhline(DETECT_Z, ls="--", color=GREY, lw=1)
    ax1.text(rz_k.max() * 0.98, DETECT_Z * 0.72, "detection  z = 5", color=GREY, ha="right", va="top", fontsize=7)
    for cr, col in [(rzcr, COL_RZ), (wfcr, COL_WF)]:
        if cr["detection_convs"]:
            ax1.plot([cr["detection_convs"]], [DETECT_Z], "v", color=col, ms=7, zorder=6)
    for xb in (34, 119):
        ax1.axvline(xb, color=GREY, ls=":", lw=0.7, alpha=0.55)
        ax1.text(xb, 1.6, f"pub {xb}", color=GREY, fontsize=6.5, ha="center", va="top", rotation=90)
    ax1.set_xscale("log"); ax1.set_yscale("log"); clean_xlog(ax1)
    ax1.set_xlabel("corpus size (conversations drawn)"); ax1.set_ylabel("permutation z")
    ax1.set_title("Detection: reasoning grammar needs more conversations", loc="left")
    ax1.legend(loc="lower right", frameon=False, fontsize=7)

    # panel b — stabilization
    ax2.axhspan(0.95 * rz["full_corpus"]["cramers_v"], 1.05 * rz["full_corpus"]["cramers_v"], color=COL_RZ, alpha=0.10, lw=0)
    ax2.axhspan(0.95 * wf["full_corpus"]["cramers_v"], 1.05 * wf["full_corpus"]["cramers_v"], color=COL_WF, alpha=0.08, lw=0)
    ax2.plot(rz_k, A(rzc, "V_mean"), "-o", color=COL_RZ, ms=5, label="reasoning V→%.3f" % rz["full_corpus"]["cramers_v"])
    ax2.plot(wf_k, A(wfc, "V_mean"), "-s", color=COL_WF, ms=4, label="workflow V→%.3f" % wf["full_corpus"]["cramers_v"])
    ax2.axhline(rz["full_corpus"]["cramers_v"], ls=":", color=COL_RZ, lw=1)
    ax2.axhline(wf["full_corpus"]["cramers_v"], ls=":", color=COL_WF, lw=1)
    for cr, col, yv in [(rzcr, COL_RZ, rz["full_corpus"]["cramers_v"]), (wfcr, COL_WF, wf["full_corpus"]["cramers_v"])]:
        if cr["stable_convs"]:
            ax2.plot([cr["stable_convs"]], [yv], "v", color=col, ms=7, zorder=6)
    ax2.axvline(383, color=GREY, ls=":", lw=0.7, alpha=0.55)
    ax2.text(383, A(rzc, "V_mean").max() * 0.99, "pub 383", color=GREY, fontsize=6.5, ha="center", va="top", rotation=90)
    ax2.set_xscale("log"); clean_xlog(ax2)
    ax2.set_xlabel("corpus size (conversations drawn)"); ax2.set_ylabel("Cramér's V")
    ax2.set_title("Effect size: inflated at small n, then settles", loc="left")
    ax2.legend(loc="upper right", frameon=False, fontsize=7)

    fig.tight_layout()
    fig.savefig(out_png, dpi=200, bbox_inches="tight")
    plt.close(fig)


def main():
    rz_seqs, wf_seqs, Krz, Kwf = load(POOL)
    print(f"pool: {POOL}  |  reasoning moves K={Krz}  workflow moves K={Kwf}")

    # full-corpus battery (correctness anchor)
    rng = np.random.default_rng(SEED)
    rz_full = battery([s for s in rz_seqs.values() if len(s) >= 2], Krz, rng, n_perm=1000)
    rng = np.random.default_rng(SEED)
    wf_full = battery([s for s in wf_seqs.values() if len(s) >= 2], Kwf, rng, n_perm=1000)
    print("reasoning full:", {k: rz_full[k] for k in ("n_convs", "n_transitions", "cramers_v", "perm_z", "offdiag_chi2")})
    print("workflow  full:", {k: wf_full[k] for k in ("n_convs", "n_transitions", "cramers_v", "perm_z", "offdiag_chi2")})

    rz_curve = sweep(rz_seqs, Krz)
    wf_curve = sweep(wf_seqs, Kwf)
    rz_cross = crossings(rz_curve, rz_full["cramers_v"])
    wf_cross = crossings(wf_curve, wf_full["cramers_v"])

    # write CSV
    import csv
    with open("clara/moves/reasoning_cold_start/reasoning_cold_start_curve.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["register", "frac", "k_convs_drawn", "n_convs_med", "n_trans_med",
                    "z_mean", "z_sd", "z_min", "V_mean", "V_sd", "go_rate"])
        for reg, cv in (("reasoning_S3", rz_curve), ("workflow_dev2", wf_curve)):
            for c in cv:
                w.writerow([reg, c["frac"], c["k"], c["n_convs_med"], c["n_trans_med"],
                            round(c["z_mean"], 3), round(c["z_sd"], 3), round(c["z_min"], 3),
                            round(c["V_mean"], 4), round(c["V_sd"], 4), round(c["go"], 3)])

    results = dict(
        analysis="cold-start learning curve, REASONING register (S3 facet), exploratory",
        pool="dev2 S3 labels (rz_amax >= %.3f); tr private, gitignored" % TAU_S3,
        tau_S3=TAU_S3, no_holdout_contact=True, no_new_labeling=True,
        registry="none (exploratory)", seed=SEED, sizes=SIZES,
        draws_per_size=N_DRAWS, perm_per_draw=N_PERM, detection_threshold_z=DETECT_Z,
        reasoning=dict(
            K=Krz, target="none-excluded within-reasoning storyline (consecutive non-none S3 moves)",
            full_corpus={k: rz_full[k] for k in ("n_convs", "n_transitions", "cramers_v", "perm_z", "offdiag_chi2", "emp_p")},
            crossings=rz_cross, curve=rz_curve),
        workflow_dev2=dict(
            K=Kwf, target="consecutive workflow moves (all turns), same dev2 pool",
            full_corpus={k: wf_full[k] for k in ("n_convs", "n_transitions", "cramers_v", "perm_z", "offdiag_chi2", "emp_p")},
            crossings=wf_cross, curve=wf_curve),
        workflow_published_benchmarks=WF_PUBLISHED,
    )
    Path("clara/moves/reasoning_cold_start/reasoning_cold_start_results.json").write_text(
        json.dumps(results, indent=2))
    plot(results, "clara/moves/reasoning_cold_start/reasoning_cold_start_curves.png")
    print("\nREASONING crossings:", json.dumps(rz_cross, indent=2))
    print("WORKFLOW(dev2) crossings:", json.dumps(wf_cross, indent=2))
    return results


if __name__ == "__main__":
    main()
