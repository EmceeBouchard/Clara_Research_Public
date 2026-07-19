# Taxonomy-v2 registry (FROZEN — "brass ring")

**Pre-registered before any labeling. Nothing below may be revised after results arrive.**
Confirmatory framework for the v2 reasoning facet, incorporating the user's hand-verified
spot-check error families (58% agreement on PR #51's S3 spot-check). Committed as the first
commit on branch `taxonomy-v2-brass-ring`; frozen thereafter.

The question on trial: **is the reasoning facet weighted correctly** — measured as (a) agreement
with the user's hand-verified judgment on a fresh spot-check, and (b) whether the sharpened facet
reveals generalizable within-reasoning transition structure (the pilot's **V=0.45 on 137 pairs**
is the number under test).

## (i) v2 reasoning criteria = S3 base + user spot-check error families

Base: the S3 operationalization (S2 + grounded evaluative judgments; reasoning iff a turn forms,
tests, revises, deprecates, or integrates a claim about what is held true). v2 ADDS the following
verbatim rules distilled from the user's spot-check corrections:

**Specificity razor (user: "it lives in the specificity of the question").**
- A *vague* question is data-gathering → **none**. ("what's a good cocktail?", "how do circadian
  rhythms work?")
- A *specific* question is usually a hypothesis under test → **reasoning**. The specificity encodes
  a claim the user is checking. ("does the Tom Collins pair because the citrus cuts the gin's
  botanicals, or am I overthinking it?")

**Question-list boost.** Multiple questions in one prompt = thinking-through → raise reasoning
confidence. A turn stacking several questions is working a problem, not just querying.

**Exclusions (→ none), verbatim:**
- Stating known facts (the user asserting something already established, not forming a claim).
- Pure clarification requests ("what do you mean by X?").
- Leading-the-model-by-the-hand (walking the assistant stepwise through a task with no claim-work).
- Pure emotional expression (venting with no epistemic content).
- **BUT** a turn that *shifts into reasoning mid-stream* counts as reasoning (a vent that turns into
  a diagnosis; a command that lands on a hypothesis).

## (ii) Workflow-side fix

Disambiguate **correcting_the_assistant** (asserting the assistant is *wrong* — an epistemic
challenge) from **asking/requesting detail** (a neutral request for more, no wrongness claim).
Both confusion directions appeared in the spot-check (correct-turns labeled as requests, and
requests labeled as corrections). The v2 workflow prototype for correcting_the_assistant is
tightened toward explicit wrongness-assertion; detail-requests route to directive_task_command
or quick_factual_lookup.

## (iii) Fresh hold-out (sealed before any v2 labeling)

The prior DEV pool (1,093 convs = everything except the spent PR #51 hold-out) is re-split
**75/25 by conversation, seed 20260708**:
- **dev2 = 820 convs (9,086 classifiable turns; 9,071 after the role-leak quarantine)** — the only
  data v2 labeling/calibration touches.
- **hold2 = 273 convs (2,006 turns) — SEALED** until the single confirmatory shot (Task 5).
- The **spent PR #51 hold-out (274 convs, seed 20260705) is EXCLUDED from everything in v2** — not
  in dev2, not in hold2, not in calibration.
Split ids recorded in `_v2_split.json` before any labeling.

## (iv) Confirmatory targets (stated now, before results)

1. **Finding (a) — agreement:** v2-vs-user agreement **≥ 75%** on a fresh 40-turn spot-check
   (dev2, hand-verified by the user). This is the primary bar; the agreement number IS the finding.
2. **Finding (b) — structure:** within-reasoning transition structure **significant on the sealed
   hold2** (χ², permutation null RNG=42/1000×, none-excluded), with effect size reported **against
   the pilot's V=0.45** (137 pairs). Confirmation = significant AND V within a credible band of the
   pilot (not a collapse to noise); the headline is the number regardless of outcome.

## Fixed procedure (established, unchanged)

- τ per level/criterion by **balanced-F1** on a class-balanced anchor set (equal reasoning/none),
  grid [0.10, 0.55] step 0.005, ties → smaller τ then higher balanced accuracy.
- v2 anchors drawn fresh from dev2 conversational turns, **disjoint from all 169 prior anchor ids**
  (PR #50's 60 + the strictness sweep's balanced set), seed **20260709**.
- Permutation nulls RNG=42, 1000×. Both none-treatments (none-as-state AND none-excluded) reported.
- Role-leak quarantine manifest applied before labeling. Sensitive content labeled, never reproduced.
- Reliability caveats stated co-equal with p-values.

## Confirmatory shot (Task 5) — one shot

On explicit user authorization only (after the Task-4 spot-check verdict), apply the v2 criteria at
the balanced-F1 τ to the sealed hold2 **once**: within-reasoning transition battery (none-excluded)
+ cross-facet battery, reported against the dev2 predictions and the pilot V=0.45. No adjustments
after results. Headline regardless of outcome.
