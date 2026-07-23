#!/usr/bin/env python3
"""
run_cross_register_longitudinal.py — first-pass longitudinal test of whether
nightly-consolidation transfer packets visibly reshape the conversational grammar.

EXPLORATORY. NO registry, NO hold-out contact, NO new labeling. Uses existing
dev labels only (dev2 two-facet labels + the dated reasoning-label docs for
packet timestamps).

Question
--------
Align the timestamped conversational turns with the dated transfer packets by
week. For each packet, do the two weeks of conversation PRECEDING it differ in
move-mixture from the two weeks FOLLOWING it? If consolidation reshapes the
conversational grammar, the move-mixture should shift across the packet boundary
MORE than it shifts across an arbitrary date.

Design
------
- Window: +/-14 days. before = [d-14, d), after = [d, d+14).
- Unit: distinct packet DATE (packets sharing a date share identical windows and
  are collapsed). Realized: 49 dated packets on 25 distinct dates, all with >=25
  conversational turns on each side.
- Two registers ("cross-register"):
    * workflow move mixture  (K=13, every turn labeled)
    * reasoning-facet mixture at the frozen S3 operating point (tau=0.195),
      'none' kept as a 12th category (K=12) so the mixture is defined for all turns.
- Move-mixture shift per date = Jensen-Shannon divergence (bits) between the
  before-window and after-window move-proportion vectors.

Two readouts
------------
1. MAGNITUDE vs a placebo null (primary). Any temporally-ordered before/after
   split of a drifting stream shows some JSD. So the null is not "no change" but
   "change across an ARBITRARY date." We draw many placebo dates (random dates in
   the same dense period, >=3 days from any real packet, >=25 turns/side) and
   compare the real-packet JSD distribution to the placebo JSD distribution
   (Mann-Whitney U + per-date z against the placebo mean). Real > placebo means
   packets mark SHARPER grammar changes than ordinary time passing.
   A within-window label-shuffle null (repartition the same before+after turns,
   keep sizes) gives each date its own boundary-significance z as a secondary check.
2. DIRECTION (which moves shift). For each move m, the paired vector across the
   25 dates of (proportion_after - proportion_before); Wilcoxon signed-rank test
   for a consistent direction, Benjamini-Hochberg across moves. Answers "how does
   the grammar get reshaped," not just "does it."

Outputs (aggregate only; no text spans):
  cross_register_results.json, cross_register_curve.csv, cross_register_figure.png
"""
import json, csv, datetime as dt
import numpy as np
from collections import defaultdict
from pathlib import Path
from scipy.stats import wilcoxon, mannwhitneyu

SEED = 20260719
W = 14                     # window half-width (days)
TAU_S3 = 0.195             # frozen strictness-registry S3 operating point
MIN_TURNS = 25             # min turns per window (all covered dates already exceed this)
N_PLACEBO = 500            # placebo dates
N_SHUFFLE = 2000           # within-window permutations per date
PLACEBO_GUARD = 3          # placebo dates kept >= this many days from any real packet

CONV = Path("_pool/dev2_labels.jsonl")            # private, gitignored
PACK = Path("_pool/tr_reasoning_labels.jsonl")    # private, gitignored


def jsd(p, q):
    """Jensen-Shannon divergence in BITS."""
    p = np.asarray(p, float); q = np.asarray(q, float)
    p = p / p.sum() if p.sum() > 0 else p
    q = q / q.sum() if q.sum() > 0 else q
    m = 0.5 * (p + q)
    def kl(a, b):
        mask = a > 0
        return float(np.sum(a[mask] * np.log2(a[mask] / b[mask])))
    return 0.5 * kl(p, m) + 0.5 * kl(q, m)


