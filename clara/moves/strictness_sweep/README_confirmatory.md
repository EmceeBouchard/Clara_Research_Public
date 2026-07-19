# Stage 2 — confirmatory shot (S3, τ=0.195) on the sealed hold-out

**Executed ONCE, as pre-registered. No second attempt, no τ adjustment, no registry edit.**
Authorization received; role-leak quarantine applied before labeling (3 contaminated hold-out
turns excluded). Whatever the number says, this is the headline.

## Verdict: **CONFIRMED**

The cross-facet structure S3 was selected on **replicates out-of-sample.** Every metric on the
sealed 20% hold-out (seed 20260705, 2,567 classifiable turns after quarantine, 2,293 turn-pairs)
lands **at or above** the dev-split prediction:

| metric | dev prediction (S3) | hold-out (confirmatory) | |
|--------|--------------------:|------------------------:|---|
| reasoning rate | 39.3% | **40.7%** | ✓ |
| total cross-facet MI | 0.156 | **0.246** | ✓ |
| **MI lift over null** | 0.137 | **0.157** (z=21, p=0.001) | ✓ |
| H_a wf→rz V (none-as-state) | 0.107 | **0.130** (χ²=428, p=5e-33) | ✓ |
| H_b rz→wf V (none-as-state) | 0.101 | **0.117** (χ²=346, p=4e-21) | ✓ |

none-excluded: H_a wf→rz V=0.170 (n=938), H_b rz→wf V=0.158 (n=951) — both strongly significant.

**Reading:** both directional cross-facet hypotheses are significant out-of-sample at the
pre-registered effect size. Within-facet MI (within-wf 0.202) still exceeds cross-facet per
direction — consistent with PR #50: the registers are more self- than cross-predictive, but the
cross-facet coupling is real and **replicates on unseen conversations.**

## What is and isn't confirmed
- **Confirmed:** the S3 cross-facet *signal* generalizes out-of-sample at the predicted magnitude.
  The pre-registration held — the level chosen by dev MI-lift produced the predicted hold-out effect.
- **Not claimed:** validation of the reasoning taxonomy itself. The human spot-check agreement was
  **58% (29/50)**, with structured error families pending as taxonomy-v2. The confirmatory result is
  about the cross-facet coupling at the registered operating point, not the per-move label quality.
- Sweep caveats carry over: the single-prototype-set operationalization makes the strictness levels
  shallow (τ near-flat), and the S4 nesting break is documented in the Stage-1 README. Role-leak
  quarantine (18 turns; 3 in hold-out) applied before labeling.

## Files
- `confirmatory_result.json` — full battery, both none-treatments, prediction-vs-hold-out.
- `confirmatory_figure.png` — the pre-registered comparison + MI-vs-null.
- `_holdout_labels.json` — hold-out dual labels (generated this shot).

_Generated with Claude Science._
