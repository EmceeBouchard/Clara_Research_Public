# Taxonomy-v2 brass ring — Tasks 2–4 (STOP at human gate)

Executed under the FROZEN `registry_v2.md` (commit a1d10a46b5bb). The registry was not edited.
Task 1 (registry freeze + sealed 75/25 split + quarantine manifest) was complete from the prior
session. This run picks up at Task 2 and stops at the Task-4 human gate before the single
confirmatory hold2 shot (Task 5).

## Reproducibility spine
- Classifier: `chromadb` ONNXMiniLM_L6_V2 (same embedder as PR#50/strictness sweep). Verified it
  reproduces the recorded balanced-anchor `amax` values to 0.0 abs diff. Env `clara-backend`.
- Reasoning is assigned iff max reasoning-prototype cosine (`amax`) ≥ τ; deterministic at label
  time (no LLM). LLM is used ONLY to gold-label anchors (Task 3).
- dev2 = 9,071 post-quarantine turns (9,086 pre-quarantine; 15 of 18 quarantine entries fall in
  dev2) — matches the registry exactly. hold2 = 2,006 turns, SEALED (never read in this run).

## Task 2 — v2 anchors (seed 20260709)
- Eligible pool = dev2 turns, post-quarantine, disjoint from all 169 prior anchor ids (PR#50's 60
  + strictness sweep's 109 = 169 unique), non-empty text → 8,952 turns.
- Draw rule: stratified equal-N (16) across 5 amax-quintiles × 2 sources = **160 anchors**.
- **Disjointness verified: 0 overlap with the 169 prior anchor ids.** IDs in `anchors_v2_ids.json`.

## Task 3 — LLM gold labeling under frozen v2 criteria
- Prompt embeds the v2 criteria VERBATIM: S3 base + specificity razor + question-list boost +
  exclusions (with the mid-stream-shift exception). Reasoning model, structured JSON output.
- Result: **48 reasoning / 112 none (30% reasoning rate)** — higher than the two-facet pilot's
  6.3%, consistent with the razor/boost admitting more turns. `anchor_gold_v2.json`.

### τ by balanced-F1 (`tau_selection_v2.json`)
- Class-balanced set (48 reasoning + 48 none subsampled, seed 20260709), grid [0.10,0.55] step
  0.005, ties → smaller τ then higher balanced accuracy.
- **τ\* = 0.10 (grid FLOOR)**, F1=0.656, balanced accuracy 0.542. Stable: τ\*=0.10 in 100% of 200
  none-subsamples.
- **Reliability headline:** the frozen embedder barely separates v2-reasoning from none —
  anchor ROC-AUC = 0.597 (Mann-Whitney p=0.027), ceiling balanced accuracy ~0.63. The v2 additions
  key on question-specificity/stacking features orthogonal to sentence-embedding cosine, so
  balanced-F1 collapses to the loosest threshold. This caveat is co-equal with every statistic.

## Task 4 — dev2 labeling + battery (`dev2_battery_results.json`, `dev2_labels.jsonl`)
- At τ\*=0.10 the classifier labels **81.7% of dev2 turns "reasoning"** (vs 30% anchor gold): the
  none gate has largely collapsed. Every effect below is a LOWER bound on intrinsic structure and
  an UPPER bound on the reasoning rate.

### Within-reasoning (the emphasis) — none-excluded, 11×11, RNG=42/1000×
- **Significant but small: χ²=1371.6, perm_z=88.9, p<1e-200, Cramér's V=0.153, n=5,891 pairs.**
- Off-diagonal survival: V=0.137, p≈1e-113 → genuine move-sequencing beyond self-repetition.
- Self-transition rate 0.255.

### The pilot V=0.45 is a τ-artifact (headline for finding b)
- The number under test was the two-facet pilot's within-reasoning **V=0.454, n=137** at τ=0.335.
- τ-sensitivity: within-rz V is a smooth monotone function of τ tracking the reasoning rate —
  V=0.153@τ0.10 → 0.24@0.20 → 0.40@0.30 → **0.47@0.335 (n=110, reproduces the pilot)** → 0.91@0.40.
- **Conclusion: V=0.45 is not a stable property; it is set by how strict the reasoning gate is.**
  Under honest v2 balanced-F1 calibration (τ\*=0.10) the pilot magnitude is NOT reproduced.
  Significance holds at every τ (perm_z ≫ 3); the confirmatory "V within a credible band of 0.45"
  resolves NO at the calibrated τ.
- Figure: `dev2_within_reasoning_figure.png` (dose-response + τ\* heatmap).

### Cross-facet battery (reported, not the emphasis)
- H_a wf(t)→rz(t+1): none-as-state V=0.114 (z=64); none-excluded V=0.110 (z=47), n=6,833.
- H_b rz(t)→wf(t+1): none-as-state V=0.111 (z=61); none-excluded V=0.113 (z=50), n=6,802.
- MI (none-as-state, bits): within_wf 0.188 > within_rz 0.132 > cross_wf→rz 0.097 > cross_rz→wf
  0.091. Registers remain more self-predictive than cross-predictive, as in the pilot.

## Task 4 deliverable — `spotcheck_v2.jsonl` (40 turns, HUMAN GATE)
- 20 classifier-reasoning + 20 classifier-none, stratified across `rz_amax` and both sources,
  anchors excluded (fresh turns). Blank `human_reasoning` / `human_move` / `human_note` fields.
- **This gates finding (a): v2-vs-user agreement ≥ 75%.** Given the classifier calls 82% of turns
  "reasoning" vs the anchor gold's 30%, the honest expectation is that hand-verification will show
  substantial classifier over-calling of reasoning at τ\*=0.10 — the spot-check is where the user
  adjudicates that boundary.

## STOP
Per the registry, execution halts here at the human gate. Task 5 (the single confirmatory shot on
the SEALED hold2) runs only on explicit user authorization AFTER the spot-check verdict. hold2 was
never read in this run.
