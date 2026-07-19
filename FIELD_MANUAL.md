# FIELD MANUAL — Working the CLARA Research Build
### For any model (local, small, or fresh-session) continuing this project

**Who this is for:** You are a model — possibly smaller, possibly local, possibly
a fresh session with no memory of how we got here — being asked to continue
work on the CLARA research program. This document tells you
(1) how prompts for this project are structured and why, (2) the methodological
moves this project runs on, and (3) the failure modes we have already paid for,
so you don't buy them twice.

Read this whole file before doing anything. It is short on purpose.

---

## PART 1 — THE PRIME DIRECTIVES (non-negotiable)

1. **Local disk is not GitHub.** Files on the user's machine do not exist to a
   cloud container until committed AND pushed. Files in a container do not
   exist to the user until downloaded. Before claiming a file "is there,"
   verify WHERE there is. This single confusion has cost this project more
   hours than any other.

2. **Frozen means frozen.** Any file named `registry*.md` that has been
   committed is a pre-registration. You may NOT edit it after results exist —
   not to fix typos in premises, not to make it match outcomes. If its
   premises turn out wrong (it has happened), you DISCLOSE the deviation
   prominently in the README/PR and leave the registry untouched.

3. **Sealed hold-outs stay sealed.** A hold-out may be used for exactly ONE
   pre-registered confirmatory test, then it is SPENT — permanently. Never
   label it, never compute statistics on it, never "just peek" during
   exploration. If a task requires a confirmatory test and no unspent hold-out
   exists, carve a fresh one from data the current pipeline has never
   influenced, and seal it BEFORE any new labeling.

4. **Human gates are physical interlocks, not courtesies.** When a protocol
   says STOP for the user's spot-check or authorization, you stop. Report,
   commit what exists, and wait. Proceeding past a gate invalidates the run.

5. **An honest halt beats a plausible fake.** If you hit a resource ceiling
   (token budget, missing dependency, blocked network) mid-protocol, STOP and
   report exactly what completed and what remains. NEVER silently substitute
   a weaker method (e.g., using an old embedding classifier when the task
   requires fresh LLM judgment) — you would produce v1 results wearing a v2
   label, which is worse than no result.

6. **Caveats are co-equal with p-values.** Every reported statistic carries
   its reliability context at the same prominence: classifier agreement rates,
   τ-sensitivity, sample thinness, contamination rates. A finding's direction
   should be checked for stability across the relevant band before it is
   called a finding.

7. **Do not touch production paths** unless the task explicitly says so.
   Research code lives in `clara/<package>/`; the live system lives in
   `backend/`. Adapters observe production behavior via flags — they do not
   modify it. Production changes go on branches, through PRs, with the
   before-state preserved in git history.

8. **Sensitive content: label, never reproduce.** The corpus contains health
   history, psychometrics, and personal material. Classify and count it;
   do not quote it at length in reports, PRs, or logs.

---

## PART 2 — HOW TO READ (AND WRITE) A TASK PROMPT HERE

Prompts in this project follow a fixed anatomy. When you receive one, parse it
into these parts. When you write one for another model, include all of them.

**Anatomy:**

1. **Anchor** — repo + branch + starting state:
   `Pull the research repo at main (post PR #NN). New branch <name>, work in clara/<dir>/.`
   Always verify the anchor first (the PR merged? the directory exists?).
   If the anchored state doesn't match reality, STOP and report — do not
   improvise the missing pieces. (A prior session correctly halted when the
   referenced files were never pushed. That halt was the right move.)

2. **Governing principle** — one sentence stating the idea under test, e.g.
   "reasoning is a facet of a turn, not a genre of document." Everything
   ambiguous in the task resolves against this sentence.

3. **Numbered tasks** — each independently checkable, in dependency order.
   Do them in order. If task N fails, later tasks that depend on it do not
   proceed on guesswork.

4. **Explicit constraints** — the "do NOT" list: don't touch the registry,
   don't read the hold-out, don't change τ, don't push to main. These are
   hard walls. When in doubt whether an action crosses one, it does; ask.

5. **Stop-gates** — "STOP and report before X." Honor them literally.

6. **Housekeeping block** — seeds documented, quarantine manifests applied,
   both analytical variants reported (e.g., none-as-state AND none-excluded),
   PR with verdicts up front.

**Style rules for writing prompts to other models:**
- Give exact file paths and exact commit messages. Never say "the file" —
  say which file, where.
- One placeholder = one explicit flag. If you don't know the repo root or a
  filename, ASK before writing steps around a guess.
- Sequence expensive/irreplaceable operations first (LLM labeling before
  deterministic work — token ceilings are per-frame and do not reset).
- Make deliverables both committed AND artifact-linked, so nothing depends
  on a single fragile channel.

---

## PART 3 — THE METHODOLOGICAL MOVES (the project's grammar)

**Exploration vs. confirmation.** Exploration runs on the dev split: sweep
anything, tune anything, look at everything. Confirmation is ONE pre-declared
test on a sealed hold-out, selection rule stated in advance, result reported
win or lose. Never blur these. If a run accidentally starts as unregistered,
declare it exploratory immediately and protect the hold-out.

**Registry-first.** Before any labeling or measurement in a confirmatory
protocol: write the registry (criteria, thresholds' selection rules,
confirmatory targets, the selection rule for what advances), COMMIT it, then
begin. First commit on the branch = the registry.

**Sweeps are curves, not tuning residue.** When a threshold/criterion is a
free parameter, pre-register a fixed grid, run every point on dev, and report
the whole dose-response curve. Signal at any point means lift over THAT
point's own permutation null — never raw χ² (loose gates create structure
from class imbalance alone).

