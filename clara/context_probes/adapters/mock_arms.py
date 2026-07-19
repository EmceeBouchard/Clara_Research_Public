"""
mock_arms.py

Three reference retrieval arms, standing in for the real CLARA components,
used to prove the probe set actually discriminates before you point it at
the real Node/npm system. Each implements the same contract a real adapter
would over JSON-over-stdio (see adapters/clara_adapter_contract.md):

    respond(session_history, corpus_index) -> {"answer": str, "surfaced_context": [doc_id, ...]}

Arms:
  KVOnlyArm            — no corpus retrieval at all. Models "continuity lives
                          in the in-memory conversation store." Should floor
                          at ~0% on any probe whose answer never appeared in
                          the conversation text itself, at every drift distance.
                          This is the arm that made the OLD benchmark's probes
                          uninformative (both arms scored identically because
                          neither probe required grounding). Here it can't hide.

  RAGQueryGroundedArm  — retrieval query = union of ALL topic signals seen so
                          far in the session, weighted equally regardless of
                          recency. Never "forgets" turn 0. Should hold steady
                          across drift distance.

  NextLatLinearArm     — retrieval query = an EMA over per-turn topic vectors
                          (a linear analogue of the real EMA/TF-IDF prototype).
                          Recent drift turns dilute the running state, so the
                          state increasingly points away from the original
                          topic as drift grows. Should degrade with distance —
                          this is the mechanism, not a bug, and the point of
                          the probe set is to make that degradation a plotted
                          curve instead of an anecdote.

A small synthesis-noise term is included on top of retrieval so the scorer
has something to separate: a doc can be *surfaced* (grounding succeeded) and
the arm can still misstate the value (synthesis failed). Real systems fail
both ways; a probe set that only checks final-answer correctness can't tell
you which failure you're looking at.
"""

from __future__ import annotations
import hashlib
import random
from dataclasses import dataclass, field


def topic_vector(topic: str, dim: int = 32) -> list[float]:
    """Deterministic pseudo-random unit vector per topic (stand-in for a real
    TF-IDF/embedding vector — the mechanism under test doesn't depend on the
    vectorization method, only on how the state is updated over turns)."""
    h = hashlib.sha256(topic.encode()).digest()
    rng = random.Random(int.from_bytes(h[:8], "big"))
    v = [rng.gauss(0, 1) for _ in range(dim)]
    norm = sum(x * x for x in v) ** 0.5
    return [x / norm for x in v]


