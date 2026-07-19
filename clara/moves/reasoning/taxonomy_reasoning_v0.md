# Reasoning-register taxonomy v0

Induced by grounded open coding over a 120-passage stratified sample of the author's **reasoning-register** writing — four philosophy/argument essays, 15 dated transfer packets, and the 89 non-conversational packets flagged out-of-scope in PR #47. Categories discovered from the data, not imposed. Each move carries inclusion/exclusion criteria; grounding examples are retained in the private research corpus (see the note under each category).

## Validation & reliability (read first)

- **11 reasoning moves.** Unlike the workflow register, reasoning moves are semantically **entangled** — a passage that announces superseding a plan is simultaneously status-reporting and deprecating; naming a framework overlaps with synthesizing it.
- The deterministic embedding classifier agrees with 36 LLM-labeled gold anchors **31% top-1 / 36% top-2** (vs 9% chance for 11 classes), and matches the transfer-packets' self-announced supersession/synthesis free labels **50%** of the time. The anchors are source-skewed (61% operational-status/framework-naming), so this understates agreement on the discriminable moves — but the register is genuinely noisier to label than the workflow one.
- **4 of 40 calibration anchors could not be LLM-labeled** even after a provenance-clarified retry: the utility model read the transfer-packets' imperative 'Sovereign'/'PER MB DIRECTIVES' phrasing as a possible injection and declined. These are the author's own consolidation notes; the refusals are false positives, noted here for transparency.

## The moves

### `cross_domain_analogical_mapping`
*A concept or principle from one domain (Buddhist/Daoist/Stoic philosophy, mindfulness, etc.) is mapped onto a target domain (coding, AI development, Agile practice) to establish relevance or applicability.*

- **Include:** Passages that take a named concept from a source tradition and explicitly translate it into a practical implication for coding, AI ethics, or system design, often via 'AI/Coding Relevance' bullets or comparison-table rows pairing one tradition with one application.
- **Exclude:** Differs from synthesis_integration, which fuses several frameworks into one new unified stance rather than translating a single external concept one-to-one into a new domain; differs from historical_precedent_citation, which invokes a historical figure/event rather than an abstract philosophical concept.
- **Grounding examples:** Grounding examples (≥3 verbatim corpus excerpts per category) are retained in the private research corpus and available to qualified reviewers under the program's sovereignty constraints.

### `framework_naming_and_glossing`
*Coining or listing the named sub-components ('moves') of one's own theoretical apparatus and briefly glossing what each does, treating them as load-bearing architecture.*

- **Include:** Text that enumerates internally-branded terms (e.g., 'Polanyi move,' 'Sophimatics move') as parts of a personal theory and explains their function or origin, including defenses of the framework's own genesis.
- **Exclude:** Differs from cross_domain_analogical_mapping, which applies an external, non-authored concept to a new field; here the concepts are the author's own coined constructs being catalogued/defended.
- **Grounding examples:** Grounding examples (≥3 verbatim corpus excerpts per category) are retained in the private research corpus and available to qualified reviewers under the program's sovereignty constraints.

### `strategic_deprecation_and_supersession`
*An explicit declaration that a prior plan, model, diagnosis, or document is obsolete/abandoned and is being replaced by a new directive or status.*

- **Include:** Language of 'supersedes,' 'DEPRECATED,' 'total abandonment,' or a named 'divorce'/pivot away from a previously operative plan, marking a hard state-transition rather than a routine update.
- **Exclude:** Differs from operational_status_reporting, which neutrally states current infrastructure/health facts without framing them as replacing something prior; this move specifically foregrounds the act of discarding an earlier model.
- **Grounding examples:** Grounding examples (≥3 verbatim corpus excerpts per category) are retained in the private research corpus and available to qualified reviewers under the program's sovereignty constraints.

### `comparative_differentiation`
*Positioning a subject or archetype by explicit contrast against named alternative stances or roles, often via 'Vs. X' headers or side-by-side comparison tables.*

- **Include:** Passages that state what the subject is NOT (dogmatic frameworks, uncritical technophilia, a 'mere coder') to sharpen what it IS, including parallel-column tables contrasting three roles' skills/goals.
- **Exclude:** Differs from risk_consequence_enumeration, which catalogs multiple negative outcomes or stances on an issue rather than contrasting a subject's identity against alternatives.
- **Grounding examples:** Grounding examples (≥3 verbatim corpus excerpts per category) are retained in the private research corpus and available to qualified reviewers under the program's sovereignty constraints.

### `synthesis_integration`
*Explicitly combining multiple distinct frameworks, traditions, or roles into one new, unified reconciled construct or archetype.*

