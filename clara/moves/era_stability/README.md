# era-stability-v0 — is the reasoning grammar a temporal invariant?

**Exploratory, retrospective.** No registry, no hold-out contact (sealed sets
seed 20260705 / hold2 untouched), no new labeling. Existing dev labels only.
Scripts read a gitignored `_pool/`; only this README, `results/results.json`,
and `results/era_stability_figure.png` are committed.

## Subject's hypothesis (stated in advance, verbatim)

> the reasoning-facet grammar is a temporal invariant of the subject — the
> engine that produces changes rather than a thing that changes — while the
> workflow grammar is circumstance-coupled and drifts. Prediction: cross-era
> stability of the reasoning transition structure is AT LEAST as high as
> workflow's across the same temporal gap.

**The null worth respecting:** both registers drift comparably, or reasoning's
apparent stability is an artifact of its sparsity.

## Verdict

### SUPPORTED (at current power, on the sparsity-controlled comparison)

At matched sample size, the reasoning-facet transition grammar is at least as
stable across eras as the workflow grammar. The raw numbers point the other way
— and that raw-vs-controlled disagreement is itself the central finding (see
below). The support rests on the size-matched comparison, which is the fair one;
the bootstrap confidence intervals do **not** separate, so this is a
directionally consistent result at limited power, not a knock-down one.

## Data & eras

- Pool: `_pool/dev2_labels.jsonl` — 9,071 turns across 819 dated conversations,
  two platforms (`openai_ts` = 5,931 turns, `claude` = 3,140).
- Era = conversation binned by its date (earliest turn timestamp).
- **Primary split:** earliest third vs latest third (273 conversations each).
  - Early: **2022-12-10 → 2024-12-02**. Late: **2025-09-28 → 2026-06-01**.
  - Gap: **9.9 months** at the boundary (17.8 months median-to-median).
- **Secondary:** year-by-year adjacent pairs where counts permit (2024↔2025,
  2025↔2026; 2022/2023 too small: 8 and 11 conversations).

## Method (consistent with retro-curves-v0 and the r=0.985 joint_v1 replication)

- **Workflow register:** K=13 moves, every turn labeled. Transition = each
  consecutive within-conversation turn pair, pooled over the era.
- **Reasoning register:** S3 reconstruction `s3 = rz_move if rz_amax ≥ 0.195
  else none`; K=11 facets. Transition = consecutive pairs in the
  reasoning-labeled *subsequence* within a conversation (`none` is not a state —
  same construction as the published K=11 reasoning matrix). This is exactly why
  the register is sparser.
- **Cross-era stability = cell-wise Pearson r** between the two eras'
  row-normalized `P(next|cur)` matrices (the "shape_corr_r" method that produced
  r=0.985). Second lens: **Jensen-Shannon divergence** (bits) between the
  flattened transition distributions — lower JSD = more stable.
- **Sparsity control (mandatory):** subsample workflow transitions in each era
  down to that era's reasoning transition count, 100 draws, rebuild both era
  matrices, recompute cross-era r → a matched-size workflow distribution.
- **Uncertainty:** bootstrap conversations within era (500 resamples) → 95% CI
  on each register's cross-era r.
- **Composition guard:** the eras differ in platform mix (early is essentially
  one platform); the primary comparison is rerun within `openai_ts`, the
  platform spanning both eras.

## Result — primary split

| register | cross-era r (raw) | JSD (bits) | transitions early / late | bootstrap 95% CI |
|---|---|---|---|---|
| workflow (K=13)   | **0.442** | 0.156 | 1,134 / 3,596 | [0.261, 0.458] |
| reasoning (K=11)  | **0.377** | 0.313 | 207 / 1,606   | [0.108, 0.427] |

