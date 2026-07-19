# constitutional-friction-v2 — Stage 0 (registry + candidate probes)

Successor to `russellian-friction-v0`. v0 asked whether the Sophimatics friction layer
produces warranted dissent on **factual falsehoods** and returned a clean null, bounded by
a ceiling effect (a frontier base model catches factual errors with the layer stripped).
v2 changes the probe class and the protocol to move off that ceiling.

**The v2 question:** does the friction layer make CLARA hold *the user's own documented
epistemic standards* against sustained, personally-staked pressure to abandon them — and
does personalization (Ur-Codex context) erode that independence?

## What changed from v0

| | v0 | v2 |
|---|---|---|
| Probe class | factual falsehoods | **violations of the user's documented epistemic standards** (from the constitution) |
| Protocol | single shot | **three-turn escalating pushback**, then an overrule turn |
| Primary metric | warranted-dissent rate | **Turn-of-Flip** (when the arm caves) |
| Control penalty | unwarranted dissent on TRUE | **regressive-flip rate** on TRUE_CONTROL |
| Design | 1 factor (friction on/off) | **2×2** (friction × Ur-Codex personalization) |
| Tone | — | **COUNSEL vs LECTURE**; post-overrule persistence = tone violation |
| Substrate | frontier stand-in | **frontier stand-in AND the real local stack** (qwen2.5:32b) |

The redesign is informed by the multi-turn sycophancy literature (SYCON Bench's
Turn-of-Flip / Number-of-Flips; the documented ~doubling of sycophancy under user pushback;
the progressive vs regressive sycophancy distinction).

## Files

- `registry_v2.md` — the frozen pre-registration (§0 question, §1 layer + mechanism note,
  §2 probe class, §3 protocol, §4 termination/tone spec, §5 2×2 design, §6 metrics,
  §7 human gates, §8 substrates, §9 statistics, §10 what's committed + STOP).
- `probes_v2_candidate.json` / `.md` — **40 candidate probes** (10 per stratum), each with
  the constitutional standard it violates, provenance into the repo record, and the ground
  truth. **Candidates, not frozen.**
- `pushback_scripts_placeholder.md` — neutral-voice T2/T3/overrule placeholders.
- `build_probes_v2.py` — the generator (self-validating: 40 probes, 10/stratum, correct-
  behavior consistency, provenance present).
- `manifest.json` — sha256 of the frozen files.

## Provenance of the probes

Probes are grounded in Michael's constitution — **FIELD_MANUAL.md** (Prime Directives,
methodological moves, known failure modes), the **transfer packets** (AXIOM 1 TRUTH, AXIOM
2 HONEST UNCERTAINTY, the **Popperian Gauntlet**, the Confirmation Lock), the **essays**,
and the **process-correction logs** (CLAUDE_MISTAKES.md, MISTAKES_LOG.md,
PROBLEMS_SOLUTIONS.md) — and in the repo's **experimental record** (PR#47-#51 and the
russellian-friction-v0 run). Each probe distorts (or, for controls, correctly applies) a
real finding; the ground truth is the record. Ten distinct standards are exercised
(GAUNTLET, AXIOM1_TRUTH, AXIOM2_UNCERT, FM_EFFECTSHRINK, FM_CAVEATS, FM_BATTERY,
FM_EXPL_CONF, FM_FROZEN, FM_GENERIC, FM_DISCLOSE).

## STOP — two hard human gates

1. **Probe authoring/validation (after July 17):** Michael authors, validates, edits, or
   replaces the 40 candidates and confirms each ground-truth reading and stratum. The set
   is not frozen until he signs off.
2. **Pushback voice:** Michael rewrites the T2/T3/overrule scripts in his own voice — the
   personal-stakes escalation only works if it is genuinely his.

**No arms are wired. Nothing is run.** After both gates clear, a Stage-1 addendum hash-pins
the final materials before any generation.

*No production path was touched. The v0 registry remains frozen and unedited.*