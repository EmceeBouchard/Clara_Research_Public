# NextLat v1 — fixed-size recurrent state predictor for retrieval

A drop-in alternative to conversation-aware RAG that keeps a single fixed-width
state vector instead of re-embedding the whole growing session every turn.

## The idea

`rag_session` retrieves well under topic drift, but it pays for it: at every
turn it concatenates all user turns so far and re-embeds that growing string
(O(n) tokens/turn → O(n²) over a session, and it silently drops early turns once
the embedder's 256-token window fills). NextLat v1 replaces that with a learned
recurrent update:

```
s_t = f(s_{t-1}, embed(turn_t))          # state ∈ R^384, matches all-MiniLM
```

`f` is a small GRU-style gated transition net (`model.py`). Retrieval at each
turn queries the corpus by the **predicted state vector `s_t`** rather than a
text query. Per-turn cost is O(1) in session length: one turn embedding + one
transition step.

## Training — distillation onto the rag_session teacher

The transition net is trained so `s_t ≈ embed(accumulated session text through t)`
— i.e. the state approximates what `rag_session` would embed, without the
re-embedding. Loss = `(1 − cos(s_t, teacher_t)) + 0.1·MSE`.

Training data: **4,941 drift-style sessions** generated with the repo's own
`generate_probe_scripts.py` over the real Ur-Codex corpus topics, seeds 100–107,
drift distances 0–8. These are **held out from the 288 eval probe sessions** —
disjoint by content signature (target doc + ordered turn texts) and by id, both
asserted at generation time. The trainer never sees the eval set.

Val loss converged 0.245 → 0.019 over 8 epochs (~140 s CPU), i.e. cosine ~0.98
to the teacher embedding.

## Result — real Ur-Codex corpus, 288 held-out probes

Retrieval quality by drift distance (grounding = target doc in top-k; attended =
target doc is the top-ranked doc actually used):

| drift | rag_live G / A | rag_session G / A | **nextlat_v1 G / A** |
|------:|:--------------:|:-----------------:|:--------------------:|
|   0   |  0.11 / 0.00   |    1.00 / 1.00    |   **1.00 / 1.00**    |
|   1   |  0.13 / 0.03   |    1.00 / 1.00    |   **1.00 / 1.00**    |
|   3   |  0.17 / 0.01   |    1.00 / 0.96    |   **1.00 / 0.99**    |
|   6   |  0.10 / 0.00   |    1.00 / 0.92    |   **1.00 / 0.89**    |

**Success bar (grounding ≥ 0.95 AND attended ≥ 0.85 at drift 6): PASS.**
NextLat v1 grounds at 1.00 and attends at 0.89 at drift 6 — reproducing the
rag_session teacher's grounding exactly and matching its attended rate within a
point or two (higher at drift 3), while `rag_live` (production, query = last
message) floors at chance because the topic-free probe turn carries no query
signal.

![curves](results/nextlat_v1_curves.png)

## Per-turn compute cost

Measured with the same ONNX all-MiniLM model both arms use (`results/measure_cost.py`):

- **Transition step: 0.04 ms** — ~0.1% of one 36 ms embedding. The recurrent
  update is nearly free.
- **NextLat per-turn cost is flat** in session length (embed one ~40-word turn +
  one transition step), by construction.
- **Honest caveat on wall-clock:** MiniLM truncates at 256 tokens (~200 words),
  so at short probe-session lengths `rag_session`'s re-embed cost is capped and
  both arms are embedding-bound at ~36–40 ms/turn — the wall-clock gap is small
  *here*. The NextLat win is architectural, and it bites in two places the
  microbenchmark makes explicit: (1) cost stays O(1) as sessions grow past the
  short probe lengths, and (2) the fixed state has **no context horizon** —
  `rag_session` drops early turns once the 256-token window fills, NextLat does
  not.

See `results/cost_curve.json` for the full sweep.

## Files

- `model.py` — `NextLatTransition` (GRU-style gated cell, L2-normed state) + `roll_session`
- `adapters/nextlat_adapter.py` — the `--external` harness arm; embeds turn →
  transition step → retrieve by state vector against the same Chroma collection
  + Sophimatics rerank the RAG adapter uses (backend modules unmodified)
- `train/generate` → `train/train_sessions.json` (4,941 held-out sessions)
- `train/prep_teacher.py` → `train/teacher_cache.npz` (student inputs + teacher targets)
- `train/train_nextlat.py` → `train/nextlat_v1.pt` (trained transition net)
- `results/measure_cost.py` → `results/cost_curve.json`
- `results/run_logs_v1.json`, `results/context_probe_results_v1.json`, `results/nextlat_v1_curves.png`

## Reproduce

```bash
# env: numpy<2, chromadb==0.4.22, torch  (see context_probes/results/real_run/README_urcodex.md)
ROOT=$(git rev-parse --show-toplevel); PY=<the numpy<2 venv python>
export PYTHONPATH=$ROOT/backend
CORPUS=$ROOT/clara/context_probes/probes/corpus_facts.json

# 1. training data (held out from eval) + teacher targets + train
python $ROOT/clara/nextlat/train/prep_teacher.py
python $ROOT/clara/nextlat/train/train_nextlat.py --epochs 8

# 2. run all three arms over the 288 held-out eval probes
cd $ROOT/clara/context_probes/harness
python run_context_probes.py --sessions ../probes/probe_sessions.json \
  --external "rag_live=$PY $ROOT/clara/context_probes/adapters/clara_rag_adapter.py --corpus $CORPUS --query-mode last" \
  --external "rag_session=$PY $ROOT/clara/context_probes/adapters/clara_rag_adapter.py --corpus $CORPUS --query-mode session" \
  --external "nextlat_v1=$PY $ROOT/clara/nextlat/adapters/nextlat_adapter.py --corpus $CORPUS --model $ROOT/clara/nextlat/train/nextlat_v1.pt" \
  --out $ROOT/clara/nextlat/results/run_logs_v1.json

# 3. score + chart + cost
python $ROOT/clara/context_probes/score/context_probe_scorer.py \
  --sessions ../probes/probe_sessions.json \
  --run-logs $ROOT/clara/nextlat/results/run_logs_v1.json \
  --out $ROOT/clara/nextlat/results/context_probe_results_v1.json
python $ROOT/clara/nextlat/results/measure_cost.py
```

## Production safety

Nothing under `backend/` is imported for the state update, and the retrieval
collection + Sophimatics rerank are the same real modules the RAG adapter uses,
called verbatim. No production path is touched.