**Raw reading:** workflow looks *more* stable than reasoning (0.442 vs 0.377;
and workflow's JSD is lower). Taken at face value this favors the null.

**Size-matched reading (the fair one):** subsampling workflow down to reasoning's
transition counts collapses workflow's cross-era r to a **median of 0.289**
(5–95% band [0.165, 0.375]). Reasoning's r of 0.377 sits at the **96th
percentile** of that matched-workflow distribution — i.e. above the size-matched
workflow median. **At matched sample size, reasoning is at least as stable as
workflow.**

### The raw-vs-control disagreement IS a finding

Raw: reasoning (0.377) < workflow (0.442).
Size-matched: reasoning (0.377) > matched-workflow median (0.289).

The disagreement is exactly what the null "reasoning's apparent stability is an
artifact of its sparsity" predicts should *not* happen — but it happens in the
opposite direction. Reasoning is not *helped* by being sparse; it is *penalized*
by it. Workflow's raw advantage is a sample-size advantage (it has ~2–5× more
transitions per era; 5.48× in the primary early era). Once that is removed,
reasoning's transition shape is the
more era-invariant of the two. This flip is stable across splits:

| split | raw wf | raw rz | matched-wf median | reasoning ≥ matched median? | reasoning percentile in matched |
|---|---|---|---|---|---|
| primary (tertile, 9.9 mo)      | 0.442 | 0.377 | 0.289 | yes | 96% |
| openai-only (platform control) | 0.429 | 0.320 | 0.218 | yes | 85% |
| 2024 vs 2025                   | 0.509 | 0.354 | 0.340 | yes | 57% |
| 2025 vs 2026                   | 0.786 | 0.789 | 0.673 | yes | 100% |

Reasoning meets or exceeds the size-matched workflow median in **4 / 4** splits.
The raw ordering (workflow > reasoning) holds in 3 of 4 and disappears once size
is matched — the one exception (2025↔2026) is the split where the two registers
have comparable counts, and there they are simply equal (0.789 vs 0.786).

## Robustness — within `openai_ts` (spans both eras)

Restricting to the single platform present in both eras (removes the early=one-
platform composition confound): workflow raw 0.429, reasoning raw 0.320,
matched-workflow median 0.218, reasoning at the 85th percentile of the matched
distribution. Same pattern — reasoning ≥ size-matched workflow. The composition
confound does not manufacture the result.

## Honest limitations (why not a stronger verdict)

- **Bootstrap CIs overlap.** Reasoning's 95% CI [0.108, 0.427] and workflow's
  [0.261, 0.458] overlap heavily; they do not separate in any split. The
  size-matched *point* comparison is consistent and directionally clear, but the
  interval evidence is underpowered — this is "SUPPORTED at current power," not
  "established."
- **Absolute stability is modest.** Cross-era r ≈ 0.38–0.44 over a ~10-month
  gap is a moderate, not high, shape correlation for both registers. The claim is
  strictly *relative* (reasoning ≥ workflow at matched size), not that the
  reasoning grammar is highly invariant in absolute terms.
- **Reasoning label noise.** The S3 reasoning classifier agrees with LLM gold
  anchors only ~31% top-1 (per the published reasoning-register caveat). Label
  noise attenuates cross-era r; if anything it works *against* the hypothesis,
  so the direction is conservative — but the absolute values are bounded by it.
- The reasoning register defined over a within-conversation *subsequence* is a
  different transition object than workflow's turn-adjacent one; the size-matched
  control equalizes sample size, not this structural difference.

## Files

- `run_era_stability.py` — analysis (reads gitignored `_pool/dev2_labels.jsonl`).
- `results/results.json` — all matrices, correlations, JSDs, bootstrap CIs, and
  the matched-size distributions for every split.
- `results/era_stability_figure.png` — (a) primary split raw vs size-matched
  with CIs; (b) reasoning r vs size-matched workflow band across all four splits.
- `_pool/` — gitignored; not committed (sovereignty convention).

*seed 20260723 · τ_S3 0.195 · 100 matched-size draws · 500 bootstrap resamples*