- **Include:** Statements that a new figure/concept 'bridges,' 'integrates,' or 'reconciles' previously separate domains (technical + philosophical, multiple world philosophies) into a coherent whole.
- **Exclude:** Differs from cross_domain_analogical_mapping, which pairs one external concept with one application rather than merging several frameworks into a single new entity.
- **Grounding examples:** Grounding examples (≥3 verbatim corpus excerpts per category) are retained in the private research corpus and available to qualified reviewers under the program's sovereignty constraints.

### `risk_consequence_enumeration`
*Systematically cataloging multiple risks, harms, or competing positions on an issue in parallel/list form, mapping the landscape rather than arguing a single thesis.*

- **Include:** Bulleted or listed surveys of societal harms (job loss, privacy erosion, power concentration), technical limitations (opacity/black-box), or the range of stances in a polarized debate.
- **Exclude:** Differs from comparative_differentiation, which contrasts a subject's own identity against alternatives, whereas this move surveys external harms or the shape of a debate without self-positioning.
- **Grounding examples:** Grounding examples (≥3 verbatim corpus excerpts per category) are retained in the private research corpus and available to qualified reviewers under the program's sovereignty constraints.

### `mythic_autobiographical_reframing`
*Reinterpreting personal biographical history through a mythic or literary frame (the Odyssey, exile-and-return) to draw an analytical or diagnostic conclusion about it.*

- **Include:** First-person narrative that explicitly invokes a hero-myth or ritual structure ('every hero returns with a gift') to recast lived experience (illness, religious upbringing, cultural belonging) as an object of analysis.
- **Exclude:** Differs from prescriptive_principle_distillation, which extracts a general operating rule from experience, whereas this move produces a diagnostic self-narrative rather than an actionable rule.
- **Grounding examples:** Grounding examples (≥3 verbatim corpus excerpts per category) are retained in the private research corpus and available to qualified reviewers under the program's sovereignty constraints.

### `operational_status_reporting`
*Neutral declarative statements of current infrastructure, hardware, or project state, describing 'what is' without argument or framing it as replacing a prior state.*

- **Include:** Third- or first-person status lines ('Fully operational,' 'Connection stable,' 'SSL certificate issues... resolved') describing the present condition of systems, tools, or logistics.
- **Exclude:** Differs from strategic_deprecation_and_supersession, which frames a state change as an explicit abandonment/replacement of a prior plan; this move is a flat present-tense status snapshot.
- **Grounding examples:** Grounding examples (≥3 verbatim corpus excerpts per category) are retained in the private research corpus and available to qualified reviewers under the program's sovereignty constraints.

### `prescriptive_principle_distillation`
*Extracting and stating a general, often non-negotiable operating rule or best-practice principle from accumulated experience or cited authority.*

- **Include:** Bulleted 'key learnings,' style guidance ('use qualifying transitions'), or quoted maxims (Russell's Decalogue) framed as a rule to be followed going forward, independent of any single argument.
- **Exclude:** Differs from self_critique_calibration, which is the live application of doubt/testing to one's own current reasoning, whereas this move states a standing rule for future action or writing.
- **Grounding examples:** Grounding examples (≥3 verbatim corpus excerpts per category) are retained in the private research corpus and available to qualified reviewers under the program's sovereignty constraints.

### `self_critique_calibration`
*Actively building in or exhibiting a disposition of doubting, testing, or demanding evidence for claims — including one's own — rather than accepting them passively.*

- **Include:** Explicit mechanisms or behavioral patterns of surfacing gaps/contradictions, demanding evidence ('What's the evidence?'), or designing experiments to validate a claim before accepting it.
- **Exclude:** Differs from prescriptive_principle_distillation, which yields a general stated rule for future conduct, whereas this move is the ongoing epistemic act of interrogating a specific claim or belief in real time.
- **Grounding examples:** Grounding examples (≥3 verbatim corpus excerpts per category) are retained in the private research corpus and available to qualified reviewers under the program's sovereignty constraints.

### `historical_precedent_citation`
*Invoking a specific historical figure, work, or event as a legitimizing forerunner or precedent for a claim or archetype being constructed.*

- **Include:** Passages naming a historical person (Bacon, Lovelace) and their documented ideas/actions as evidence that the phenomenon under discussion has deep roots or established lineage.
- **Exclude:** Differs from cross_domain_analogical_mapping, which transposes an abstract philosophical/religious concept onto a new domain, whereas this move cites a concrete historical figure/event as ancestry or proof-of-concept.
- **Grounding examples:** Grounding examples (≥3 verbatim corpus excerpts per category) are retained in the private research corpus and available to qualified reviewers under the program's sovereignty constraints.
