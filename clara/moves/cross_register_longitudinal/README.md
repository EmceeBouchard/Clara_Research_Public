# Cross-register longitudinal — does consolidation reshape the conversational grammar? (first pass)

**This is an exploratory first pass, not confirmation.** No registry, no hold-out
contact, no new labeling. It uses existing dev labels only. The question is
whether **nightly-consolidation transfer packets** leave a visible mark on the
*conversational* grammar: for each dated packet, do the two weeks of conversation
**before** it differ in move-mixture from the two weeks **after**?

## Verdict

| register | packet shift vs placebo | significance | reading |
|---|--:|---|---|
| **workflow** (K=13) | 0.062 vs **0.047** JSD | **Mann-Whitney p = 0.008** | **YES — packets mark sharper-than-chance shifts** |
| **reasoning** (S3, K=12) | 0.044 vs 0.037 JSD | p = 0.48 (n.s.) | **No** — no more than an arbitrary date |

**The consolidation boundary is visible in the *workflow* register but not the
reasoning register.** Across 49 dated packets on 25 distinct dates, the workflow
move-mixture shifts across a packet boundary by **more than it shifts across a
random date in the same period** (mean JSD 0.062 vs a placebo-date null of 0.047;
Mann-Whitney U, one-sided, p=0.008). **20 of 25** packet dates show a
boundary-shift larger than their own within-window shuffle null at p<0.05. The
reasoning-facet mixture shows no such effect (0.044 vs 0.037, p=0.48; only 10/25
dates individually significant).

![cross-register longitudinal](cross_register_figure.png)

- **Panel (a)** — real packet dates vs placebo dates, both registers. The workflow
  packet distribution sits above its placebo; the reasoning one does not.
- **Panel (b)** — per-packet workflow shift over time, against the placebo mean±1sd
  band. Most packets sit at or above the band; filled = boundary-significant.
- **Panel (c)** — *which* workflow moves shift (mean Δ proportion after − before,
  paired across the 25 dates). Directive/troubleshooting/credence-calibration tend
  up after packets; scope-reassessment and venting tend down. **But no single move
  survives Benjamini-Hochberg correction** (smallest BH p ≈ 0.66): the reshaping is
  real in *magnitude* but *heterogeneous in direction* — packets perturb the
  workflow mixture without a consistent per-move signature across all 25 dates.

## What this does and does not license

- **Supports:** consolidation events coincide with sharper-than-chance change in
  *how the user works with the assistant* (the workflow register), over and above
  ordinary topic drift. This is the first positive longitudinal signal that
  consolidation and conversation are coupled — the two-register joint analysis
  (PR #48/#50) could only test coupling *within* the aligned window and found it
  weak; this asks a different, temporal question and finds a magnitude effect.
- **Does not support:** any claim that consolidation *causes* the shift. The design
  is observational and correlational — packets are authored *because* something
  changed, so a packet boundary and a grammar change can share a common cause
  (a burst of activity, a project starting/ending) without the packet reshaping
  anything. The placebo-date null controls for smooth drift, not for
  activity-driven confounds. Direction is untested (before vs after are symmetric
  in JSD).
- **The reasoning-register null is genuinely a null, not just underpowered** in the
  same sense as the workflow test — both use the identical 49 packets / 25 dates.
  Its non-effect is consistent with the reasoning facet being sparser and noisier
  to label (see reliability caveat).

## Method

- **Alignment:** ±14-day windows. `before = [d−14, d)`, `after = [d, d+14)`.
- **Packets:** the dated packet corpus (12 transfer packets + 68 older packets that
  carry dates), spanning 2025-10-31 → 2026-06-28. Packets sharing a date share
  identical windows and are collapsed → **25 distinct dates**; 49 of the 80 dated
  packets have conversation on both sides (the other 31 fall after the last
  timestamped turn, 2026-06-03, so their "after" window is empty and they are
  excluded). All 25 covered dates have ≥25 turns per side.
- **Two registers:** workflow move mixture (K=13, every turn labeled) and the S3
  reasoning-facet mixture (`rz_amax ≥ 0.195`, `none` kept as a 12th class so the
  mixture is defined for all turns).
- **Shift metric:** Jensen-Shannon divergence (bits) between before- and
  after-window move-proportion vectors.
- **Null 1 (primary): placebo dates.** 500 random dates in the same dense period,
  kept ≥3 days from any real packet and requiring ≥25 turns/side. Real-packet JSDs
  are compared to placebo JSDs by Mann-Whitney U (one-sided, real > placebo). This
  is the honest null: any before/after split of a drifting stream shows *some* JSD,
  so the test is "sharper than an arbitrary date," not "any change at all."
- **Null 2 (secondary): within-window shuffle.** For each date, repartition the
  pooled before+after turns 2,000× keeping window sizes → per-date boundary z and p.
- **Direction:** per-move paired Wilcoxon signed-rank across the 25 dates on
  (after − before) proportion, Benjamini-Hochberg across moves.
- Seed 20260719.

## Files

- `run_cross_register_longitudinal.py` — the analysis. Reads private pools from
  `_pool/dev2_labels.jsonl` (turns + both facet labels) and
  `_pool/tr_reasoning_labels.jsonl` (packet dates); both gitignored.
- `cross_register_curve.csv` — per-date JSD + shuffle-z + placebo-z, both registers.
- `cross_register_results.json` — full results incl. per-date, per-move, and the
  placebo distributions.
- `cross_register_figure.png` — the three-panel deliverable figure.

## Honest caveats (co-equal with the p-values)

1. **Observational, not causal** (see above). Packets are written in response to
   change; coincidence of boundary and shift does not establish that consolidation
   drives the grammar.
2. **Small n of dates (25).** The magnitude test is powered (500 placebo dates on
   the other side), but the per-move direction test has 25 paired observations and
   K=13 comparisons — hence nothing survives BH. The direction panel is descriptive.
3. **Label reliability.** Both registers inherit the dev-label reliability caveats
   (S3 reasoning human spot-check ~58%); the reasoning null in particular could
   reflect label noise as much as a true absence of reshaping.
4. **Window choice.** ±14 days is one reasonable scale; the effect's dependence on
   window width is not swept here (a natural v1 follow-up, alongside a
   direction-of-time test and controlling for per-window activity volume).

*Exploratory first pass. No production path touched, no hold-out opened (sealed
sets seed 20260705 / hold2 untouched), no new labels created. Generated with
Claude Science.*
