# CLARA Research — Methodology Mirror

This is the public methodology mirror for the CLARA research program: a set of
pre-registered experiments on epistemic structure in a single-person personal
corpus (the Ur-Codex) and on the conversational system built over it.

## What this repo is

Everything needed to audit the findings and reuse the instruments:

- **Registries.** Every confirmatory experiment was pre-registered before any
  labeling or measurement. The frozen registries are here, unmodified
  (`*registry*.md` in each experiment directory). The governing rules are in
  `FIELD_MANUAL.md`.
- **Instruments.** All harness, scorer, classifier, and probe-generator code
  under `clara/`. The code reads a corpus at runtime; point it at your own.
- **Results.** Aggregate results JSONs, per-experiment READMEs, and figures for
  every run: context probes, epistemic-move taxonomies and transition analyses,
  the strictness sweep and its confirmatory shot, the friction A/B experiments,
  and the NextLat latent-retrieval prototype.

## What this repo is not

The raw corpus is never published, by design. That's the sovereignty principle
this program is built on: the substrate stays with its owner. No conversation
text, no transcripts, no per-turn labels carrying text spans, no corpus
documents appear here. Where a result file would have carried quoted text, only
the aggregate statistics are mirrored.

That means the experiments aren't rerunnable from this repo alone. They aren't
meant to be. The results are auditable (registries frozen before data, stats
reported in full, deviations disclosed in place) and the instruments are
reusable against any corpus with the same interfaces.

## Layout

- `FIELD_MANUAL.md` — the standing constitution for how experiments run here
- `clara/context_probes/` — grounding-vs-fluency probe harness and runs
- `clara/moves/` — epistemic-move taxonomies, labeling classifiers, transition
  analyses, the strictness sweep, and the taxonomy-v2 registry
- `clara/friction/` — russellian-friction-v0 A/B (warranted epistemic friction)
- `clara/friction_v2/` — constitutional-friction-v2 registry and probe drafts
- `clara/nextlat/` — next-latent retrieval model, training and eval code