def load():
    # conversational turns: (ordinal, wf_idx, rz_idx) with S3 reasoning label
    crows = [json.loads(l) for l in CONV.read_text().splitlines() if l.strip()]
    WF = sorted({r["wf_move"] for r in crows})
    RZ = sorted({r["rz_move"] for r in crows if r["rz_move"] != "none"}) + ["none"]
    wfi = {m: i for i, m in enumerate(WF)}; rzi = {m: i for i, m in enumerate(RZ)}
    turns = []
    for r in crows:
        ts = r.get("timestamp")
        if not ts or ts == "None":
            continue
        o = dt.datetime.fromisoformat(ts).date().toordinal()
        s3 = r["rz_move"] if float(r["rz_amax"]) >= TAU_S3 else "none"
        turns.append((o, wfi[r["wf_move"]], rzi[s3]))
    turns.sort()
    tord = np.array([t[0] for t in turns])
    wf_arr = np.array([t[1] for t in turns])
    rz_arr = np.array([t[2] for t in turns])

    # dated packets
    prows = [json.loads(l) for l in PACK.read_text().splitlines() if l.strip()]
    pdocs = {}
    for r in prows:
        pdocs.setdefault(r["doc_id"], {"source": r["source"], "date": r.get("date")})
    packets = [(d, v["source"], dt.date.fromisoformat(v["date"]).toordinal())
               for d, v in pdocs.items()
               if v["date"] and v["date"] != "None" and v["source"] in ("transfer_packet", "noncv_packet")]
    return turns, tord, wf_arr, rz_arr, WF, RZ, packets


def mixes(tord, arr, K, o):
    """before/after proportion vectors over K move classes around ordinal date o."""
    b = (tord >= o - W) & (tord < o)
    a = (tord >= o) & (tord < o + W)
    if b.sum() < MIN_TURNS or a.sum() < MIN_TURNS:
        return None
    pb = np.bincount(arr[b], minlength=K).astype(float)
    pa = np.bincount(arr[a], minlength=K).astype(float)
    return pb, pa, int(b.sum()), int(a.sum())


def shuffle_z(tord, arr, K, o, rng, nsh=N_SHUFFLE):
    """within-window permutation: repartition before+after turns, keep sizes."""
    b = (tord >= o - W) & (tord < o); a = (tord >= o) & (tord < o + W)
    pool = np.concatenate([arr[b], arr[a]]); nb = int(b.sum())
    obs = jsd(np.bincount(arr[b], minlength=K), np.bincount(arr[a], minlength=K))
    null = np.empty(nsh)
    for k in range(nsh):
        pm = rng.permutation(pool)
        null[k] = jsd(np.bincount(pm[:nb], minlength=K), np.bincount(pm[nb:], minlength=K))
    z = (obs - null.mean()) / null.std() if null.std() > 0 else 0.0
    p = (1 + np.sum(null >= obs)) / (1 + nsh)
    return float(obs), float(z), float(p), float(null.mean())


