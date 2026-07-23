# Reasoning-facet cold-start — when does the reasoning-register grammar come online?

**This is exploratory characterization, not confirmation.** No registry, no
hold-out contact, no new labeling. It repeats the workflow cold-start method
verbatim on the **already-labeled S3 reasoning-facet** dev pool, to answer: at
what corpus size does the reasoning-register transition structure become
*detectable* (permutation z > 5), and at what size does its effect estimate
*stabilize*? Results are reported beside the published workflow cold-start
benchmarks (34 / 119 / 383 conversations). Per FIELD_MANUAL, exploration and
confirmation are kept distinct; this is squarely exploration.

## Headline

| milestone | reasoning (S3) | workflow (same dev2 pool) | workflow (published) |
|---|--:|--:|--:|
| **detection** — mean z first clears 5 | **~65 conversations** | ~24 | **~34** |
| **detection** — *weakest of 10 draws* clears 5 | **~94 conversations** | ~45 | **~119** |
| **stabilization** — V enters & stays in ±5% band | **~410 conversations** | ~614 | **~383** |
| full-corpus effect size (Cramér's V) | **0.204** | 0.169 | 0.166 |
| full-corpus n_transitions | 3,104 | 8,252 | 9,620 |

**The one-line finding:** the reasoning-register grammar is real and detectable,
but in *conversation* terms it comes online **later** than the workflow grammar —
it takes roughly **2× the conversations** to detect (~65 vs ~24 on the same pool;
~94 vs ~45 for the every-draw-detects floor). The reason is structural, not
statistical: only about **55% of conversations carry two or more reasoning-bearing
turns** (355 of 640 multi-turn conversations at S3), so a given number of *drawn
conversations* yields far fewer reasoning *transitions*. On a per-**transition**
axis the two registers nearly coincide — the reasoning grammar is not intrinsically
harder to see, there is just less of it per conversation.

![cold-start curves](reasoning_cold_start_curves.png)

## Reading the figure against the workflow benchmarks

- **Panel (a), detection.** x-axis is corpus size in conversations drawn, so it is
  directly comparable to the published 34/119 workflow numbers (dotted "pub"
  lines). The reasoning curve (red) crosses z=5 to the *right* of the workflow
  curve (blue): more conversations needed. Both climb steeply and monotonically
  thereafter (reasoning to z≈85 at full corpus, workflow to z≈160).
- **Panel (b), stabilization.** Cramér's V is **inflated at small n** for both
  registers — the small-sample flatter FIELD_MANUAL.md documents (Part 3:
  "Small samples flatter … a V=0.24 became 0.17 at 14× the data"). Reasoning V
  starts at ~0.45 at the 2% size (more than double its settled 0.204) and decays
  into its ±5% band by ~50% of the pool (~410 conversations). Reporting the
  reasoning effect size before that point would overstate it.
- **The reasoning effect is genuinely larger than workflow** at full corpus
  (V=0.204 vs 0.169) and its off-diagonal χ² (498, dof 100) far exceeds dof, so
  the structure survives removing self-repetition. The reasoning storyline is
  *sparser but more strongly patterned* once it appears.

## Why two workflow curves

The published 34/119/383 benchmarks were computed on the larger `workflow_ts`
pool (843 conversations, 9,620 transitions). This run's pool is the **dev2**
two-facet pool (640 multi-turn conversations, 8,252 workflow transitions), which
is where the S3 *reasoning* labels live — the two facets must come from the same
turns for the comparison to be fair. So the workflow curve is **re-run on dev2**
as the matched-pool control, and the published numbers are shown alongside as the
external reference. The dev2 workflow curve reproduces the published shape
(V→0.169 vs 0.166; detection a few conversations earlier because dev2's workflow
transitions are slightly denser per conversation).

## Method (identical to the workflow cold-start, by design)

- **Pool:** dev2 per-turn labels (private; see root README — the corpus is never
  published). Each turn carries a workflow move (always), a reasoning argmax move,
  and its max reasoning-prototype cosine `rz_amax`. The **S3 facet label** is
  reconstructed deterministically as the reasoning move if `rz_amax ≥ 0.195`
  (the frozen strictness-registry S3 operating point) else `none`. No LLM, no new
  labels — this is the same deterministic operationalization the confirmatory
  strictness sweep froze.
- **Target grammar:** the **none-excluded within-reasoning storyline** —
  consecutive non-`none` reasoning moves within a conversation (K=11 reasoning
  moves). This is the "reasoning-register structure" whose detectability the
  question asks about.
- **Subsampling:** nested random draws **by conversation** at 2/5/10/20/35/50/75/100%,
  **10 draws per size**, seed **20260719** — the same seed and schedule as the
  workflow curve.
- **Battery per draw:** P(next|current) over consecutive reasoning moves; χ²;
  **per-draw** label-shuffle permutation null → z; Cramér's V = √(χ²/(N·(K−1)));
  off-diagonal χ². Detection threshold z>5. GO = empirical p<0.01 AND off-diagonal
  χ² > dof.

## Files

- `run_reasoning_cold_start.py` — the analysis (subsampling + battery + crossings).
  Reads the private pool from `_pool/dev2_labels.jsonl` (gitignored).
- `reasoning_cold_start_curve.csv` — per-size curve table, both registers
  (conversations, transitions, z mean/sd/min, V mean/sd, GO rate).
- `reasoning_cold_start_results.json` — full machine-readable results incl. both
  registers' full-corpus battery, crossing points, and the published benchmarks.
- `reasoning_cold_start_curves.png` — the two-panel deliverable figure.

## Honest caveats (co-equal with the numbers)

1. **Label reliability bounds this, as it bounds every reasoning-register result
   here.** The S3 reasoning labels are embedding-threshold labels; the taxonomy-v2
   human spot-check agreed 58%, and the two-facet reasoning classifier agreed with
   LLM gold anchors at ~31% top-1. The *cold-start crossing points are robust in
   the labels* (they describe how fast the labeled structure accumulates); the
   underlying-move signal they track is bounded by that reliability. This is a
   data-efficiency curve on the S3 labeling, not a validation of the taxonomy.
2. **Crossing points are interpolated** between the 8 sampled sizes and depend
   mildly on the permutation count (per-draw nulls, 200 permutations, as in the
   workflow curve). The full-corpus anchors use 1,000 permutations.
3. **dev2 ≠ workflow_ts.** The published 34/119/383 come from a different, larger
   pool; the fair within-pool comparison is the dev2 workflow curve. Both are
   reported so neither reading is hidden.

*Exploratory. No production path touched, no hold-out opened (sealed sets seed
20260705 / hold2 untouched), no new labels created. Generated with Claude Science.*
