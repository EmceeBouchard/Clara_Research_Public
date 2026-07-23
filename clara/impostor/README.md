# clara/impostor — grammar-level impostor-detection feasibility (v0, EXPLORATORY)

**One-line claim:** at the level of *workflow-move grammar* — not text — the
subject's turn-streams are cleanly separable from synthetic not-the-subject
streams once the window is ~10+ turns, but the grammar signal alone barely
distinguishes real role-leak contamination, and destroying move-order is
invisible to a cross-population reference. This is a **feasibility probe**, not a
security product.

> ### Read this before reading the numbers
> - **Exploratory.** Dev-pool labels only. **No sealed / hold-out data was
>   touched.** Nothing here is a confirmatory result or a claim about deployment.
> - **Grammar-vs-grammar, not text-vs-text.** Every stream — subject, synthetic,
>   leaked — is reduced to a sequence of 13 workflow moves by the *same* labeler
>   and the detector sees only move-transition statistics. It never sees words.
> - **Synthetic negatives are a stand-in.** The 40 "other user" conversations are
>   LLM-generated personas. They are a *placeholder* for a real population of
>   other users, which does not exist in this corpus. Treat the synthetic AUC as
>   an **upper bound under an idealized, deliberately-different negative**, not as
>   an operational detection rate.
> - **The labeler is reconstructed, not the original.** The production prototype
>   bundle is sealed with the corpus. This labeler is rebuilt from the public
>   `taxonomy_v0` (gloss + inclusion + exclusion) plus the 686 published
>   `(text, move)` pairs, and validated before use (below). It is faithful, not
>   identical.

## Design

| Element | Choice |
|---|---|
| **Subject baseline** | The subject's 13×13 first-order move-transition matrix from dev conversations (add-0.5 smoothed). **Leave-one-conversation-out** when scoring subject positives, so no window is scored under a matrix it helped build. |
| **Detector statistic** | Sliding-window **mean log-likelihood ratio** per transition: `s = mean_t [ log P_subj(m_t \| m_{t−1}) − log P_ref(m_t \| m_{t−1}) ]`. Windows are within-conversation, step 1; a W-turn window has W−1 transitions. |
| **Primary reference** `P_ref` | The **pooled reference matrix** = the synthetic background streams' first-order transition matrix (fixed). This makes the primary comparison subject-grammar vs background-grammar. |
| **Windows** | 5, 10, 20, 40 turns. |
| **Metric** | ROC-AUC (subject positive vs each negative source) with 2 000-sample bootstrap 95% CIs. |
| **Seed** | 20260723. |

### Negative class — three sources

- **(a) Real role-leak contamination.** The role-leak quarantine manifest holds
  **18** assistant-authored turns mislabeled as user turns (0.13% of 13 682
  turns). **14** of them fall in **6** conversations that are present in the dev
  pool; the other 4 live in conversations that are hold-out or were filtered out
  of the dev pool, so they are **excluded** (no sealed data). Each leaked turn is
  labeled through the same labeler and re-inserted at its position; we score only
  windows that actually contain a leaked turn (n ≤ 145). Genuine, but tiny.
- **(b) Synthetic user streams.** 40 LLM-persona conversations across three
  deliberately-different styles — **terse operator** (13), **verbose academic**
  (13), **casual chatter** (14) — each ≥ 41 turns. Generated as *user-side text*,
  then run through the **same** workflow labeler, so the comparison is grammar
  against grammar rather than text against text.
- **(c) Sequence-shuffled subject.** The subject's own moves with order destroyed
  within each conversation. The degenerate order-only control: it preserves the
  subject's move *marginal* and changes only sequence.

## Results

**Primary detector — subject grammar vs pooled (synthetic) reference grammar. ROC-AUC [95% CI].**

| window | (a) role-leak | (b) synthetic | (c) shuffled control |
|---:|:---:|:---:|:---:|
| 5  | 0.56 [0.49–0.63] | 0.87 [0.86–0.88] | 0.50 [0.49–0.51] |
| 10 | 0.61 [0.55–0.67] | 0.94 [0.94–0.95] | 0.53 [0.52–0.54] |
| 20 | 0.63 [0.58–0.68] | 0.98 [0.98–0.98] | 0.53 [0.52–0.55] |
| 40 | 0.59 [0.55–0.63] | **1.00** [1.00–1.00] | 0.52 [0.51–0.54] |

**Minimum window to reach AUC threshold, per negative source (primary detector):**

