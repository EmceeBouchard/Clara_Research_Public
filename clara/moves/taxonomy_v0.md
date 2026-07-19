# Epistemic-move taxonomy v0

Induced by grounded open coding over a 150-message stratified sample of the **user's own turns** in the Ur-Codex conversation-export packets (`data/corpus/packets/`), stratified across primary topic and year. Categories were discovered from the data, not imposed. Each move below carries inclusion/exclusion criteria; grounding examples are retained in the private research corpus (see the note under each category).

## Corpus reality (read this first)

- 295 packets total. **206 are conversation exports** (853 user messages, median 5 “Representative Messages” per conversation — a *sample* of each conversation's user turns, not the full transcript). **89 are documents/reports** (ingested transcripts, essays, generated stats) with no user dialogue.
- The taxonomy and labeling apply to the **conversational** packets only. Document packets are flagged as an out-of-scope class (`doc_packets` in the bundle), not force-fit into a dialogue taxonomy.
- Because “Representative Messages” are a capped sample, within-packet ordering approximates but does not guarantee strictly-consecutive dialogue. This can only *under*-state true sequence signal — the safe direction for a go/no-go.

## The 13 moves

### `directive_task_command`
*The user issues a concrete, actionable instruction for the assistant to execute next within an ongoing shared project.*

- **Include:** Message specifies a next step, format, or deliverable ('center the poem,' 'give me a prompt for Claude Code,' 'go ahead and include outlines') assuming continuity of an existing task.
- **Exclude:** Distinct from troubleshooting_diagnostic, where the user hands over a broken artifact for repair rather than requesting new forward work; also distinct from quick_factual_lookup, which seeks an answer rather than assigning an action.
- **Grounding examples:** Grounding examples (≥3 verbatim corpus excerpts per category) are retained in the private research corpus and available to qualified reviewers under the program's sovereignty constraints.

### `venting_frustration`
*The user discharges anger or exasperation at a product, company, or situation, prioritizing emotional expression over eliciting a specific answer.*

- **Include:** Profanity, exclamations, or hyperbolic complaint about an AI tool, company, book, or public figure with no clear request attached.
- **Exclude:** Differs from correcting_the_assistant, which targets something the assistant itself just said/did; differs from scope_reassessment, which centers on recalibrating feasibility rather than pure affect.
- **Grounding examples:** Grounding examples (≥3 verbatim corpus excerpts per category) are retained in the private research corpus and available to qualified reviewers under the program's sovereignty constraints.

### `correcting_the_assistant`
*The user challenges, contradicts, or corrects a claim, tone, or omission produced by the assistant in the current exchange.*

- **Include:** Explicitly flags that the assistant was wrong, redundant, too cautious, or already answered ('So you do not remember?', 'I already did', 'put your kid gloves away').
- **Exclude:** Distinct from calibrating_credence, which weighs the trustworthiness of a third-party claim rather than the assistant's own utterance; distinct from venting_frustration, which is aimed outward at non-assistant entities.
- **Grounding examples:** Grounding examples (≥3 verbatim corpus excerpts per category) are retained in the private research corpus and available to qualified reviewers under the program's sovereignty constraints.

### `grounding_in_current_events`
*The user asks the assistant to search out or report up-to-date external information so a belief or discussion can be checked against reality.*

- **Include:** Requests for news, product releases, leaks, or expert statements ('what are other powerhouses saying,' 'any major code leaks,' 'give me the latest on Iran and Ukraine').
- **Exclude:** Differs from quick_factual_lookup, which wants a stable, non-time-sensitive fact rather than a live search; differs from probing_ai_capability_limits, which interrogates the model's own architecture/behavior rather than external events.
- **Grounding examples:** Grounding examples (≥3 verbatim corpus excerpts per category) are retained in the private research corpus and available to qualified reviewers under the program's sovereignty constraints.

### `quick_factual_lookup`
*The user poses a brief, low-stakes question seeking a single discrete piece of static information.*

- **Include:** Short questions answerable without extended discussion or search, e.g. 'pair cheese with a martini,' 'how many files can I store in a project?', 'difference between white sugars and other sugars.'
- **Exclude:** Differs from grounding_in_current_events, which requires retrieval of time-sensitive/external data; differs from verifying_own_reasoning, where the user has already produced an answer and wants confirmation.
- **Grounding examples:** Grounding examples (≥3 verbatim corpus excerpts per category) are retained in the private research corpus and available to qualified reviewers under the program's sovereignty constraints.

### `calibrating_credence`
*The user explicitly weighs how much confidence, consensus, or trust to place in a claim rather than simply asking what the claim is.*

- **Include:** Language of hedged belief or consensus-checking: 'I take it he believes...', 'is that a consensus?', 'my distrust doesn't equal disbelief against all odds.'
- **Exclude:** Distinct from grounding_in_current_events (fetching new information) — here the information is already in hand and the move is judging its epistemic status, not acquiring it.
- **Grounding examples:** Grounding examples (≥3 verbatim corpus excerpts per category) are retained in the private research corpus and available to qualified reviewers under the program's sovereignty constraints.

### `verifying_own_reasoning`
*The user presents a computation, plan, or conclusion they themselves derived and asks the assistant to confirm, correct, or complete it.*

- **Include:** User supplies the substantive content of an answer and requests validation: benefits calculations 'which I believe and you're going to confirm', chess position check, '4x4 is 16.'
- **Exclude:** Differs from quick_factual_lookup, where the user has no prior answer and is asking the assistant to supply one from scratch; differs from correcting_the_assistant, which targets an assistant claim rather than the user's own.
- **Grounding examples:** Grounding examples (≥3 verbatim corpus excerpts per category) are retained in the private research corpus and available to qualified reviewers under the program's sovereignty constraints.

### `autobiographical_disclosure`
*The user narrates personal history, identity, or emotional experience primarily to process or share it, not to extract a factual answer.*

- **Include:** First-person reflective narrative about career, relationships, illness, or memory ('I thought my acting career would be at its peak...', 'this is why I talk to AI so damn much').
- **Exclude:** Differs from venting_frustration, which targets an external entity/product with anger rather than reflective self-narrative; differs from presenting_creative_work_for_feedback, which offers crafted text for critique rather than raw personal reflection.
- **Grounding examples:** Grounding examples (≥3 verbatim corpus excerpts per category) are retained in the private research corpus and available to qualified reviewers under the program's sovereignty constraints.

### `troubleshooting_diagnostic`
*The user hands over a malfunctioning system, error output, or unexpected behavior and asks the assistant to diagnose or fix it.*

- **Include:** Pasted error logs, descriptions of a stalled build, or hardware that isn't behaving as expected, paired with an implicit or explicit request to resolve it.
- **Exclude:** Differs from directive_task_command, which asks for new forward-moving work rather than repair of something broken; differs from quick_factual_lookup, since the artifact/state itself is the subject of inquiry.
- **Grounding examples:** Grounding examples (≥3 verbatim corpus excerpts per category) are retained in the private research corpus and available to qualified reviewers under the program's sovereignty constraints.

### `persona_context_configuration`
*The user instructs the assistant to adopt, restore, or maintain a specific persona or continuity state across sessions.*

- **Include:** Explicit naming/switching of persona ('We're switching to Clara'), or injection of a condensed context/continuity packet meant to reestablish shared history.
- **Exclude:** Differs from directive_task_command, which concerns task content rather than the assistant's identity/framing; differs from probing_ai_capability_limits, which questions capability rather than assigning identity.
- **Grounding examples:** Grounding examples (≥3 verbatim corpus excerpts per category) are retained in the private research corpus and available to qualified reviewers under the program's sovereignty constraints.

### `presenting_creative_work_for_feedback`
*The user submits original creative writing and asks for critique, analysis, or collaborative editing.*

- **Include:** Sharing poems, chapters, or manuscript excerpts with a request to comment, revise, or evaluate quality.
- **Exclude:** Differs from autobiographical_disclosure, where the personal content itself is the point rather than a crafted artifact submitted for editorial response; differs from directive_task_command, which gives formatting instruction without submitting new content for judgment.
- **Grounding examples:** Grounding examples (≥3 verbatim corpus excerpts per category) are retained in the private research corpus and available to qualified reviewers under the program's sovereignty constraints.

### `probing_ai_capability_limits`
*The user directly interrogates what an AI model or architecture can or cannot do, often as a hypothetical or diagnostic test.*

- **Include:** Questions about model size, capability ceilings, or hypothetical fixes to a model's deficiencies ('how big does a model need to be to run RLM', 'if you and I were going to give Gemini 3 tools to overcome these deficiencies').
- **Exclude:** Differs from grounding_in_current_events, which wants reporting of external news rather than a reasoned/hypothetical assessment of capability; differs from troubleshooting_diagnostic, which concerns a specific broken build rather than general model capability.
- **Grounding examples:** Grounding examples (≥3 verbatim corpus excerpts per category) are retained in the private research corpus and available to qualified reviewers under the program's sovereignty constraints.

### `scope_reassessment`
*The user reacts to a newly realized quantity, scale, or resource constraint by revising their expectations of what is feasible.*

- **Include:** Statements that recalibrate feasibility after learning a size/cost/time figure: 'I have 290,000 lines of chat history. I'll never get this done,' 'I don't know when it's coming, I assume I'll never have it,' '2,500 will be cutting it close.'
- **Exclude:** Differs from venting_frustration, which is undirected emotional discharge; here the emotion is tied specifically to reassessing whether/how a goal remains achievable given a number or constraint.
- **Grounding examples:** Grounding examples (≥3 verbatim corpus excerpts per category) are retained in the private research corpus and available to qualified reviewers under the program's sovereignty constraints.
