#!/usr/bin/env python3
"""
run_era_stability.py — retrospective, EXPLORATORY test of whether the
reasoning-facet transition grammar is a temporal invariant of the subject
while the workflow grammar drifts.

NO registry. NO hold-out contact (sealed sets seed 20260705 / hold2 untouched).
NO new labeling. Existing dev labels only (_pool/dev2_labels.jsonl, gitignored).
Only aggregate statistics, figures, and READMEs are committed.

Subject's hypothesis (stated in advance, verbatim in README):
  the reasoning-facet grammar is a temporal invariant of the subject — the
  engine that produces changes rather than a thing that changes — while the
  workflow grammar is circumstance-coupled and drifts. Prediction: cross-era
  stability of the reasoning transition structure is AT LEAST as high as
  workflow's across the same temporal gap.
Null worth respecting: both registers drift comparably, or reasoning's apparent
  stability is an artifact of its sparsity.

Method (matches retro-curves-v0 + the r=0.985 joint_v1 replication):
  * Era = conversation partitioned by conversation date (min turn timestamp).
    Primary: earliest-third vs latest-third. Secondary: year-by-year.
  * Workflow register: K=13, every turn labeled; transition = consecutive
    turns within a conversation (ordered by turn_index), pooled over the era.
  * Reasoning register: S3 reconstruction s3 = rz_move if rz_amax>=0.195 else
    none; K=11 facets; transition = consecutive pairs in the reasoning-labeled
    SUBSEQUENCE within a conversation (same as the published K=11 reasoning
    matrix — 'none' is not a state). This is why reasoning is sparser.
  * Cross-era stability per register: cell-wise Pearson r between the two eras'
    row-normalized P(next|cur) matrices (the "shape_corr_r" method that gave
    r=0.985), PLUS Jensen-Shannon divergence (bits) between the flattened
    transition distributions as a second lens.
  * Sparsity control (mandatory): subsample workflow transitions in each era
    down to that era's reasoning transition count, 100 draws, rebuild both era
    matrices, recompute cross-era r -> matched-size workflow distribution.
    Compare reasoning's cross-era r against it. Report raw AND controlled.
  * Uncertainty: bootstrap conversations within era (500 resamples) for CIs on
    each register's cross-era r; report whether intervals separate.
  * Composition guard: report per-era platform mix; rerun primary within
    openai_ts (the platform spanning both eras).
"""
import json, datetime as dt
from collections import defaultdict
from pathlib import Path
import numpy as np
from scipy.stats import pearsonr

HERE = Path(__file__).resolve().parent
POOL = HERE / "_pool" / "dev2_labels.jsonl"
RES = HERE / "results"; RES.mkdir(exist_ok=True)

TAU_S3 = 0.195
SEED = 20260723
N_MATCH = 100     # matched-size workflow subsample draws
N_BOOT = 500      # bootstrap conversation resamples
MIN_TRANS = 30    # minimum transitions in an era to attempt a register's r


# ---------------------------------------------------------------- data loading
def load():
    rows = [json.loads(l) for l in POOL.read_text().splitlines() if l.strip()]
    conv = defaultdict(list)
    for r in rows:
        conv[r["conversation_id"]].append(r)
    convs = {}   # cid -> dict(date, source, turns=[(turn_index, wf_move, s3_facet_or_None)])
    for cid, rs in conv.items():
        rs = sorted(rs, key=lambda r: r["turn_index"])
        ts = [dt.datetime.fromisoformat(r["timestamp"]) for r in rs
              if r.get("timestamp") and r["timestamp"] != "None"]
        cdate = min(ts).date() if ts else None
        turns = []
        for r in rs:
            facet = r["rz_move"] if (r["rz_move"] not in (None, "none")
                                     and float(r["rz_amax"]) >= TAU_S3) else None
            turns.append((r["turn_index"], r["wf_move"], facet))
        convs[cid] = dict(date=cdate, source=rs[0]["source"], turns=turns)
    WF = sorted({m for c in convs.values() for _, m, _ in c["turns"]})
    RZ = sorted({f for c in convs.values() for _, _, f in c["turns"] if f})
    return convs, WF, RZ


# ------------------------------------------------------- transition primitives
def wf_transitions(cids, convs, wfi):
    """all consecutive within-conversation workflow-move pairs, pooled."""
    out = []
    for cid in cids:
        seq = [wfi[m] for _, m, _ in convs[cid]["turns"]]
        out.extend(zip(seq, seq[1:]))
    return out