| source | AUC ≥ 0.90 | AUC ≥ 0.95 |
|---|:---:|:---:|
| (b) synthetic users | **W = 10** | **W = 20** |
| (a) role-leak | never (max ≈ 0.63) | never |
| (c) shuffled control | never (≈ 0.50) | never |

![AUC by window](results/auc_by_window.png)

![Score distributions and subject transition matrix](results/score_distributions.png)

## How to read this — the two things that surprise

1. **The shuffle control sits at chance under the primary reference, and that is
   correct, not a bug.** A cross-population first-order reference discriminates
   largely on *which moves* appear (the marginal). Shuffling preserves the
   subject's marginal and changes only order, so the population reference is
   nearly blind to it. To *see* order you must hold the marginal fixed — which is
   exactly the **order-isolation diagnostic** (panel b of the AUC figure): using
   the subject's own order-0 marginal as the reference, the shuffled control rises
   to **AUC 0.88 at W=40**. So the subject's genuine *sequential* grammar is real
   but weak, and only emerges over long windows. The synthetic AUC *inverts*
   (< 0.5) under that same diagnostic because the personas over-persist on moves
   the subject uses rarely — informative, and the reason the primary detector uses
   the population matrix, not the marginal.

2. **Real contamination is much harder to catch than the synthetic stand-in.**
   Leaked assistant turns are individually plausible user moves; a handful of them
   inside a long genuine-subject window barely moves the window statistic
   (AUC ≈ 0.6). The synthetic streams separate cleanly because their *whole*
   grammar differs. This is the honest gap between "distinguish a different
   population" (feasible) and "flag a few contaminated turns" (not, at this
   resolution).

## Labeler reconstruction & validation

The production labeler embeds move *prototypes* (gloss + inclusion + sealed
discovery examples) and assigns each turn to the nearest prototype by cosine over
the repo's `all-MiniLM-L6-v2` ONNX model. The discovery examples are sealed with
the corpus, so this study rebuilds the prototype as
`0.2 · embed(gloss+inclusion+exclusion) + 0.8 · centroid(published example
embeddings)`, using the 686 published `(text, move)` pairs as the example basis.

Validated against those 686 published labels **before** any use:

- **Leave-one-out per-turn agreement: 0.598** (α_text = 0.2 selected by LOO sweep).
- **Marginal total-variation distance vs published labels: 0.106** — the
  reconstruction does not systematically over- or under-produce any move.

60% per-turn agreement means the labeler is a faithful-but-noisy stand-in; the
residual disagreement is diffuse rather than a marginal bias, which bounds how
much label noise can drive the grammar comparison. A labeler that exactly matched
production would only *sharpen* the separations reported here.

## Files

```
run_impostor_v0.py                       reproducible detector (writes results JSON; prints AUC table)
data/synthetic_streams.json              40 generated persona conversations (raw user text)
data/synthetic_move_sequences.json       those streams reduced to 13-move sequences (labeler output)
data/role_leak_move_labels.json          the 18 quarantined turns, labeled (move + confidence; no subject text)
data/reconstructed_prototypes.npy        validated 13×384 prototype embeddings (the labeler)
data/moves.json                          the 13-move vocabulary (order = matrix index)
results/impostor_results.json            full AUC-by-window results, CIs, min-window table, provenance
results/auc_by_window.png                Fig 1 — AUC vs window (primary + order-isolation diagnostic)
results/score_distributions.png          Fig 2 — W=20 score distributions + subject transition matrix
```

**Reproduce:** `DEV2_LABELS=/path/to/dev2_labels.jsonl python run_impostor_v0.py`
(the subject dev labels live in the sealed research bundle, not in this public
repo; the synthetic and role-leak inputs needed for the negative classes are
committed here).

## What this does and does not license

- **Does** support: workflow-move grammar carries enough population-level signal
  that a longer-horizon move-prediction model is worth building, and that
  grammar-level continuity is measurable — consistent with the repo's existing
  GO verdict on move sequences.
- **Does not** support: any claim that this detects impostors, protects the
  system, or catches contamination in practice. The strong number (synthetic) is
  against a synthetic negative; the realistic number (role-leak) is weak; and the
  order signal is subtle and long-horizon. A real evaluation needs an actual
  population of other users and the production labeler on sealed data — neither of
  which this exploratory pass used.

_Generated with Claude Science. Exploratory; dev-pool only; no sealed data touched._
