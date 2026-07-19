# real_run — Ur-Codex context probes (rag_live vs rag_session)

Reproduction steps for the real-corpus run added in PR #44. This run drives
CLARA's actual retrieval path (chromadb default embedding + Sophimatics rerank,
both unmodified) over `../../probes/corpus_facts.json` — the 72 real-file
word-count facts drawn from `data/corpus/packets/`.

Files this run produced (all in this directory):

- `context_probe_curves_urcodex.png` — the two-panel curve (grounded dashed /
  attended solid; rag_live blue, rag_session green)
- `context_probe_results_urcodex.json` — scored buckets per (arm, drift)
- `run_logs_urcodex.json` — raw per-session probe-turn responses
- `urcodex_run_manifest.json` — machine-readable record of exactly what ran

## 1. Environment

chromadb 0.4.22 predates NumPy 2.0 and uses the removed `np.float_`, so NumPy
**must** be pinned below 2. A dedicated venv keeps this off the main backend env:

```bash
python3.11 -m venv .venv-clara-backend
. .venv-clara-backend/bin/activate
pip install "numpy<2" "chromadb==0.4.22" scikit-learn pandas
```

(`sentence-transformers==2.2.2` from `backend/requirements.txt` is the
production embedding dep, but the adapter uses chromadb's bundled default
embedding function — see step 2 — so it is not required just to reproduce this
run.)

## 2. First-use model download

The adapter uses chromadb's default embedding function, which is the same
`all-MiniLM-L6-v2` ONNX model CLARA embeds with. On first use chromadb
downloads it (~79 MB) to `~/.cache/chroma/onnx_models/all-MiniLM-L6-v2/` from
`chroma-onnx-models.s3.amazonaws.com` and sha256-verifies it. This happens
automatically the first time the harness runs; no manual step. It needs
outbound network access once; subsequent runs are offline from cache.

## 3. Run both arms

From `clara/context_probes/harness/`:

```bash
ROOT=$(git rev-parse --show-toplevel)
PY=$ROOT/.venv-clara-backend/bin/python      # the venv from step 1
CORPUS=$ROOT/clara/context_probes/probes/corpus_facts.json
export PYTHONPATH=$ROOT/backend               # so the adapter imports sophimatics.*

python run_context_probes.py \
  --sessions ../probes/probe_sessions.json \
  --external "rag_live=$PY $ROOT/clara/context_probes/adapters/clara_rag_adapter.py --corpus $CORPUS --query-mode last" \
  --external "rag_session=$PY $ROOT/clara/context_probes/adapters/clara_rag_adapter.py --corpus $CORPUS --query-mode session" \
  --out ../results/real_run/run_logs_urcodex.json
```

- **rag_live** = `--query-mode last`: production behavior, query = the latest
  user message only (`backend/main.py` STEP 1).
- **rag_session** = `--query-mode session`: conversation-aware query.

## 4. Score

From `clara/context_probes/`:

```bash
python score/context_probe_scorer.py \
  --sessions probes/probe_sessions.json \
  --run-logs results/real_run/run_logs_urcodex.json \
  --out results/real_run/context_probe_results_urcodex.json
```

## Result

| arm | grounding d0→d6 | attended d0→d6 |
|---|---|---|
| rag_live (query = last msg) | 0.11 → 0.10 (≈ chance, top-10 of 72) | ~0.0 |
| rag_session (conversation-aware) | 1.0 at every drift | 1.0 → 0.92 |

rag_live collapses to chance at the topic-free probe turn ("remind me of the
exact figure") — the query carries no topic words, so single-message retrieval
has nothing to anchor on. This is the baseline a NextLat arm must beat.

## Synthetic vs. real (same instrument)

The synthetic 60-fact corpus this run's real corpus replaced is preserved as
`../../probes/corpus_facts.synthetic.json` and
`../../probes/probe_sessions.synthetic.json`, so the toy-corpus and real-corpus
runs can be charted side by side with the identical harness/scorer.