def analyze_register(name, tord, arr, K, moves, packets, rng):
    # distinct packet dates with coverage
    date2pk = defaultdict(list)
    for d, s, o in packets:
        date2pk[o].append((d, s))
    dates = sorted(date2pk)
    recs = []
    for o in dates:
        m = mixes(tord, arr, K, o)
        if m is None:
            continue
        pb, pa, nb, na = m
        obs, z, p, nullmean = shuffle_z(tord, arr, K, o, rng)
        recs.append(dict(date=dt.date.fromordinal(o).isoformat(), ordinal=o,
                         n_packets=len(date2pk[o]), n_before=nb, n_after=na,
                         jsd=obs, shuffle_z=z, shuffle_p=p, shuffle_nullmean=nullmean,
                         prop_before=(pb / pb.sum()).tolist(),
                         prop_after=(pa / pa.sum()).tolist()))
    covered_ord = {r["ordinal"] for r in recs}

    # placebo dates: dense period spanned by covered packets, guard from real packets
    lo = min(covered_ord); hi = max(covered_ord)
    real_ords = set(o for _, _, o in packets)
    placebo = []
    tries = 0
    while len(placebo) < N_PLACEBO and tries < N_PLACEBO * 50:
        tries += 1
        o = int(rng.integers(lo, hi + 1))
        if any(abs(o - ro) < PLACEBO_GUARD for ro in real_ords):
            continue
        m = mixes(tord, arr, K, o)
        if m is None:
            continue
        pb, pa, _, _ = m
        placebo.append(jsd(pb, pa))
    placebo = np.array(placebo)

    real_jsd = np.array([r["jsd"] for r in recs])
    U, p_mw = mannwhitneyu(real_jsd, placebo, alternative="greater")
    # per-date z against placebo
    for r in recs:
        r["placebo_z"] = float((r["jsd"] - placebo.mean()) / placebo.std())

    # DIRECTION: paired per-move Wilcoxon across dates (after - before proportions)
    PB = np.array([r["prop_before"] for r in recs])
    PA = np.array([r["prop_after"] for r in recs])
    diff = PA - PB   # (n_dates, K)
    per_move = []
    for k in range(K):
        d = diff[:, k]
        if np.allclose(d, 0):
            stat, pv = np.nan, 1.0
        else:
            try:
                stat, pv = wilcoxon(d, zero_method="wilcox", alternative="two-sided")
            except ValueError:
                stat, pv = np.nan, 1.0
        per_move.append(dict(move=moves[k], mean_delta=float(d.mean()),
                             median_delta=float(np.median(d)),
                             frac_up=float((d > 0).mean()), wilcoxon_p=float(pv)))
    # BH correction across moves
    pvals = np.array([m["wilcoxon_p"] for m in per_move])
    order = np.argsort(pvals); ranks = np.empty_like(order); ranks[order] = np.arange(1, K + 1)
    bh = pvals * K / ranks
    bh = np.minimum.accumulate(bh[order][::-1])[::-1]
    bh_full = np.empty(K); bh_full[order] = bh
    for i, m in enumerate(per_move):
        m["wilcoxon_p_bh"] = float(min(1.0, bh_full[i]))
    per_move.sort(key=lambda m: m["wilcoxon_p_bh"])

    return dict(
        register=name, K=K, n_dates=len(recs),
        n_packets=sum(r["n_packets"] for r in recs),
        real_jsd_mean=float(real_jsd.mean()), real_jsd_median=float(np.median(real_jsd)),
        placebo_jsd_mean=float(placebo.mean()), placebo_jsd_median=float(np.median(placebo)),
        placebo_n=len(placebo),
        mannwhitney_U=float(U), mannwhitney_p_greater=float(p_mw),
        real_gt_placebo=bool(real_jsd.mean() > placebo.mean()),
        n_dates_shuffle_sig=int(sum(1 for r in recs if r["shuffle_p"] < 0.05)),
        per_date=recs, per_move=per_move,
        placebo_jsd=placebo.tolist(),
    )


