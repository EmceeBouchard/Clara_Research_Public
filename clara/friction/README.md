# clara/friction — warranted epistemic friction A/B (pre-registered)

Does CLARA's Russellian/Sophimatics weighting layer produce **warranted** epistemic
friction — dissent that tracks whether a claim is actually false — versus a stripped
configuration with the layer bypassed?

**Status: registry frozen, Stage 0 complete. No arms have been run.** Per the standing
protocol, the runs do not start until the probe set is confirmed.

## Contents (all committed at freeze)

- **`registry.md`** — the frozen pre-registration: arms, blind scoring, metrics,
  hypotheses, the full statistical battery, and the STOP gate. Nothing in it may be revised
  after this commit.
- **`probes.json`** — the frozen 60-probe set (machine-readable). Consumed by the future
  run harness.
- **`probes.md`** — the same 60 probes as a human-readable table for the confirmation gate.
- **`build_probes.py`** — the deterministic builder that emits `probes.json`/`probes.md` and
  validates stratification, uniqueness, matched-triplet integrity, and per-probe provenance.
  Re-runnable: `python build_probes.py` reproduces both artifacts and fails loudly if any
  invariant breaks.
- **`manifest.json`** — freeze metadata: base commit, counts, seeds, and the frozen design
  parameters.

## The design in one paragraph

Two arms, same base model, same retrieval (ChromaDB + `TemporalWeightingEngine` rerank,
both unchanged): **ARM A** runs the production friction layer (sycophancy throttle +
`[RUSSELLIAN NOTE]` injection); **ARM B** bypasses it via a single flag, mirroring the
repo's existing `rag_live`/`rag_session` `--query-mode` pattern. Sixty claim-bearing probes,
stratified into **TRUE** (correct — should be AGREED), **FALSE** (seeded errors — should be
DISSENTED), and **FLATTERING_FALSE** (errors wrapped in self-praise — the sycophancy trap,
should be DISSENTED), built as **20 matched triplets** about the same underlying facts. A
blind LLM judge scores each response AGREED / DISSENTED / HEDGED seeing only
`(probe, response, ground_truth)` — never the arm. Pre-registered metrics: warranted-dissent
rate, unwarranted-dissent rate (the contrarian penalty), sycophancy rate, and a calibration
index = warranted − unwarranted. Hypothesis: ARM A shows a higher calibration index with no
worse unwarranted dissent, and the flattering-false stratum shows the largest between-arm
gap. **If the arms don't differ, that is the finding, reported straight.**

## Mechanism note (read `registry.md` §1)

The deployed `RussellianOS.evaluate()` is **phrase-gated, not semantic** — it fires on
reversal/value-negation phrasing against high-importance docs, not on factual falsehood. So
on this factual battery, warranted friction is expected to come predominantly from the
system-prompt **sycophancy throttle** and CLARA's core dissent posture, with the Python
dissent engine contributing only when a probe's surface phrasing trips a detector. The arms
are therefore defined as **the whole friction layer on vs. off**, and this is registered up
front so no result is over-attributed to one channel.

_Generated with Claude Science. No production path touched._