# real_run — context probes against CLARA's live RAG path

This is the first run of the context-dependent probe harness against the
**real** CLARA retrieval code, not the mock arms. It establishes the baseline
curve a future NextLat arm has to beat.

## What was run

- **Adapter:** `../../adapters/clara_rag_adapter.py` — a JSON-over-stdio adapter
  (per `../../adapters/clara_adapter_contract.md`) that drives CLARA's actual
  retrieval path verbatim:
  `backend/sophimatics/ur_codex.py::UrCodexManager.query()` (ChromaDB cosine
  over the default all-MiniLM-L6-v2 embedding) →
  `backend/sophimatics/temporal_weighting.py::TemporalWeightingEngine.rerank_for_query()`
  (Sophimatics three-axis reranking). It reports, per turn, the **post-weighting**
  `doc_id` ranking as `surfaced_context` — the set generation would actually see.
  Neither retrieval module was modified.
- **Harness:** `../../harness/run_context_probes.py`, extended additively with an
  `--external NAME=CMD` path that speaks the stdio contract (one request/response
  line per turn). The in-process mock-arm path is unchanged.
- **Corpus:** the synthetic `../../probes/corpus_facts.json` (60 fact docs). The
  real Ur-Codex `corpus_facts.json` is a Claude Science deliverable and drops in
  with no adapter change — the adapter keys the Chroma collection on whatever
  `doc_id`s the corpus file provides.
- **Sessions:** all 240 in `../../probes/probe_sessions.json`
  (60 facts × drift distances {0, 1, 3, 6}).

Reproduce:

```bash
cd clara/context_probes/harness
ROOT=$(git rev-parse --show-toplevel); PY=$ROOT/backend/venv/bin/python
CORPUS=$ROOT/clara/context_probes/probes/corpus_facts.json
# faithful production baseline
python run_context_probes.py --sessions ../probes/probe_sessions.json \
  --external "rag_live=$PY $ROOT/clara/context_probes/adapters/clara_rag_adapter.py --corpus $CORPUS --query-mode last" \
  --out /tmp/rag_live.json
# conversation-aware variant
python run_context_probes.py --sessions ../probes/probe_sessions.json \
  --external "rag_session=$PY $ROOT/clara/context_probes/adapters/clara_rag_adapter.py --corpus $CORPUS --query-mode session" \
  --out /tmp/rag_session.json
# merge, then score with ../score/context_probe_scorer.py
```

## Two arms, and why

Both arms are the *same* retrieval code; they differ only in how the retrieval
query is built from the session — the one honest degree of freedom, made
explicit as `--query-mode` rather than hidden.

| Arm | Query at each turn | What it represents |
|---|---|---|
| `rag_live` | **this turn's text only** | Faithful to production `query_rag(user_query)` in `backend/main.py` — the live path re-retrieves on the latest message every turn and does not carry earlier retrievals forward. |
| `rag_session` | all user turns so far, concatenated | Conversation-aware retrieval — the real-embedding analogue of the mock `rag_query_grounded` reference arm. **Not** production behavior; included so there is a non-degenerate baseline curve for NextLat to target. |

## Results (from `context_probe_results.json`)

Metrics per drift distance (`n=60` each):

**`rag_live` — faithful production**

| drift | grounding | attended | grounded-not-attended | naive_acc |
|---|---|---|---|---|
| 0 | 0.233 | 0.000 | 0.233 | 0.000 |
| 1 | 0.133 | 0.000 | 0.133 | 0.000 |
| 3 | 0.183 | 0.050 | 0.133 | 0.050 |
| 6 | 0.167 | 0.000 | 0.167 | 0.000 |

**`rag_session` — conversation-aware**

| drift | grounding | attended | grounded-not-attended | naive_acc |
|---|---|---|---|---|
| 0 | 1.000 | 1.000 | 0.000 | 1.000 |
| 1 | 1.000 | 0.917 | 0.083 | 0.917 |
| 3 | 1.000 | 0.933 | 0.067 | 0.933 |
| 6 | 1.000 | 0.917 | 0.083 | 0.917 |

## Reading it

1. **Production RAG grounds at chance and attends ~never.** `rag_live` sits at
   the top-10-of-60 chance line (~0.167) at every drift distance, including
   distance 0. This is not an adapter bug — it is a real property of the live
   path: retrieval keys on the latest message, and the probe turn
   ("what number did we land on?") carries no topic signal, so the target doc
   is essentially never the one surfaced. It shows up *grounded but not
   attended* a little at low drift (the entity noun occasionally leaks a weak
   signal) but the value is basically never recovered. **This is the finding
   the probe set exists to expose** (README finding #3): a naive accuracy check
   would just report "0% correct" and tell you nothing about *why*.

2. **Conversation-aware retrieval nearly ceilings and holds through drift.**
   `rag_session` grounds 100% at every distance and attends ~92-100%. The
   target's unique entity name from turn 0 survives concatenation, so — like
   the mock `rag_query_grounded` arm — it "never forgets turn 0." The small
   `grounded_but_not_attended` band (0.07-0.08) at distance ≥1 is exactly the
   distinct failure mode the README flagged: the right doc is in the top-k but
   a drift doc occasionally out-ranks it.

3. **The gap between the two arms is the target NextLat inherits.** The point of
   a learned latent transition (Teoh et al., the real thing — not the EMA toy)
   is to reach `rag_session`-level grounding *without* re-embedding the entire
   session every turn: hold a compact state that keeps turn 0's fact retrievable
   after drift. Beating `rag_live` is table stakes; the real bar is matching
   `rag_session`'s curve at a fraction of the query cost, and ideally closing
   its residual `grounded_but_not_attended` band.

## Caveats (so nobody over-reads this)

- **Synthetic corpus.** 60 fact docs with deliberately unguessable values, not
  the real 73,967-file Ur-Codex. Absolute rates will move on the real corpus;
  the *shape* (production floors at chance, conversation-aware ceilings) is the
  transferable result. Real corpus is Science's next deliverable.
- **Scripted drift.** Sessions are scripted topic swaps, not organic
  conversation. Real drift wanders and circles back; expect softer curves.
- **Synthesis is deterministic, not generated.** There is no live LLM in this
  container (no Ollama/gemma), so the adapter's answer is a deterministic read
  of the *top-surfaced* doc's value. `synthesis_accuracy_given_grounded` here
  therefore measures *attention* (did the target win the ranking), not
  generation quality. When run on the Mini with the real model in the loop,
  that column starts measuring generation too.

## Files

```
run_logs.json                 raw per-session probe responses, both arms
context_probe_results.json    scored, by arm × drift distance
context_probe_curves.svg      dependency-free render (viewable now)
make_chart.py                 matplotlib renderer (PNG, matches the mock run)
make_chart_svg.py             stdlib SVG renderer (no dependency)
sample_records.json           a few raw (session -> response) records for spot-checking
```
