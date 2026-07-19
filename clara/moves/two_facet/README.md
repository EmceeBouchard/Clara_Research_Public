# clara/moves/two_facet — dual-facet turn labeling (EXPLORATORY)

**Governing principle:** reasoning is a *facet of a turn*, not a genre of document. PR #48
operationalized reasoning as essays+packets, which starved the joint analysis (20 week-pairs)
and forced `verifying_own_reasoning` into the *workflow* taxonomy. This relabels every
conversational turn with BOTH facets to fix that.

> **Status: EXPLORATORY — dev split (80%) only.** The 20% hold-out (seed 20260705) was NOT
> touched. A pre-registered strictness-sweep protocol will be the confirmatory framework; the
> hold-out is reserved for its single confirmatory shot.

## Verdicts up front

| # | Question | Verdict |
|---|----------|---------|
| **none rate** | Did the epistemic-ledger `none` label hold discriminative power? | **6.3% reasoning / 93.7% none — well UNDER the 60% tripwire** |
| **1** | Two-facet relabel of openai_ts+claude | **13,662 turns dual-labeled (dev: 10,377)** |
| **2** | Calibration on conversational anchors | **93.3% none-boundary / 90% full top-1 (n=60)** — vs PR #48's 31% |
| **3a** | workflow(t) → reasoning(t+1)? | **Significant** (χ²=448, z=20) but small (V=0.07) |
| **3b** | reasoning(t) → workflow(t+1)? | **Significant** (χ²=376, z=15) but small (V=0.06) |
| **3c** | cross-facet > within-facet information? | **No — within carries MORE** (MI 0.178 vs 0.034 bits) |
| **4** | Is `verifying_own_reasoning` smuggled reasoning? | **NOT SUPPORTED** — it's the *lowest*-reasoning workflow move |

## Task 1 & 2 — dual labeling + calibration done right

Every user turn (openai_ts + claude, timestamped) gets a workflow move (nearest of 13, always) AND a
reasoning move (nearest of 11) OR **`none`** if reasoning-prototype cosine < τ. τ=0.335 was calibrated on
**60 fresh LLM anchors drawn from conversational turns** (not packet/essay text — the PR #48 mistake),
stratified across sources and date-quarters, labeled by the epistemic-ledger test.

- **Anchor agreement: 93% on the none/reasoning boundary, 90% full top-1** — a step change from PR #48's 31%, because the anchor distribution now matches the target distribution.
- **Reasoning rate 6.3% (none 93.7%)** — the ledger test finds most ordinary turns do no claim-work. Well under the 60% tripwire.
- **`spotcheck_two_facet.jsonl`** (50 turns, 30 non-none across all 11 reasoning moves + 20 none, full text + both labels + confidences) is formatted for hand-verification. **That human verdict gates any downstream training.**

## Task 3 — turn-level cross-facet transitions

At turn resolution (no weekly bins), 9,284 turn-pairs. Reported **both** ways:

- **none-as-state (all turns):** all cross-facet transitions significant (H_a wf→rz χ²=448 z=20; H_b rz→wf χ²=376 z=15) but small effect (V=0.06–0.07); within-facet stronger (within-wf V=0.165, within-rz V=0.119).
- **none-excluded (reasoning-bearing turns only):** conditioning on "reasoning happened" concentrates the signal — cross-facet V jumps to **0.21–0.23** (H_a n=584, H_b n=603).
- **H_c by mutual information:** within-wf **0.178 bits** ≫ cross wf→rz 0.034 ≈ within-rz 0.033 > cross rz→wf 0.027. **The registers are more self-predictive than cross-predictive.** Cross-facet information is real but does not exceed within-facet.

## Task 4 — reconciliation: the smuggling hypothesis, refuted honestly

The premise predicted `verifying_own_reasoning` workflow turns would mostly carry a non-none reasoning facet.
**They carry the lowest** — 0.1% non-none, **0.0–0.12× base rate, robustly below base across the entire τ=0.25–0.36 band.**

Why: the *workflow* label `verifying_own_reasoning` actually captures short confirmations, corrections, and
factual checks ("Yes.", "You are wrong", "How to clean copper") — not epistemic claim-work. The reasoning
facet's ledger test correctly rejects them. PR #48's 8.3× persistence lift reflects a coherent *conversational*
cluster (short verify/confirm turns run in streaks), not displaced reasoning.

**Where the facets actually entangle:** reasoning most enriches under **venting_frustration (2.5×)** and
**grounding_in_current_events (2.4×)** — the user does claim-work *while* venting or reacting to events, not in a
labeled "reasoning" mode. PR #48's genre split missed this entirely because essays/packets are a different
register from these conversational reasoning bursts.

## Reliability caveat (stated as prominently as the p-values)

The reasoning rate is **highly τ-sensitive** (21% at τ=0.25 → 6.3% at τ=0.335 → 2% at τ=0.40), and the
max-agreement τ is biased toward strictness by the 87%-none anchor mix. Every effect is reported at the
calibrated τ=0.335; **the direction of every finding is stable across the 0.25–0.36 band** (verified). This is
why the run is exploratory and why the human spot-check gates downstream use — the confirmatory strictness
sweep will pin τ under pre-registration.

## Layout
- `classify_two_facet.py` — dual-facet classifier with calibrated `none` gate.
- `two_facet_labels.jsonl` — dev-split dual labels.
- `spotcheck_two_facet.jsonl` — 50-turn human-review file.
- `results/facet_calibration.json`, `cross_facet_analysis.json`, `reconciliation.json`, `two_facet_figure.png`.

## Hygiene
20% hold-out by conversation (seed 20260705) reserved untouched for the confirmatory protocol; PR #47/#48/#49
hold-outs untouched; no training on eval sets; sensitive content labeled, never reproduced at length.

_Generated with Claude Science._
