# clara/moves/joint_v1 — Task 4 re-run with timestamped OpenAI + Task 1 expansion

Re-runs PR #48's joint analysis with `data/corpus/full_exports/openai_ts/` (the timestamped
raw parse, 1,114 convs / 9,215 turns, 100% timestamped, 2022-12→2026-02) replacing the
untimestamped `openai/` parse. Same hold-out discipline, same honesty about what stays underpowered.

## Headline: the timestamps did NOT widen the join — and that is the finding

Week-pairs with both registers active: **20 → still 20.** Adding 2.6× more dated workflow turns
(4,066 → 10713) changed nothing about the overlap, because **the binding
constraint was never workflow timestamps.** It is **reasoning-register sparsity**: reasoning material
is dated in only **23 weeks total** (2025-10 → 2026-06), 20 of which already overlapped workflow.
The now-132-week workflow span has no dated reasoning to align against before 2025-10.

PR #48 estimated timestamps would lift week-pairs "from ~20 toward ~100+". That estimate was wrong:
it assumed workflow was the bottleneck. This re-run corrects it.

## Task 4 — three hypotheses, three binnings, one honest verdict

| Test | weekly | daily | verdict |
|------|--------|-------|---------|
| **H_a workflow→reasoning** | V=0.272, p=0.7351 (n=21) | V=0.189, p=0.8292 (n=26) | **no reliable signal** |
| **H_b reasoning→workflow** | V=0.471, p=0.072 (n=19) | V=0.159, p=0.9412 (n=23) | **no reliable signal** |
| **H_c cross > within** | — | — | **no support** |

- **Fine-grained (13×11) is still underpowered** (0.3 pairs/cell). The high Cramér's V there (0.69–0.77) is a small-sample inflation artifact, not signal — perm p = 0.35 / 0.14.
- **The direction flips vs PR #48.** PR #48 favored workflow→reasoning (V=0.42); v1 favors reasoning→workflow (V=0.47, p=0.07). A conclusion that reverses when you swap one corpus for a strictly-better version of the *same register* is noise at ~20 pairs, not a directional effect. This is the most important negative result of the re-run.
- **What the denser corpus DID power:** within-workflow weekly transition now has **129 pairs** (14/cell) and is **null** (V=0.113, p=0.5219). The dominant weekly workflow super-class is essentially memoryless week-to-week — a confident statement PR #48's 42 pairs couldn't make.

**What would actually fix it:** not more workflow timestamps (132 weeks already). Date more *reasoning* material — recover dates on more packets/essays, or content-anchor undated reasoning docs onto the timeline. Until reasoning is dated across more of the workflow span, the cross-register question stays underpowered at any workflow density.

## Task 1 — workflow battery with the +255 recovered conversations: stable

9620 transitions across 843 conversations (openai_ts+claude).

- χ² = **3190** (dof 144, p<1e-300), permutation z = 178, Cramér's V = 0.166, off-diagonal χ² = 1372.
- **vs PR #48:** χ² 3335→3190, V 0.173→0.166, self-transition 23.1%→22.4%. Matrix shape correlates **r=0.985** with PR #48.
- ![task1 v1 heatmap](results/task1_heatmap_v1.png)

**Nothing shifts.** The ~255 recovered conversations reinforce the same structure. The tiny χ² dip reflects the raw tree-walk parse excluding abandoned regeneration branches (cleaner sequences), not a change in the finding. **Still GO.**

## Layout
- `classify_wf_ts.py`, `workflow_ts_labels.jsonl` — Task 1 re-classification.
- `results/task1_stats_v1.json`, `task1_counts_v1.npy` — Task 1 battery.
- `results/joint_analysis_v1.json`, `joint_v1_figure.png` — Task 4 join.
- `results/heldout_workflow_ts_labels.jsonl` — untouched 20%.

## Hygiene
20% held out by conversation (seed 20260704) before analysis; PR #47 & #48 hold-outs untouched; nothing trained on eval sets; reasoning labels reused from merged PR #48 unchanged. No production path touched.

_Generated with Claude Science._