def rz_transitions(cids, convs, rzi):
    """consecutive pairs in the reasoning-labeled subsequence, pooled."""
    out = []
    for cid in cids:
        seq = [rzi[f] for _, _, f in convs[cid]["turns"] if f]
        out.extend(zip(seq, seq[1:]))
    return out

def counts_matrix(trans, K):
    T = np.zeros((K, K))
    for a, b in trans:
        T[a, b] += 1
    return T

def P_nextcur(T):
    """row-normalized P(next|current); empty rows stay zero (build_transition_analysis)."""
    rt = T.sum(1, keepdims=True)
    return np.divide(T, rt, out=np.zeros_like(T), where=rt > 0)

def shape_corr(T_a, T_b):
    """cell-wise Pearson r between two eras' P(next|cur) matrices (the r=0.985 method)."""
    Pa, Pb = P_nextcur(T_a).ravel(), P_nextcur(T_b).ravel()
    if Pa.std() == 0 or Pb.std() == 0:
        return float("nan")
    return float(pearsonr(Pa, Pb)[0])

def jsd_bits(T_a, T_b):
    """JSD (bits) between the two eras' flattened transition distributions."""
    p = T_a.ravel().astype(float); q = T_b.ravel().astype(float)
    if p.sum() == 0 or q.sum() == 0:
        return float("nan")
    p /= p.sum(); q /= q.sum(); m = 0.5 * (p + q)
    def kl(a, b):
        msk = a > 0
        return float(np.sum(a[msk] * np.log2(a[msk] / b[msk])))
    return 0.5 * kl(p, m) + 0.5 * kl(q, m)


