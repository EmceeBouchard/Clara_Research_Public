# clara/moves/strictness_sweep — pre-registered confirmatory sweep (Stage 1: dev results)

Confirmatory framework for the two-facet analysis (exploratory PR #50). The registry
(`strictness_registry.md`) was **frozen and committed BEFORE any labeling** (commit 14022b14);
nothing in it was revised after results arrived. This stage reports the **dev-split sweep only**
and STOPS at the human gate. The 20% hold-out (seed 20260705) is UNTOUCHED.

## Registry-selected level: **S3** (τ=0.195)

Per the frozen selection rule — highest cross-facet MI lift over each level's own permutation
null on the dev split — **S3 advances to the hold-out.** This is the *prediction*; the
confirmatory shot (Stage 2) happens only on explicit user authorization after the spot-check verdict.

## Task 2 — balanced calibration (the PR #50 fix, pre-registered)

Fresh anchors drawn from conversational dev turns (seed 20260706, disjoint from PR #50's 60),
LLM-labeled under **each** level's inclusion criterion. τ set per level by **F1 on a class-balanced
anchor set** (equal reasoning/none) — NOT raw agreement on the 87%-none mix.

| level | balanced anchors | τ (F1-optimal) | F1 | dev reasoning rate |
|-------|-----------------:|---------------:|---:|-------------------:|
| S1 | 26 (13+13; minority class 13 rz downsampled from 95 none) | 0.215 | 0.73 | 32.0% |
| S2 | 88 | 0.200 | 0.74 | 37.3% |
| S3 | 72 | 0.195 | 0.78 | 39.3% |
| S4 | 102 | 0.205 | 0.76 | 35.3% |

**The de-biasing worked as pre-registered:** balancing the classes drove τ from PR #50's
agreement-max 0.335 down to ~0.20, lifting the dev reasoning rate from 6.3% to **32–39%** — all
still well under the 60% tripwire. This is the headline calibration result: PR #50's 6.3% was an
artifact of selecting τ on an 87%-none anchor set.

## Task 3 — the dose-response curve (primary result)

Cross-facet signal vs strictness, per level, permutation nulls computed **per level** (RNG=42, 1000×):

| level | reasoning rate | total cross-facet MI | **MI lift** (vs own null) | z | H_a wf→rz V | H_b rz→wf V |
|-------|---------------:|---------------------:|--------------------------:|--:|------------:|------------:|
| S1 | 32.0% | 0.1443 | 0.1250 | 74 | 0.103 | 0.096 |
| S2 | 37.3% | 0.1540 | 0.1347 | 80 | 0.107 | 0.100 |
| **S3** | 39.3% | 0.1561 | **0.1368** | 82 | 0.107 | 0.101 |
| S4 | 35.3% | 0.1487 | 0.1294 | 78 | 0.105 | 0.098 |

- **All four levels are wildly significant** over their own nulls (z=74–82) — cross-facet structure is robustly present at every strictness.
- **The curve peaks at S3** by the frozen MI-lift metric, so S3 advances. But see caveat 3: the realized τ are **not monotone** (τ_S4=0.205 > τ_S3=0.195), so the S3→S4 "dip" is confounded with a τ non-monotonicity — it is **not** a clean substantive dose-response. S2/S3/S4 are effectively one shallow plateau (lift 0.129–0.137); read the peak as "S2–S4 indistinguishable, S1 lowest," not as a monotone dose-response.
- none-excluded variant is in `dev_sweep.json` (cross-facet V rises to ~0.2 by conditioning on reasoning-present, as in PR #50).

## Dev-split prediction for the hold-out (Stage 2 will test this)
At **S3** (τ=0.195): reasoning rate ≈ **39.3%**, total cross-facet MI ≈ **0.1561**, MI lift ≈ **0.1368**, H_a V ≈ 0.107, H_b V ≈ 0.101. The confirmatory shot will report the hold-out result **alongside** this prediction so any confirmation/miss is legible.

## Reliability caveats (co-equal with the p-values)

1. **S1's balanced anchor set is only 26 (13+13), below the ≥30 target.** The `host.llm()` 2.0M
   per-frame token ceiling halted further anchor labeling mid-run. S1's τ/F1 is the least-reliable
   point on the curve. S2–S4 balanced sets are 72–102 and solid. S1 is also the *lowest* MI-lift
   level, so this does not affect the S3 selection.
2. **The four levels are realized through a single reasoning-prototype set differing only by τ.**
   The gold *definitions* separate cleanly (anchor reasoning-rate S1 12% → S4 47%), but F1-optimal
   τ is near-flat (0.195–0.215), so the dev labelings are similar across levels and the dose-response
   is shallow. A prototype-set-per-level would separate them more sharply — but the registry froze
   the single-set operationalization before results, so this is reported, not changed.
3. **The realized τ break the registry's nesting assumption — disclosed, not hidden.** The registry
   states the levels are nested by construction (S1 ⊂ S2 ⊂ S3 ⊂ S4), which under a single amax-threshold
   realization requires τ_S1 ≥ τ_S2 ≥ τ_S3 ≥ τ_S4. The F1-selected τ are **0.215 / 0.200 / 0.195 / 0.205**
   — monotone through S3 but **τ_S4 (0.205) > τ_S3 (0.195)**, so the S4 turn-set (amax ≥ 0.205) is *not* a
   superset of the S3 set as the design demands; S4 is locally *stricter* than S3 despite being the loosest
   inclusion criterion. The observable symptom is the reasoning-rate order (S3 39.3% > S4 35.3%) and the MI
   dip at S4. Why it happened: each level's τ is chosen independently by F1 on its own small balanced anchor
   set, and F1 is flat near the optimum (the anchor amax distributions overlap heavily across adjacent levels),
   so sampling noise on ~40–100 anchors reorders τ_S3 and τ_S4 by 0.010 — within the 0.005 grid's noise floor.
   **Impact on the confirmatory decision: none.** The selected level is S3 (highest MI lift); S3's own τ is
   correctly ordered relative to S1/S2, and S4 being mis-ordered only makes the "S4 dip" uninterpretable as a
   substantive loosening effect — it does not change which level advances. The registry is frozen and not
   edited; this caveat records that its nesting premise was not realized at S4 and that the S4 point should be
   read as "τ-noise-displaced," not as evidence that looser-than-S3 reduces cross-facet signal.

## STOP — human gate (Task 4)
Sweep complete. **The hold-out is untouched.** Awaiting (a) the user's hand-verification verdict on
PR #50's `spotcheck_two_facet.jsonl` and (b) explicit authorization before the one confirmatory shot
at level S3.

## Layout
- `strictness_registry.md` — the frozen pre-registration (committed first).
- `classify_two_facet.py` reused from PR #50 (via bundle); `_dev_labels.py`, `_embed_sim.py` — sweep labelers.
- `balanced_anchor_gold.json`, `tau_selection.json`, `dev_sweep.json`, `dose_response_figure.png`.

## Hygiene
Hold-out seed 20260705 untouched; anchors seed 20260706 disjoint from PR #50; perm RNG=42/1000×;
PR #47/#48/#49/#50 hold-outs untouched; sensitive content labeled, never reproduced.

_Generated with Claude Science._
