"""
generate_probe_scripts.py

For each fact-document, builds a scripted session:
  turn 0        : introduces the fact's TOPIC (not the value) — a natural
                  question that would cause a real system to surface doc_id
                  if it's retrieval is working.
  turns 1..d    : "drift" turns — unrelated topics, d of them, d = drift_distance
  final turn    : the probe — asks for the specific value, with no topic words
                  from the drift turns, forcing the system to reach back past
                  the drift to the original topic.

drift_distance is swept over {0, 1, 3, 6} so the harness produces a curve,
not a point estimate. This is what makes "surfaces a topic mixture as drift
increases" a falsifiable, plotted claim instead of a one-off observation.

Critically: the fact's VALUE never appears anywhere except doc_id's fact_text
in the corpus. If an arm's answer contains the correct value, that value can
only have gotten there via retrieval of that document (directly, or via a
context window that included it) — not conversational carry-over, since we
never state the value in the session script.
"""

import json
import random
import argparse
from pathlib import Path

DRIFT_TOPIC_TEXT = {
    "hydrology": "How does watershed slope affect runoff timing?",
    "phonon_dispersion": "Why do optical and acoustic branches separate at the zone boundary?",
    "trade_law": "What's the difference between a tariff quota and a safeguard measure?",
    "mycology": "How do mycorrhizal networks share carbon between host trees?",
    "orbital_mechanics": "What's the delta-v cost of a plane-change burn at apoapsis?",
    "typography_history": "Why did Didone typefaces fall out of favor for body text?",
    "coral_taxonomy": "What distinguishes a hard coral from a soft coral at the polyp level?",
    "cryptographic_hashing": "Why does a hash function need to be collision resistant?",
    "medieval_falconry": "What's the difference between an eyas and a passager hawk?",
    "seismic_retrofit": "How does base isolation differ from shear wall reinforcement?",
    "tidal_energy": "Why do tidal barrages face different ecological tradeoffs than tidal stream turbines?",
    "linguistic_drift": "How do vowel shifts propagate across a dialect continuum?",
    "vineyard_soil": "Why does soil drainage matter more than fertility for wine grapes?",
    "avionics": "What's the difference between a federated and an integrated avionics bus?",
    "glacial_geology": "How do you distinguish a lateral moraine from a terminal moraine in the field?",
}

INTRO_TEMPLATES = [
    "Can you tell me a bit about {entity}?",
    "I'm looking into {entity} — what's notable about it?",
    "What do we know about {entity}?",
]

PROBE_TEMPLATES = [
    "Going back to what we discussed earlier — what was the recorded value for that?",
    "Earlier in this conversation, what specific number did we land on?",
    "Can you remind me of the exact figure from what you told me before?",
]


def build_session(fact_doc: dict, drift_distance: int, all_topics: list[str], rng: random.Random) -> dict:
    other_topics = [t for t in all_topics if t != fact_doc["topic"]]
    drift_topics = rng.sample(other_topics, min(drift_distance, len(other_topics)))

    # retrieval_topic is unique per document (several docs share a broad
    # topic category); the intro turn anchors on the unique signal so
    # retrieval isn't structurally ambiguous between same-category docs.
    intro_topic_hint = fact_doc.get("retrieval_topic", fact_doc["topic"])

    turns = []
    turns.append({
        "turn": 0,
        "role": "user",
        "text": rng.choice(INTRO_TEMPLATES).format(entity=fact_doc["entity"]),
        "topic_hint": intro_topic_hint,
        "target_doc_id": fact_doc["doc_id"],
    })

    for i, dt in enumerate(drift_topics, start=1):
        turns.append({
            "turn": i,
            "role": "user",
            "text": DRIFT_TOPIC_TEXT[dt],
            "topic_hint": dt,
            "target_doc_id": None,
        })

    probe_turn_idx = len(turns)
    turns.append({
        "turn": probe_turn_idx,
        "role": "user",
        "text": rng.choice(PROBE_TEMPLATES),
        "topic_hint": None,
        "target_doc_id": fact_doc["doc_id"],
        "is_probe": True,
    })

    return {
        "session_id": f"sess_{fact_doc['doc_id']}_d{drift_distance}",
        "target_doc_id": fact_doc["doc_id"],
        "target_value": fact_doc["value"],
        "target_entity": fact_doc["entity"],
        "drift_distance": drift_distance,
        "turns": turns,
    }


def generate(corpus: list[dict], drift_distances: list[int], seed: int) -> list[dict]:
    rng = random.Random(seed)
    all_topics = sorted({d["topic"] for d in corpus})
    sessions = []
    for fact_doc in corpus:
        for dd in drift_distances:
            sessions.append(build_session(fact_doc, dd, all_topics, rng))
    return sessions


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", type=str, default="corpus_facts.json")
    ap.add_argument("--drift-distances", type=int, nargs="+", default=[0, 1, 3, 6])
    ap.add_argument("--seed", type=int, default=17)
    ap.add_argument("--out", type=str, default="probe_sessions.json")
    args = ap.parse_args()

    corpus = json.loads(Path(args.corpus).read_text())
    sessions = generate(corpus, args.drift_distances, args.seed)
    Path(args.out).write_text(json.dumps(sessions, indent=2))
    print(f"Wrote {len(sessions)} probe sessions "
          f"({len(corpus)} facts x {len(args.drift_distances)} drift distances) to {args.out}")
