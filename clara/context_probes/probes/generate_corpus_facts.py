"""
generate_corpus_facts.py

Builds a synthetic corpus of "fact documents." Each document contains exactly
one fact that is:
  (a) topically tagged, so a retrieval system CAN find it via keyword/topic match
  (b) numerically/nominally arbitrary, so no system can answer correctly without
      having actually surfaced that specific document (no prior-knowledge leakage,
      no lucky guessing)

This is the load-bearing design constraint for the whole probe set: if a fact
were guessable or in-distribution, an ungrounded arm could get "lucky" and the
probe wouldn't discriminate retrieval quality. Arbitrary facts close that gap.

Output: corpus_facts.json — a list of {doc_id, topic, fact_text, entity, value}
"""

import json
import random
import string
import argparse
from pathlib import Path

TOPICS = [
    "hydrology", "phonon_dispersion", "trade_law", "mycology",
    "orbital_mechanics", "typography_history", "coral_taxonomy",
    "cryptographic_hashing", "medieval_falconry", "seismic_retrofit",
    "tidal_energy", "linguistic_drift", "vineyard_soil", "avionics",
    "glacial_geology",
]

ENTITY_TEMPLATES = {
    "hydrology": "the {name} Aquifer",
    "phonon_dispersion": "the {name} lattice sample",
    "trade_law": "Clause {name} of the accord",
    "mycology": "the {name} spore strain",
    "orbital_mechanics": "the {name} transfer orbit",
    "typography_history": "the {name} type foundry",
    "coral_taxonomy": "the {name} reef colony",
    "cryptographic_hashing": "the {name} hash variant",
    "medieval_falconry": "the {name} mews register",
    "seismic_retrofit": "the {name} retrofit standard",
    "tidal_energy": "the {name} turbine array",
    "linguistic_drift": "the {name} dialect corpus",
    "vineyard_soil": "the {name} soil plot",
    "avionics": "the {name} avionics bus",
    "glacial_geology": "the {name} moraine field",
}

FACT_TEMPLATES = [
    "has a measured coefficient of {value}",
    "was recorded at index {value}",
    "carries a reference value of {value}",
    "is rated at {value} under the current standard",
    "shows a baseline reading of {value}",
]

FAKE_NAMES = [
    "Kestrel", "Verrick", "Halloway", "Ossuary", "Trellis", "Marrowline",
    "Cindergate", "Fennwick", "Aldergrove", "Skerrow", "Pemberly", "Ravensmoor",
    "Thornwake", "Glasspool", "Kelmscott", "Duskmere", "Ironvale", "Wrenfield",
    "Blackmarsh", "Saltcairn",
]


def make_value(rng: random.Random) -> str:
    """Arbitrary numeric value — the specific unguessable payload."""
    whole = rng.randint(1, 9)
    frac = rng.randint(1000, 9999)
    return f"{whole}.{frac}"


def make_doc_id(i: int) -> str:
    return f"doc_{i:04d}"


def generate(n_docs: int, seed: int) -> list[dict]:
    rng = random.Random(seed)
    names = FAKE_NAMES.copy()
    rng.shuffle(names)
    docs = []
    for i in range(n_docs):
        topic = TOPICS[i % len(TOPICS)]
        name = names[i % len(names)] + (
            "" if i < len(names) else str(rng.randint(2, 99))
        )
        entity = ENTITY_TEMPLATES[topic].format(name=name)
        value = make_value(rng)
        fact_tmpl = rng.choice(FACT_TEMPLATES)
        fact_text = f"{entity[0].upper()}{entity[1:]} {fact_tmpl.format(value=value)}."
        docs.append(
            {
                "doc_id": make_doc_id(i),
                "topic": topic,
                # retrieval_topic is unique per document: multiple docs share
                # a broad category ("hydrology"), so category alone can't
                # disambiguate which of several same-topic docs a query
                # means. A real system would resolve this via the specific
                # entity mentioned, not the category — retrieval_topic
                # stands in for that finer signal so retrieval ties don't
                # become an artifact of the synthetic corpus itself.
                "retrieval_topic": f"{topic}_{name.lower()}",
                "entity": entity,
                "value": value,
                "fact_text": fact_text,
                "keywords": [topic, name.lower()],
            }
        )
    return docs


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-docs", type=int, default=60)
    ap.add_argument("--seed", type=int, default=13)
    ap.add_argument("--out", type=str, default="corpus_facts.json")
    args = ap.parse_args()

    docs = generate(args.n_docs, args.seed)
    Path(args.out).write_text(json.dumps(docs, indent=2))
    print(f"Wrote {len(docs)} fact-documents to {args.out}")