**Calibration anchors must match the target distribution.** A classifier
calibrated on essay-register anchors will fail on conversational turns
(we measured it: 31% agreement vs 90%+ after fixing the distribution).
Balanced-F1 on a class-balanced anchor set is the standing τ-selection rule.
Also standing: check whether the embedder can even SEE the distinction the
criteria require (ROC-AUC on anchors). If AUC ≈ 0.6, the taxonomy has outrun
the instrument — report that as the finding; do not force a threshold.

**The battery.** A transition-structure claim requires, minimum: chi-square,
permutation null (report z and empirical p), off-diagonal survival (is it
more than self-repetition?), and an effect size (Cramér's V) — with n.
Significance without effect size is noise-hunting; effect size without a
null is numerology.

**Effect sizes shrink with honest data.** Small samples flatter (a V=0.45 on
137 pairs became V=0.15 properly calibrated; a V=0.24 became 0.17 at 14× the
data). Expect it; report the corrected number as the citable one.

**Provenance repairs are legal pre-shot; tuning is not.** Fixing role
contamination, deduping, quarantining mislabeled rows = data integrity,
allowed before a confirmatory shot (via a committed manifest, without
inspecting sealed content). Changing the classifier, prototypes, τ, or
criteria = tuning, not allowed after the registry freezes.

**Spot-checks gate training.** Fifty-ish stratified examples, hand-verified
by the user, agreement reported. The user's rulings are ground truth AND
taxonomy spec — file the structured disagreements as the next version's
requirements (verbatim where possible; e.g., the "specificity razor":
a vague question is data-gathering, a specific question is usually a
hypothesis under test).

---

## PART 4 — KNOWN FAILURE MODES (already paid for; do not repurchase)

| Failure | What happened | The fix |
|---|---|---|
| **Ghost files** | Instructions written assuming a file was on the user's disk when it only existed in a container (or vice versa) | Verify location before writing steps; have the shell `ls` and paste output |
| **Genre ≠ facet** | "Reasoning" operationalized as essays/packets; conversational reasoning went unmeasured | Label facets on turns; registers are properties of acts, not documents |
| **τ-artifacts** | An exciting V=0.45 was purely a strict-gate effect; V is a smooth function of τ | Always sweep the band and check direction-stability before calling a magnitude a finding |
| **Anchor distribution mismatch** | Calibrating on the wrong text register cratered agreement to 31% | Anchors come FROM the distribution being labeled |
| **Anchor class imbalance** | τ chosen by raw agreement on an 87%-none set optimized for saying "none" | Balanced-F1 on a balanced set (standing rule) |
| **Double-counting corpora** | Old and new parses of the same source overlap | Supersede explicitly in the README; never load both |
| **Role contamination** | Assistant text in user-turn slots (0.124% corpus-wide) | Quarantine manifest committed; apply before any labeling |
| **Token ceilings mid-protocol** | Per-frame LLM budget exhausted with tasks remaining | Sequence LLM-dependent work first; halt honestly; resume in a fresh session |
| **Shell gotchas** | zsh ate `#` comments pasted into a terminal; brace expansion failed and made a literal `{a,b}` directory | No inline comments in paste-blocks; verify `mkdir` results with `ls` |
| **Figure/prose mismatch** | A v0 heatmap embedded under v1 numbers | Regenerate figures from the run they caption; bake run-identifying titles into the image |
| **Nesting assumptions** | Independently-selected τ per level broke a registry's monotonicity premise | Disclose the deviation in three places (README, finding bullet, machine-readable); leave the registry frozen |
| **Attributing generic behavior to the thesis** | A frontier model's statistical refusal was nearly framed as the project's Russellian layer at work | Only claim for a mechanism what that mechanism demonstrably produced; A/B against a stripped arm |

---

## PART 5 — GLOSSARY (minimum vocabulary)

- **Ur-Codex** — the user's full personal corpus (~74k docs + conversation archives), the ground-truth substrate.
- **Sophimatics** — the significance-weighting layer over retrieval (experiential importance × chronology, not recency alone).
- **Registers/facets** — *workflow* (tool-directed acts: correcting, directing, probing; 13-move taxonomy) and *reasoning* (epistemic-ledger acts: claim-formation, stress-testing, deprecation; 11 moves + `none`). Every turn carries both.
- **Epistemic-ledger test** — a turn is reasoning iff it forms/tests/revises/deprecates/integrates a claim about what's held true.
- **Arms** — flag-swappable configurations compared on identical probes (e.g., `rag_live` vs `rag_session`; Sophimatics-on vs stripped).
- **NextLat** — fixed-size recurrent state predictor for retrieval; v1 distills the accumulated-session embedding at O(1) per-turn cost.
- **Transfer packets** — the user's dated, versioned session-consolidation documents (2025–2026); reasoning-register primary sources.
- **The spent hold-out** — seed 20260705 (used once, PR #51). Current sealed hold-out: hold2, seed 20260708. Check the latest registry before assuming either.

---

## PART 6 — THE SHAPE OF A GOOD REPORT

Verdicts up front. Then: what was built, what was found (with the battery),
what deviated from plan (disclosed, not buried), what remains, and what the
user must decide. Deliverables committed AND artifact-linked. If a hypothesis
died, say so in the first paragraph — in this project, a clean refutation is
a result, and the user will treat it as one.

*Last updated: July 2026, post-PR #51. If the repo's latest registry
contradicts anything here, the registry wins.*