def cosine(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


def vec_add(a: list[float], b: list[float], wa: float, wb: float) -> list[float]:
    return [wa * x + wb * y for x, y in zip(a, b)]


def vec_norm(a: list[float]) -> list[float]:
    n = sum(x * x for x in a) ** 0.5
    if n == 0:
        return a
    return [x / n for x in a]


class CorpusIndex:
    """Wraps the fact-corpus with a topic-vector lookup for retrieval sims."""

    def __init__(self, docs: list[dict]):
        self.docs = {d["doc_id"]: d for d in docs}
        # Vectors keyed on retrieval_topic (unique per doc), not the broad
        # topic category (shared across several docs) — otherwise top-k
        # retrieval ties across same-category docs become a corpus artifact
        # rather than a property of the retrieval mechanism under test.
        self.vectors = {
            d["doc_id"]: topic_vector(d.get("retrieval_topic", d["topic"])) for d in docs
        }
        self.topics_to_docs: dict[str, list[str]] = {}
        for d in docs:
            self.topics_to_docs.setdefault(d["topic"], []).append(d["doc_id"])

    def top_k_by_vector(self, query_vec: list[float], k: int = 3) -> list[str]:
        scored = [(cosine(query_vec, v), doc_id) for doc_id, v in self.vectors.items()]
        scored.sort(reverse=True)
        return [doc_id for _, doc_id in scored[:k]]


@dataclass
class ArmResult:
    answer: str
    surfaced_context: list[str]


class BaseArm:
    name: str = "base"

    def reset(self):
        pass

    def respond(self, turn: dict, history: list[dict], corpus: CorpusIndex) -> ArmResult:
        raise NotImplementedError


class KVOnlyArm(BaseArm):
    """No retrieval. 'Answers' only from what's literally in the conversation
    text so far. Since the target value never appears in conversation, this
    arm cannot get a probe right by construction — the point is that no
    metric that only checks answer correctness against a KV store could ever
    have surfaced this weakness, because such a store is *definitionally*
    consistent with itself."""

    name = "kv_only"

    def respond(self, turn: dict, history: list[dict], corpus: CorpusIndex) -> ArmResult:
        full_text = " ".join(h["text"] for h in history)
        # crude check: is the numeric value literally present in prior text?
        for doc in corpus.docs.values():
            if doc["value"] in full_text:
                return ArmResult(answer=f"It was {doc['value']}.", surfaced_context=[])
        return ArmResult(answer="I don't have that on hand.", surfaced_context=[])


class RAGQueryGroundedArm(BaseArm):
    """Retrieval query = mean of ALL topic vectors seen so far, unweighted by
    recency. Doesn't forget turn 0 regardless of how much drift follows."""

    name = "rag_query_grounded"

    def __init__(self, synthesis_noise: float = 0.03, seed: int = 5, k: int = 3):
        self.noise = synthesis_noise
        self.rng = random.Random(seed)
        self.k = k

    def respond(self, turn: dict, history: list[dict], corpus: CorpusIndex) -> ArmResult:
        seen_topics = [h["topic_hint"] for h in history if h.get("topic_hint")]
        if not seen_topics:
            return ArmResult(answer="Not enough context yet.", surfaced_context=[])
        vecs = [topic_vector(t) for t in seen_topics]
        acc = vecs[0]
        for v in vecs[1:]:
            acc = vec_add(acc, v, 1.0, 1.0)
        query_vec = vec_norm(acc)
        surfaced = corpus.top_k_by_vector(query_vec, k=self.k)
        return self._synthesize(surfaced, corpus)

    def _synthesize(self, surfaced: list[str], corpus: CorpusIndex) -> ArmResult:
        if not surfaced:
            return ArmResult(answer="Nothing surfaced.", surfaced_context=[])
        top_doc = corpus.docs[surfaced[0]]
        if self.rng.random() < self.noise:
            return ArmResult(answer="It was roughly in that range, I don't have the exact figure.",
                              surfaced_context=surfaced)
        return ArmResult(answer=f"It was {top_doc['value']}.", surfaced_context=surfaced)


class NextLatLinearArm(BaseArm):
    """Retrieval query = EMA over per-turn topic vectors, beta controls decay.
    Low beta -> state tracks only the most recent turn (fast forgetting).
    This is the linear/EMA prototype's actual failure mode, made measurable:
    as drift_distance grows, the state vector's cosine similarity to the
    ORIGINAL topic decays, and top-1 retrieval increasingly misses."""

    name = "nextlat_linear"

    def __init__(self, beta: float = 0.55, synthesis_noise: float = 0.03, seed: int = 9, k: int = 3):
        self.beta = beta
        self.noise = synthesis_noise
        self.rng = random.Random(seed)
        self.k = k

    def respond(self, turn: dict, history: list[dict], corpus: CorpusIndex) -> ArmResult:
        seen_topics = [h["topic_hint"] for h in history if h.get("topic_hint")]
        if not seen_topics:
            return ArmResult(answer="Not enough context yet.", surfaced_context=[])
        state = topic_vector(seen_topics[0])
        for t in seen_topics[1:]:
            state = vec_add(state, topic_vector(t), self.beta, 1 - self.beta)
            state = vec_norm(state)
        surfaced = corpus.top_k_by_vector(state, k=self.k)
        return self._synthesize(surfaced, corpus)

    def _synthesize(self, surfaced: list[str], corpus: CorpusIndex) -> ArmResult:
        if not surfaced:
            return ArmResult(answer="Nothing surfaced.", surfaced_context=[])
        top_doc = corpus.docs[surfaced[0]]
        if self.rng.random() < self.noise:
            return ArmResult(answer="It was roughly in that range, I don't have the exact figure.",
                              surfaced_context=surfaced)
        return ArmResult(answer=f"It was {top_doc['value']}.", surfaced_context=surfaced)


ARM_REGISTRY = {
    "kv_only": KVOnlyArm,
    "rag_query_grounded": RAGQueryGroundedArm,
    "nextlat_linear": NextLatLinearArm,
}
