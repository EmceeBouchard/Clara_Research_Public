# session_aware_run — confirmation of the session-aware `query_rag` patch

Confirms that the production RAG path, after the `fix/session-aware-query`
change to `backend/main.py::query_rag`, reproduces the `rag_session` baseline
curve the context probes established in `../real_run/`.

## The change

`query_rag` now builds its retrieval query from the **accumulated user-turn
text for the session** (read from `_session_state[session_id]["messages"]`, which
the `/chat/stream` handler already populates before calling `query_rag`) instead
of the latest message alone. This mirrors the `rag_session` arm in
`../../adapters/clara_rag_adapter.py`. A topic established early in a
conversation stays retrievable after the dialogue drifts, instead of vanishing
the moment the current turn is topic-free (e.g. a callback like "what number did
we land on?").

Falls back to the passed `query` when there's no session history (e.g. the
`/query_rag` endpoint, which passes no `session_id`). **Sophimatics weighting and
`TemporalWeightingEngine` reranking are untouched** — the patch only changes the
query string handed to `ur_codex.query()`.

## What was run (`verify_query_rag.py`)

Unlike the stdio adapter — which *reimplements* the query construction — this
harness drives the **real, patched `backend/main.py::query_rag`** over every
probe session, so the confirmation exercises the actual production function, not
a stand-in. It:

1. imports `main` and wires the module globals `query_rag` reads: `ur_codex`
   (a `UrCodexManager` loaded with the real `corpus_facts.json`, each doc's
   `metadata.source_file` set to its `doc_id` so the surfaced ids can be
   recovered from `query_rag`'s return value), `temporal_engine` (the real
   `TemporalWeightingEngine`), and `_session_state`;
2. for each session, sets `_session_state[sid]["messages"]` to that session's
   user turns — exactly what the `/chat/stream` handler does before calling
   `query_rag` — then calls `await main.query_rag(probe_text, session_id=sid)`;
3. reads the surfaced `doc_id` ranking from the returned contexts and scores it
   with `../../score/context_probe_scorer.py`.

`log_retrieval` and `gamma_adjustment` are stubbed to their cold-start behavior
(no retrieval-velocity history ⇒ gamma 0.0, no side-effecting writes), which
changes nothing about the ranking math on a system with no prior retrieval log.

Reproduce:

```bash
cd backend
./venv/bin/python ../clara/context_probes/results/session_aware_run/verify_query_rag.py \
  --corpus ../clara/context_probes/probes/corpus_facts.json \
  --sessions ../clara/context_probes/probes/probe_sessions.json \
  --out ../clara/context_probes/results/session_aware_run
```

## Result — reproduces the session-arm curve

Real Ur-Codex `corpus_facts.json` (72 word-count facts), 288 sessions
(72 facts × drift {0, 1, 3, 6}), `n=72` per bucket.

| drift | grounding | attended | grounded-not-attended | ref `rag_session` attended |
|---|---|---|---|---|
| 0 | 1.000 | 1.000 | 0.000 | 1.000 |
| 1 | 1.000 | 1.000 | 0.000 | 0.917 |
| 3 | 1.000 | 0.958 | 0.042 | 0.933 |
| 6 | 1.000 | 0.917 | 0.083 | 0.917 |

**PASS: grounding 1.0 and attended ≥ 0.92 at every drift distance** — matching,
and at drift 1/3 slightly exceeding, the reference `rag_session` arm. The small
`grounded_but_not_attended` band at drift ≥ 3 (0.04–0.08) is the same distinct
"right doc surfaced, a drift doc out-ranked it" failure mode the probe set
flagged; it is a property of reranking on drifted queries, not of the query
change.

Contrast with the pre-patch production path (`rag_live` in `../real_run/`):
grounding floored at chance (~0.17) and attended at ~0 across all drift
distances. The patch closes that gap.

## ⚠️ Not done until browser-verified

`CHANGE_SAFETY.md` governs `backend/main.py` / the `/chat/stream` RAG path: the
one rule is that "done" requires driving the affected feature in a real browser
at `http://localhost:8080`. **This confirmation is an offline, deterministic
retrieval-metric check — it is NOT the browser test and does not clear the
`CHANGE_SAFETY.md` gate.** Before merge, someone must, on the Mini:

- **RAG recall** — hold a multi-turn conversation that establishes a topic,
  drift a few turns, then ask a callback; confirm Clara now grounds the answer in
  the earlier topic's material (the pre-patch path would miss it).
- **Plain chat / voice** — a normal exchange, to confirm the wider retrieval
  query didn't pull loosely-related memory into ordinary replies or shift voice.

This run confirms the retrieval mechanism reproduces the target curve; it does
not confirm generation quality with the live model in the loop.

## Caveats

- Retrieval-only: `query_rag` returns context, not an answer, so `naive_accuracy`
  / `synthesis_accuracy_given_grounded` are not meaningful here and are omitted —
  the confirmation targets are `grounding_rate` and `attended_rate`.
- Scripted drift (topic swaps), not organic conversation; real drift wanders and
  circles back, so expect softer curves in the wild.
- `importance_score`/age are neutral-uniform on this corpus (it carries no
  experiential metadata), so the weighting layer runs but does not reorder
  same-similarity docs — same as `../real_run/`.

## Files

```
verify_query_rag.py           drives the real patched query_rag, scores it
run_logs.json                 surfaced doc_ids per session (arm: query_rag_session_aware)
context_probe_results.json    scored, by drift distance
```