# --------------------------------------------------------------- era machinery
def tertile_eras(convs):
    dated = [(c["date"], cid) for cid, c in convs.items() if c["date"]]
    dated.sort()
    n = len(dated); k = n // 3
    early = [cid for _, cid in dated[:k]]
    late = [cid for _, cid in dated[n - k:]]
    e_dates = [d for d, _ in dated[:k]]; l_dates = [d for d, _ in dated[n - k:]]
    meta = dict(
        n_conv_total=n, n_per_era=k,
        early_start=e_dates[0].isoformat(), early_end=e_dates[-1].isoformat(),
        late_start=l_dates[0].isoformat(), late_end=l_dates[-1].isoformat(),
        gap_months_boundary=round((l_dates[0] - e_dates[-1]).days / 30.44, 1),
        gap_months_median=round(
            (l_dates[len(l_dates)//2] - e_dates[len(e_dates)//2]).days / 30.44, 1),
    )
    return early, late, meta

def platform_mix(cids, convs):
    c = defaultdict(int)
    for cid in cids:
        c[convs[cid]["source"]] += 1
    return dict(c)


# ------------------------------------------------------- per-register analysis
def register_cross_era(reg, early, late, convs, idx, rng):
    K = len(idx)
    trans_fn = wf_transitions if reg == "workflow" else rz_transitions
    Te = counts_matrix(trans_fn(early, convs, idx), K)
    Tl = counts_matrix(trans_fn(late, convs, idx), K)
    ne, nl = int(Te.sum()), int(Tl.sum())
    r = shape_corr(Te, Tl); jsd = jsd_bits(Te, Tl)

    # bootstrap conversations within each era
    boot = []
    for _ in range(N_BOOT):
        be = list(rng.choice(early, size=len(early), replace=True))
        bl = list(rng.choice(late, size=len(late), replace=True))
        Tbe = counts_matrix(trans_fn(be, convs, idx), K)
        Tbl = counts_matrix(trans_fn(bl, convs, idx), K)
        if Tbe.sum() < MIN_TRANS or Tbl.sum() < MIN_TRANS:
            continue
        rr = shape_corr(Tbe, Tbl)
        if not np.isnan(rr):
            boot.append(rr)
    boot = np.array(boot)
    ci = [float(np.percentile(boot, 2.5)), float(np.percentile(boot, 97.5))] if len(boot) else [float("nan")]*2
    return dict(register=reg, K=K, n_trans_early=ne, n_trans_late=nl,
                cross_era_r=r, cross_era_jsd_bits=jsd,
                boot_mean=float(boot.mean()) if len(boot) else float("nan"),
                boot_ci95=ci, boot_n=len(boot),
                T_early=Te.tolist(), T_late=Tl.tolist()), Te, Tl

def matched_size_workflow(early, late, convs, wfi, r_ne, r_nl, rng):
    """subsample workflow transitions in each era down to reasoning's counts; N_MATCH draws."""
    we = wf_transitions(early, convs, wfi)
    wl = wf_transitions(late, convs, wfi)
    K = len(wfi)
    draws = []
    if r_ne < 2 or r_nl < 2 or len(we) < r_ne or len(wl) < r_nl:
        return np.array(draws)
    we = np.array(we); wl = np.array(wl)
    for _ in range(N_MATCH):
        se = we[rng.choice(len(we), size=r_ne, replace=False)]
        sl = wl[rng.choice(len(wl), size=r_nl, replace=False)]
        Te = counts_matrix(map(tuple, se), K)
        Tl = counts_matrix(map(tuple, sl), K)
        rr = shape_corr(Te, Tl)
        if not np.isnan(rr):
            draws.append(rr)
    return np.array(draws)


def run_split(name, early, late, convs, WF, RZ, rng):
    wfi = {m: i for i, m in enumerate(WF)}
    rzi = {m: i for i, m in enumerate(RZ)}
    wf, Twe, Twl = register_cross_era("workflow", early, late, convs, wfi, rng)
    rz, Tre, Trl = register_cross_era("reasoning_S3", early, late, convs, rzi, rng)

    # sparsity control: match workflow to reasoning's transition counts per era
    matched = matched_size_workflow(early, late, convs, wfi,
                                    rz["n_trans_early"], rz["n_trans_late"], rng)
    if len(matched):
        m_med = float(np.median(matched))
        m_ci = [float(np.percentile(matched, 5)), float(np.percentile(matched, 95))]
        # how extreme is reasoning's r relative to matched-workflow distribution
        frac_matched_le_reasoning = float(np.mean(matched <= rz["cross_era_r"]))
        reasoning_ge_matched_median = bool(rz["cross_era_r"] >= m_med)
    else:
        m_med = float("nan"); m_ci = [float("nan")]*2
        frac_matched_le_reasoning = float("nan"); reasoning_ge_matched_median = None

    # raw-vs-control disagreement flag
    raw_reasoning_lt_workflow = bool(rz["cross_era_r"] < wf["cross_era_r"])
    disagreement = bool(raw_reasoning_lt_workflow and reasoning_ge_matched_median) \
        if reasoning_ge_matched_median is not None else None

    # bootstrap CI separation
    ci_separate = None
    if not any(np.isnan(x) for x in wf["boot_ci95"] + rz["boot_ci95"]):
        ci_separate = bool(rz["boot_ci95"][0] > wf["boot_ci95"][1]
                           or wf["boot_ci95"][0] > rz["boot_ci95"][1])

    return dict(
        split=name,
        platform_mix=dict(early=platform_mix(early, convs), late=platform_mix(late, convs)),
        workflow=wf, reasoning_S3=rz,
        sparsity_control=dict(
            n_draws=len(matched), matched_workflow_median_r=m_med,
            matched_workflow_ci90=m_ci,
            matched_workflow_all=matched.tolist(),
            reasoning_r=rz["cross_era_r"],
            reasoning_ge_matched_median=reasoning_ge_matched_median,
            frac_matched_le_reasoning=frac_matched_le_reasoning,
        ),
        comparison=dict(
            raw_reasoning_r=rz["cross_era_r"], raw_workflow_r=wf["cross_era_r"],
            raw_reasoning_lt_workflow=raw_reasoning_lt_workflow,
            raw_vs_control_disagreement=disagreement,
            bootstrap_ci_separate=ci_separate,
        ),
    )


def verdict_for(primary):
    """SUPPORTED / NOT SUPPORTED / INCONCLUSIVE at current power."""
    rz = primary["reasoning_S3"]; wf = primary["workflow"]
    sc = primary["sparsity_control"]
    ge_med = sc["reasoning_ge_matched_median"]
    ci_sep = primary["comparison"]["bootstrap_ci_separate"]
    # reasoning bootstrap CI vs matched-workflow 90% band
    if ge_med is None or np.isnan(sc["matched_workflow_median_r"]):
        return "INCONCLUSIVE", "sparsity control could not be built (insufficient transitions)."
    rz_lo, rz_hi = rz["boot_ci95"]
    m_lo, m_hi = sc["matched_workflow_ci90"]
    # Hypothesis = reasoning AT LEAST as stable as (size-matched) workflow.
    if ge_med and rz_hi >= m_lo:
        # reasoning meets/exceeds size-matched workflow and CIs are compatible
        detail = ("at matched sample size, reasoning's cross-era shape correlation "
                  f"(r={rz['cross_era_r']:.3f}) is at or above the size-matched workflow "
                  f"median (r={sc['matched_workflow_median_r']:.3f}); reasoning is at "
                  "least as stable as workflow once sparsity is controlled.")
        return "SUPPORTED", detail
    if (not ge_med) and rz["cross_era_r"] < m_lo:
        detail = ("at matched sample size, reasoning's cross-era r "
                  f"(r={rz['cross_era_r']:.3f}) falls below the size-matched workflow "
                  f"5th percentile (r={m_lo:.3f}); reasoning is genuinely less stable "
                  "than workflow even after controlling for sparsity.")
        return "NOT SUPPORTED", detail
    detail = ("reasoning's cross-era r and the size-matched workflow distribution "
              "overlap without resolving; bootstrap CIs do not separate "
              f"(reasoning 95% CI {rz['boot_ci95']}, matched-workflow 90% band "
              f"{sc['matched_workflow_ci90']}). Underpowered to decide.")
    return "INCONCLUSIVE", detail


def main():
    convs, WF, RZ = load()
    rng = np.random.default_rng(SEED)
    early, late, meta = tertile_eras(convs)

    out = dict(
        analysis="era-stability-v0 — cross-era transition-grammar stability, EXPLORATORY",
        tau_S3=TAU_S3, seed=SEED, n_match_draws=N_MATCH, n_bootstrap=N_BOOT,
        no_holdout_contact=True, no_new_labeling=True, registry="none (exploratory)",
        workflow_moves=WF, reasoning_facets=RZ, era_meta=meta,
    )

    # primary: full pool, tertile split
    primary = run_split("primary_full_pool", early, late, convs, WF, RZ, rng)
    out["primary"] = primary
    verdict, verdict_detail = verdict_for(primary)
    out["verdict"] = verdict
    out["verdict_detail"] = verdict_detail

    # robustness: within openai_ts (spans both eras)
    early_oai = [c for c in early if convs[c]["source"] == "openai_ts"]
    late_oai = [c for c in late if convs[c]["source"] == "openai_ts"]
    out["robustness_openai_only"] = run_split("openai_ts_only", early_oai, late_oai,
                                              convs, WF, RZ, rng)

    # secondary: year-by-year adjacent pairs if counts permit
    byyear = defaultdict(list)
    for cid, c in convs.items():
        if c["date"]:
            byyear[c["date"].year].append(cid)
    years = sorted(byyear)
    yearly = []
    for ya, yb in zip(years, years[1:]):
        a, b = byyear[ya], byyear[yb]
        if len(a) >= 20 and len(b) >= 20:
            yearly.append(dict(year_a=ya, year_b=yb, n_a=len(a), n_b=len(b),
                               result=run_split(f"{ya}_vs_{yb}", a, b, convs, WF, RZ, rng)))
    out["secondary_year_by_year"] = yearly
    out["secondary_year_counts"] = {int(y): len(byyear[y]) for y in years}

    (RES / "results.json").write_text(json.dumps(out, indent=2))

    # ---- console summary
    p = primary
    print(f"eras: {meta['n_per_era']} conv/era | early {meta['early_start']}..{meta['early_end']} "
          f"| late {meta['late_start']}..{meta['late_end']} | gap {meta['gap_months_boundary']} mo (boundary)")
    print("platform mix:", p["platform_mix"])
    for reg in ("workflow", "reasoning_S3"):
        d = p[reg]
        print(f"  {reg:<13} r={d['cross_era_r']:.3f} JSD={d['cross_era_jsd_bits']:.3f}b "
              f"trans e/l={d['n_trans_early']}/{d['n_trans_late']} "
              f"bootCI={[round(x,3) for x in d['boot_ci95']]}")
    sc = p["sparsity_control"]
    print(f"  matched-workflow r: median={sc['matched_workflow_median_r']:.3f} "
          f"90%band={[round(x,3) for x in sc['matched_workflow_ci90']]} "
          f"(reasoning r={sc['reasoning_r']:.3f}, ge_median={sc['reasoning_ge_matched_median']})")
    print(f"  raw reasoning<workflow: {p['comparison']['raw_reasoning_lt_workflow']} | "
          f"raw-vs-control disagreement: {p['comparison']['raw_vs_control_disagreement']}")
    print(f"VERDICT: {verdict} — {verdict_detail}")
    return out


if __name__ == "__main__":
    main()
