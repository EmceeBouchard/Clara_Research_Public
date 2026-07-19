# clara/moves — two-register analysis (workflow + reasoning) and the joint question

Extends PR #47's epistemic-move work across two registers of the corpus and tests
whether they predict each other over time. No production path touched. 20% of every
dataset held out **before** analysis; the PR #47 hold-out is untouched.

## Verdicts up front

| # | Question | Verdict |
|---|----------|---------|
| **1** | Workflow sequences on **uncapped** data (openai+claude, true consecutive, 9330 transitions) | **GO — strengthens** |
| **2** | Reasoning-register taxonomy (essays + packets + 89 non-conv docs) | **11 moves, built & validated** |
| **3** | Reasoning-register sequences carry signal? | **GO — with a label-reliability caveat** |
| **4a** | Workflow(t) → Reasoning(t+1)? | **Suggestive, not significant** (V=0.42, p=0.12) |
| **4b** | Reasoning(t) → Workflow(t+1)? | **No signal** (V=0.23, p=0.84) |
| **4c** | Cross-register > either register alone? | **No** — cross ≈ within, none significant |

---

## Task 1 — workflow register, uncapped: GO strengthens

Applied the PR #47 13-move classifier to **9330 true-consecutive transitions**
across 680 conversations (10219 labeled
user turns — ~14× PR #47's capped 854).

- χ² = **3335** (dof 144, p < 1e-300) — up from PR #47's 360.
- Permutation p = 0.0004997501249375312, **z = 188** (PR #47: z=13).
- Off-diagonal χ² = 1326 ≫ dof — signal survives removing self-repetition.
- **Effect size regularizes down:** Cramér's V 0.17 vs PR #47's 0.24. With 18× the
  data the *significance* explodes while V settles toward its true value — capped 5-turn samples
  over-concentrated within-conversation runs and inflated apparent structure.
- **Matrix shape: same structure, refined.** New vs old P(next|cur) correlate Pearson r=0.698.
  Biggest change: `verifying_own_reasoning` self-persistence 0.46→0.22 (a capping artifact corrected).
  Self-transition rate stable (23% vs 24%): mode-persistence is real.

![workflow uncapped](workflow_uncapped/results/transition_heatmap_uncapped.png)

## Task 2 — reasoning-register taxonomy: 11 moves, validated

Grounded open coding over 120 stratified passages → **11 reasoning moves** in
`reasoning/taxonomy_reasoning_v0.md` (≥3 verbatim examples + inclusion/exclusion each).
805 passages labeled by a deterministic embedding classifier → `reasoning/reasoning_labels.jsonl`.

**Honest reliability:** reasoning moves are semantically entangled. The classifier agrees with 36 LLM gold
anchors 31% top-1 / 36% top-2
(9% chance), and matches the packets' self-announced supersession/synthesis free labels 50%.
Anchors are source-skewed, so this understates agreement on discriminable moves — but this register is
genuinely noisier to label than the workflow one. (4 of 40 anchors triggered a false-positive injection
refusal from the utility model on the packets' imperative phrasing — noted in the taxonomy doc.)

## Task 3 — reasoning-register sequences: GO (with caveat)

719 transitions across 74 documents, 11 moves.

- χ² = **771** (dof 100, p = 4e-104); permutation z = 48; Cramér's V = 0.33.
- Off-diagonal χ² = 191 > dof 100 — survives removing self-persistence (high here, 37%: worked prose stays in a mode).
- **Caveat:** GO is robust in the *labels*; the underlying-move signal is bounded by ~31% label reliability. Human adjudication of a sample is the v1 follow-up.

![reasoning](reasoning/results/reasoning_heatmap.png)

## Task 4 — the joint question: honest, partly underpowered

Only **Claude** conversations are timestamped and only some packets are dated, so the alignable overlap is
a **215-day window** (2025-10-31 → 2026-06-03) with **20 weeks where both registers are active**.
OpenAI has no timestamps and is excluded from the join.

- **Full-resolution (13×11) weekly lead-lag is UNDERPOWERED** — ~20 week-pairs over 143 cells (0.13–0.15 pairs/cell). Not tested at that resolution; that would be numerology.
- **Coarsened to 3×3 super-classes** (workflow OPERATE/INQUIRE/EXPRESS; reasoning CONSTRUCT/CRITIQUE/REVISE), ~2.2 pairs/cell — powered enough to report:
  - **H_a workflow→reasoning:** χ²=7.45, p=0.11, perm p=0.12, **V=0.42** — suggestive, not significant.
  - **H_b reasoning→workflow:** χ²=2.06, p=0.72, perm p=0.84, **V=0.23** — no signal.
  - **H_c cross vs within:** cross wf→rz V=0.42 vs within wf→wf V=0.32, rz→rz V=0.44. Cross is *comparable to*, not *greater than*, within-register — none reach p<0.05. **No support for "cross > either alone."**
- **Directional finding:** the only above-chance-magnitude effect points **workflow → reasoning** (V=0.42 vs reverse 0.23), consistent with working sessions feeding later consolidation — but at 21 lead-lag pairs (from the 20 both-active weeks) it can't be confirmed.
- **What would fix it:** recover OpenAI conversation timestamps (~2.7× the dated workflow turns, fills the pre-2025-10 window) and date more reasoning material (only 19 transfer-packet sections + 603 old-packet units carry dates). Together that lifts week-pairs from ~20 to ~100+ and powers the full-resolution test.

![joint](reasoning/results/joint_register_figure.png)

## Layout

- `workflow_uncapped/` — Task 1: `classify_workflow.py`, `workflow_labels.jsonl`, `results/`.
- `reasoning/` — Tasks 2–4: `taxonomy_reasoning_v0.{md,json}`, `classify_reasoning.py`, `reasoning_labels.jsonl`, `results/` (reasoning stats+heatmap, `classifier_validation.json`, `joint_register_analysis.json`, `joint_register_figure.png`, held-out labels).

## Scope & hygiene

- Hold-outs (20%, seed 20260703): workflow by conversation (223 convs); reasoning by document (21 docs). PR #47's hold-out untouched. Nothing trained on eval sets.
- Sensitive personal material in essays/packets was labeled and analyzed, **not reproduced at length** — reports quote only short grounding snippets.

_Generated with Claude Science._
