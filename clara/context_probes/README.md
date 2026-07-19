# Context-dependent probe set — closing the Option 1 → 2 → 3 loop

**What this is for:** the Option-1/2/3 run found that RAG and NextLat-linear
scored *identically* on continuity, because the old probes were answerable
from the in-memory KV store alone — neither arm's retrieval mechanism was
ever actually exercised. This package is the fix: probes whose correct
answer exists **only** in one corpus document, never in conversation
history, so grounding is the only path to a correct answer.

Design constraint that makes this work: every fact's value is an arbitrary
number (e.g. `5.3403`) tied to a document via topic + a unique entity name.
No system can get it right by guessing, prior knowledge, or conversational
carry-over — only by having actually retrieved that document.

## What it measures — four numbers, not one

| Metric | What it actually tells you |
|---|---|
| `grounding_rate` | Did the target document appear *anywhere* in what was surfaced at the probe turn? |
| `attended_rate` | Was the target document the **top-ranked** doc — i.e. the one actually used to synthesize the answer? |
| `synthesis_accuracy_given_grounded` | Given the doc appeared *somewhere* in context, was the answer correct? |
| `naive_accuracy` | Was the final answer just... correct? (the number a plain accuracy check would give you — kept specifically to show how little it tells you on its own) |

## Result, run against three reference arms (synthetic corpus, 60 facts × 4 drift distances = 240 sessions)

![grounding vs. attended vs. drift](results/context_probe_curves.png)

**1. The probe set does what the old one couldn't.** `kv_only` — an arm that
never touches the corpus — floors at 0% on every metric, at every drift
distance. That's the control: under the OLD benchmark, an arm this broken
scored identically to a working RAG arm, because the old probes never
required grounding. Here it can't hide. That alone is the fix finding #3
asked for.

**2. RAG and NextLat-linear are now genuinely discriminated, and it's not
close.** Both hold ~100% attended-rate through drift distance 1. By distance
3 they're already diverging (RAG 70% attended vs. NextLat 65% — close but
NextLat already trailing). By distance 6 it's not subtle: **RAG 42%
attended vs. NextLat 7%.** The EMA's exponential forgetting crosses over
RAG's slower arithmetic dilution somewhere between distance 3 and 6 — a
threshold, not a straight line down. If you only ran distance-3 probes
you'd conclude the arms are close. You'd be wrong; you just hadn't drifted
far enough to see the collapse.

**3. An unplanned finding: "grounded" and "attended" are not the same
thing, and the gap matters.** I designed this expecting one grounding
number. Instead, at higher drift, both arms started returning the right
document *somewhere* in their top-3 retrieval — but generation didn't
always attend to it (RAG: 20 percentage points of "grounded but not
attended" at distance 3). This is a distinct failure mode from "never
retrieved," and it means a system can look fine on grounding_rate alone
while still giving wrong answers, because retrieval succeeded and ranking
or attention afterward didn't. Worth checking for in the real system before
concluding a fix belongs in retrieval versus in whatever ranks/selects from
retrieved candidates.

## Files

```
probes/
  generate_corpus_facts.py     # synthetic fact-bearing corpus (unguessable values)
  generate_probe_scripts.py    # drift-scripted multi-turn sessions (distances 0,1,3,6)
  corpus_facts.json            # generated: 60 docs
  probe_sessions.json          # generated: 240 sessions
adapters/
  mock_arms.py                 # 3 reference arms: kv_only, rag_query_grounded, nextlat_linear
  clara_adapter_contract.md    # spec for wiring your real Node/npm CLARA system
harness/
  run_context_probes.py        # runs any arm through all sessions, logs surfaced_context
score/
  context_probe_scorer.py      # the 4-metric scorer, broken out by drift distance
results/
  run_logs.json                # raw per-session responses, 3 arms
  context_probe_results.json   # scored, by arm x drift distance
  make_chart.py / context_probe_curves.png
```

## Pointing this at the real system

Two changes needed on your end, both additive — nothing about CLARA's
architecture has to move:

1. **Adapter reports `surfaced_context` per turn**, not just the answer.
   See `adapters/clara_adapter_contract.md` — if Sophimatics re-weights
   candidates before generation, report the post-weighting set; that's
   what the model actually saw.
2. **Corpus facts should come from your real 73,967-file corpus**, not the
   synthetic stand-in. Easiest path: pick ~50-100 real files, extract one
   specific, unambiguous fact from each (a number, a date, a named
   quantity — something that can't be guessed), and build a
   `corpus_facts.json` with the same schema by hand or with a light script.
   The synthetic generator is there as a template, not a requirement — the
   contract only cares about the JSON shape.

Once wired, run the same harness against your live RAG arm and NextLat
prototype (from Option 2) instead of the mock arms, using real drift —
actual multi-turn conversations that wander before circling back — instead
of scripted topic swaps. That's the point where finding #3 gets answered
for CLARA specifically, not just demonstrated on a stand-in.