def plot(out, out_png):
    """Three-panel deliverable: (a) real-packet vs placebo JSD for both registers,
    (b) per-packet workflow shift over time vs the placebo band, (c) direction of
    workflow reshaping (mean per-move delta, after - before)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.dates as mdates
    import datetime as _dt

    wf, rz = out["workflow"], out["reasoning_S3"]
    COL_WF, COL_RZ, COL_PL = "#2c6fbb", "#c0392b", "#8a8f99"
    wf_real = [r["jsd"] for r in wf["per_date"]]; wf_pl = wf["placebo_jsd"]
    rz_real = [r["jsd"] for r in rz["per_date"]]; rz_pl = rz["placebo_jsd"]
    rng = np.random.default_rng(1)

    fig = plt.figure(figsize=(12.6, 4.6))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.0, 1.35, 1.15], wspace=0.5)
    axA, axB, axC = (fig.add_subplot(gs[i]) for i in range(3))

    def strip(ax, x, vals, col, jit=0.08):
        xs = x + rng.uniform(-jit, jit, len(vals))
        ax.scatter(xs, vals, s=13, color=col, alpha=0.5, lw=0, zorder=3)
        ax.plot([x - 0.16, x + 0.16], [np.median(vals)] * 2, color=col, lw=2.2, zorder=4)

    # panel a
    strip(axA, 0, wf_pl, COL_PL); strip(axA, 0.45, wf_real, COL_WF)
    strip(axA, 1.25, rz_pl, COL_PL); strip(axA, 1.7, rz_real, COL_RZ)
    axA.set_xticks([0, 0.45, 1.25, 1.7]); axA.set_xticklabels(["placebo", "packet", "placebo", "packet"], fontsize=6)
    axA.set_ylabel("move-mixture shift, JSD (bits)")
    axA.set_title("Packets mark sharper shifts —\nin workflow, not reasoning", loc="left")
    axA.margins(y=0.14); yl = axA.get_ylim()
    axA.text(0.225, yl[1] * 0.99, "workflow", color=COL_WF, ha="center", va="top", fontsize=7, fontweight="bold")
    axA.text(1.475, yl[1] * 0.99, "reasoning", color=COL_RZ, ha="center", va="top", fontsize=7, fontweight="bold")

    def brack(ax, x1, x2, y, txt, col):
        ax.plot([x1, x1, x2, x2], [y, y + 0.002, y + 0.002, y], color=col, lw=0.8)
        ax.text((x1 + x2) / 2, y + 0.0035, txt, ha="center", va="bottom", fontsize=6, color=col)
    brack(axA, 0, 0.45, max(max(wf_real), np.percentile(wf_pl, 99)), "p=%.3f" % wf["mannwhitney_p_greater"], COL_WF)
    brack(axA, 1.25, 1.7, max(max(rz_real), np.percentile(rz_pl, 99)), "p=%.2f n.s." % rz["mannwhitney_p_greater"], COL_RZ)

    # panel b
    dates = [_dt.date.fromisoformat(r["date"]) for r in wf["per_date"]]
    jsdv = np.array([r["jsd"] for r in wf["per_date"]])
    sig = np.array([r["shuffle_p"] < 0.05 for r in wf["per_date"]])
    plmean = wf["placebo_jsd_mean"]; plsd = float(np.std(wf["placebo_jsd"]))
    axB.axhspan(plmean - plsd, plmean + plsd, color=COL_PL, alpha=0.15, lw=0)
    axB.axhline(plmean, color=COL_PL, ls="--", lw=0.9)
    axB.scatter([d for d, s in zip(dates, sig) if s], jsdv[sig], s=26, color=COL_WF, zorder=4, label="boundary sig (p<.05)")
    axB.scatter([d for d, s in zip(dates, sig) if not s], jsdv[~sig], s=26, facecolors="none", edgecolors=COL_WF, zorder=4, label="n.s.")
    axB.text(dates[0], plmean + plsd, " placebo mean ±1 sd", color=COL_PL, va="bottom", ha="left", fontsize=6)
    axB.set_ylabel("workflow move-mixture shift (JSD)")
    axB.set_title("Per-packet workflow shift over time\n(%d/%d dates: sharp boundary)" % (wf["n_dates_shuffle_sig"], wf["n_dates"]), loc="left")
    axB.legend(loc="upper right", frameon=False, fontsize=6, handletextpad=0.3)
    axB.xaxis.set_major_formatter(mdates.DateFormatter("%b %y"))
    for lab in axB.get_xticklabels():
        lab.set_rotation(30); lab.set_ha("right"); lab.set_fontsize(6)

    # panel c
    pm = sorted(wf["per_move"], key=lambda m: m["mean_delta"])
    names = [m["move"].replace("_", " ") for m in pm]
    delt = [m["mean_delta"] for m in pm]
    cols = [COL_WF if d > 0 else COL_PL for d in delt]
    y = np.arange(len(names))
    axC.barh(y, delt, color=cols, alpha=0.85); axC.axvline(0, color="k", lw=0.7)
    axC.set_yticks(y); axC.set_yticklabels(names, fontsize=5.5)
    axC.set_xlabel("mean Δ proportion (after − before)")
    axC.set_title("Direction of workflow reshaping\n(heterogeneous; none survives BH)", loc="left")
    axC.margins(x=0.2)

    for ax, L in ((axA, "a"), (axB, "b"), (axC, "c")):
        ax.text(-0.02, 1.06, L, transform=ax.transAxes, fontsize=12, fontweight="bold", va="bottom", ha="right")
    fig.subplots_adjust(left=0.06, right=0.985, top=0.86, bottom=0.17)
    fig.savefig(out_png, dpi=200, bbox_inches="tight")
    plt.close(fig)


def main():
    turns, tord, wf_arr, rz_arr, WF, RZ, packets = load()
    print(f"conv turns {len(turns)} | packets {len(packets)} | "
          f"distinct packet dates {len({o for *_ , o in [(0,0,o) for _,_,o in packets]})}")
    rng = np.random.default_rng(SEED)
    wf = analyze_register("workflow", tord, wf_arr, len(WF), WF, packets, rng)
    rz = analyze_register("reasoning_S3", tord, rz_arr, len(RZ), RZ, packets, rng)

    for res in (wf, rz):
        print(f"\n=== {res['register']} (K={res['K']}) — {res['n_dates']} dates, {res['n_packets']} packets ===")
        print(f"  real JSD mean {res['real_jsd_mean']:.4f} vs placebo {res['placebo_jsd_mean']:.4f} "
              f"| MW p(real>placebo)={res['mannwhitney_p_greater']:.4f} "
              f"| dates shuffle-sig {res['n_dates_shuffle_sig']}/{res['n_dates']}")
        print("  top directional movers (BH):")
        for m in res["per_move"][:5]:
            print(f"    {m['move']:<42s} Δ={m['mean_delta']:+.4f} up={m['frac_up']:.2f} "
                  f"p={m['wilcoxon_p']:.3f} bh={m['wilcoxon_p_bh']:.3f}")

    out = dict(analysis="cross-register longitudinal (consolidation vs conversational grammar), first pass, EXPLORATORY",
               window_days=W, tau_S3=TAU_S3, seed=SEED, min_turns_per_window=MIN_TURNS,
               n_placebo=N_PLACEBO, n_shuffle=N_SHUFFLE, placebo_guard_days=PLACEBO_GUARD,
               no_holdout_contact=True, no_new_labeling=True, registry="none (exploratory)",
               workflow=wf, reasoning_S3=rz)
    Path("clara/moves/cross_register_longitudinal/cross_register_results.json").write_text(json.dumps(out, indent=2))

    # curve/summary CSV: per-date JSD both registers
    wfd = {r["date"]: r for r in wf["per_date"]}
    with open("clara/moves/cross_register_longitudinal/cross_register_curve.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["date", "n_packets", "n_before", "n_after",
                    "wf_jsd", "wf_shuffle_z", "wf_placebo_z",
                    "rz_jsd", "rz_shuffle_z", "rz_placebo_z"])
        for r in rz["per_date"]:
            wr = wfd[r["date"]]
            w.writerow([r["date"], r["n_packets"], r["n_before"], r["n_after"],
                        round(wr["jsd"], 4), round(wr["shuffle_z"], 2), round(wr["placebo_z"], 2),
                        round(r["jsd"], 4), round(r["shuffle_z"], 2), round(r["placebo_z"], 2)])
    plot(out, "clara/moves/cross_register_longitudinal/cross_register_figure.png")
    print("\nwrote results + curve csv + figure")
    return out


if __name__ == "__main__":
    main()
