# clara/moves — epistemic-move taxonomy, labels, and sequence go/no-go

An epistemic-move labeling pass over the real Ur-Codex corpus
(`data/corpus/packets/`), and the decisive test of whether move **sequences**
carry predictable signal — the go/no-go for any future move-prediction model.

## Verdict: **GO**

Move sequences are **strongly, robustly non-random**. Move-prediction is viable.

- **Chi-square (next-move independent of current-move):** chi2 = 360, dof = 144, **p ~ 2e-20** — reject independence overwhelmingly.
- **Permutation test** (shuffle labels, keep marginals + packet lengths, 2000 draws): observed chi2 = 360 vs null mean 145 +/- 17, **empirical p = 0.0005** (z = 12.9). Not an artifact of sparse cells.
- **Not just self-repetition:** self-transitions are 24% of all transitions, but with the diagonal removed the off-diagonal-only chi2 = 203 still far exceeds dof = 144. Genuine directional structure *between different moves*.
- **Effect size:** Cramer's V = 0.24 (moderate).

Measured over **521 transitions across 154 multi-message conversation packets**.

![transition heatmap](results/transition_heatmap.png)

### Top-10 transitions by P(next | current)

| current move | next move | n | P | lift |
|---|---|--:|--:|--:|
| verifying own reasoning | verifying own reasoning | 12 | 0.46 | 8.3× |
| directive task command | directive task command | 17 | 0.32 | 3.2× |
| grounding in current events | grounding in current events | 25 | 0.31 | 2.5× |
| presenting creative work for feedback | presenting creative work for feedback | 9 | 0.28 | 4.4× |
| quick factual lookup | quick factual lookup | 12 | 0.26 | 3.1× |
| autobiographical disclosure | autobiographical disclosure | 8 | 0.23 | 3.2× |
| probing ai capability limits | probing ai capability limits | 7 | 0.23 | 3.2× |
| correcting the assistant | directive task command | 4 | 0.22 | 2.3× |
| presenting creative work for feedback | directive task command | 7 | 0.22 | 2.2× |
| probing ai capability limits | scope reassessment | 6 | 0.19 | 2.0× |

Reads as expected for a working corpus: strong mode-persistence (`verifying_own_reasoning`
persists at 8.3x lift, `presenting_creative_work_for_feedback` at 4.4x) plus interpretable
cross-move structure — `correcting_the_assistant` -> `directive_task_command`,
creative-feedback -> directive, `probing_ai_capability_limits` -> `scope_reassessment`.

## What's here

- **`taxonomy_v0.md`** — the 13-move taxonomy, grounded (>=3 verbatim examples each)
  with inclusion/exclusion criteria. Induced by open coding over a 150-message
  stratified sample; discovered from the data, not imposed.
- **`taxonomy_v0.json`** — machine-readable taxonomy.
- **`classify_moves.py`** — deterministic labeler: embeds each move prototype and
  each message with the repo's all-MiniLM-L6-v2 ONNX model, assigns by nearest
  cosine, confidence from the top-vs-2nd margin. No LLM, no per-run variance.
- **`move_labels.jsonl`** — 686 labeled exchange-level units from the
  **label set** (165 packets): one JSON object per line with keys
  `packet_id, exchange_index, move, confidence, text_span`.
- **`build_transition_analysis.py`** — rebuilds the matrix, chi-square, permutation
  test, top-10, and heatmap from `move_labels.jsonl`.
- **`results/transition_stats.json`** — full go/no-go statistics.
- **`results/transition_heatmap.png`** — P(next|current) heatmap.
- **`results/transition_counts.npy`** — raw K x K count matrix.
- **`results/heldout_labels.jsonl`** — held-out 20% labeled for convenience, kept
  **separate** from the training labels.

## Corpus scope & honest caveats

- Of 295 packets, **206 are conversation exports** (853 user messages);
  **89 are documents/reports** with no dialogue and are excluded from labeling.
- "Representative Messages" are a **capped sample** (median 5) of each
  conversation's user turns, so within-packet ordering approximates rather than
  guarantees strictly-consecutive dialogue. This **under**-states sequence signal
  if anything — the GO verdict is conservative.
- **Hold-out:** 20% of conversation packets (41 packets, 167
  messages) split off **by packet** (seed 20260703), untouched for future eval.
  The transition matrix and all statistics are computed on the **label set only**.
- The labeler is embedding-based, not human-validated; confidences are relative,
  not calibrated probabilities. A human-agreement check is the natural v1 follow-up.

_Generated with Claude Science. No production path touched._
