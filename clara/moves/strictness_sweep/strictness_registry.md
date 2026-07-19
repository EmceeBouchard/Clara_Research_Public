# Strictness-sweep confirmatory registry (FROZEN)

**Pre-registered before any labeling. Nothing below may be revised after results arrive.**
This is the confirmatory framework for the two-facet analysis (exploratory PR #50). The
exploratory findings inform this design but do not alter it. Committed as the first commit
on branch `strictness-sweep-confirmatory-v1`; frozen thereafter.

Corpus: timestamped conversational turns (openai_ts + claude). Facets per turn: workflow
move (existing 13-move taxonomy, always assigned) and reasoning move (existing 11-move
taxonomy) OR first-class `none`. Reasoning assigned iff the max reasoning-prototype cosine
similarity ≥ τ (level-specific). Hold-out: 20% by conversation, seed **20260705** (the PR #50
split), reserved untouched until Task 5.

Fixed seeds: anchor draw **20260706**; permutation nulls **RNG=42**, **1000 permutations**;
dev-split identity = the complement of the seed-20260705 hold-out.

---

## (a) Four operationalizations of the reasoning facet (increasing looseness)

The four levels are **nested** (S1 ⊂ S2 ⊂ S3 ⊂ S4) by construction: each looser level admits
everything the stricter one did, plus a new class of turn. Operationally, an anchor's gold
reasoning/none label is elicited from the LLM under each level's inclusion criterion; the
classifier realizes each level by a level-specific threshold τ_Sk (looser ⇒ lower τ ⇒ more
turns cross into "reasoning"). Because the levels are nested, τ_S1 ≥ τ_S2 ≥ τ_S3 ≥ τ_S4.

**S1 — explicit claim work only.** Reasoning iff the turn explicitly forms, tests, revises,
deprecates, or integrates a claim about what is held true.
- *Include:* "I think the mismatch means the cache is stale, not the query — here's why…";
  "That contradicts what you said earlier about X, so one of them is wrong."
- *Exclude:* a bare directive ("fix the import"); a plain question ("what's the capital of X");
  a preference ("I like the blue one"); a greeting; a confirmation ("yes", "correct").

**S2 — S1 + implicit diagnoses/hypotheses.** Also reasoning: directives or questions that
*carry* a diagnosis or hypothesis even if not stated as a claim.
- *Include:* "fix X — probably the Y mismatch" (directive + embedded diagnosis); "could the
  slowness be the index rebuild?" (question advancing a hypothesis).
- *Exclude (still none):* directive with no diagnosis ("rewrite this paragraph"); factual
  lookup with no hypothesis ("when did X ship").

**S3 — S2 + grounded evaluative judgments.** Also reasoning: evaluative judgments that state
their grounds.
- *Include:* "this approach is worse because it doubles the write latency"; "the essay is
  strong — the middle section earns the conclusion."
- *Exclude (still none):* ungrounded evaluation ("this is bad"; "I love it"); pure preference.

**S4 — any epistemic content beyond pure command/greeting/preference.** Reasoning unless the
turn is a pure command, greeting, social nicety, or bare preference/emotional expression with
no epistemic content at all.
- *Include:* most substantive turns that engage with truth, evidence, or reasoning in any way.
- *Exclude (none):* "hi"; "do X"; "thanks"; "I prefer the red"; pure venting with no claim.

## (b) τ-selection rule (PER LEVEL) — PRE-REGISTERED

For each level Sk, τ_Sk is chosen to **maximize F1 of the reasoning-vs-none decision on a
CLASS-BALANCED anchor set** (equal numbers of reasoning and none anchors under that level's
gold), NOT raw agreement on the natural ~87%-none mix. Rationale (PR #50 closing flag): raw
agreement on an 87%-none set is maximized by predicting "none", biasing τ toward strictness;
balancing the classes removes that bias. Ties in F1 broken by the smaller τ (looser), then by
higher balanced accuracy. τ swept on a fixed grid [0.10, 0.55] step 0.005.

## (c) Confirmatory selection rule — PRE-REGISTERED

The level advancing to the hold-out is the one with the **highest cross-facet mutual-information
lift over its own permutation null on the dev split**, where:
- cross-facet MI (total) = I(workflow_t ; reasoning_{t+1}) + I(reasoning_t ; workflow_{t+1}),
  computed **none-as-state** (all turn-pairs; identical denominator across levels).
- null: permute the *next*-facet label sequence within the dev turn stream (RNG=42, 1000×),
  recompute total cross-facet MI each time.
- **selection metric = MI_lift = observed_total_cross_MI − mean(null_total_cross_MI).**
- The level with the greatest MI_lift advances. Ties broken by higher permutation z-score,
  then by the stricter level (smaller k).

The none-excluded variant and the per-direction batteries (χ², permutation, off-diagonal
survival, effect sizes) are reported for every level as the dose-response curve, but they do
**not** enter the selection metric.

## Confirmatory shot (Task 5) — PRE-REGISTERED

On explicit user authorization only (after the human spot-check verdict), the registry-selected
level is applied **once** to the untouched seed-20260705 hold-out: label both facets, run the
full turn-level battery (χ², permutation null RNG=42/1000×, off-diagonal survival, effect
sizes, cross-vs-within MI, none-as-state and none-excluded). That result is the headline
regardless of outcome. No second attempts, no post-hoc levels, no τ adjustment after the shot.

## Reliability commitments

τ-sensitivity and anchor-agreement reliability are reported co-equally with p-values at every
level. Sensitive content is labeled, never reproduced at length. All seeds above are fixed.
