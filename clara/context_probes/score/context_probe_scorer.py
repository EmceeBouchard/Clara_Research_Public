"""
context_probe_scorer.py

Given probe sessions + per-arm run logs, computes three numbers per
(arm, drift_distance) bucket instead of one:

  grounding_rate                  P(target_doc_id in surfaced_context at the probe turn)
  synthesis_accuracy_given_grounded   P(answer correct | grounded)
  naive_accuracy                  P(answer correct), unconditional — what a
                                   plain "did it get the fact right" metric
                                   would report, kept around specifically so
                                   you can see how misleading it is on its own

The gap between naive_accuracy and grounding_rate is the whole diagnostic
payoff: if grounding_rate is low but naive_accuracy is high, something is
guessing right for the wrong reason (leakage, coincidence) and the probe
design needs tightening. If grounding_rate is high but
synthesis_accuracy_given_grounded is low, retrieval is fine and generation
is the problem — a different fix entirely than a retrieval-mechanism swap.
"""

import json
import re
from collections import defaultdict
from pathlib import Path


def answer_contains_value(answer: str, value: str) -> bool:
    return re.search(re.escape(value), answer) is not None


def score_run(sessions: list[dict], run_log: dict[str, dict]) -> dict:
    """
    run_log: { session_id: {"answer": str, "surfaced_context": [doc_id,...]} }
             (the arm's response to the PROBE turn only)
    """
    buckets = defaultdict(lambda: {
        "n": 0, "grounded": 0, "attended": 0,
        "grounded_and_correct": 0, "correct": 0,
    })

    for sess in sessions:
        sid = sess["session_id"]
        dd = sess["drift_distance"]
        if sid not in run_log:
            continue
        result = run_log[sid]
        target_doc = sess["target_doc_id"]
        target_value = sess["target_value"]
        surfaced = result.get("surfaced_context", [])

        grounded = target_doc in surfaced          # present anywhere in what was surfaced
        attended = bool(surfaced) and surfaced[0] == target_doc  # actually the top-ranked doc used for synthesis
        correct = answer_contains_value(result.get("answer", ""), target_value)

        b = buckets[dd]
        b["n"] += 1
        b["grounded"] += int(grounded)
        b["attended"] += int(attended)
        b["correct"] += int(correct)
        b["grounded_and_correct"] += int(grounded and correct)

    out = {}
    for dd, b in sorted(buckets.items()):
        n = b["n"]
        grounding_rate = b["grounded"] / n if n else 0.0
        attended_rate = b["attended"] / n if n else 0.0
        naive_accuracy = b["correct"] / n if n else 0.0
        synthesis_acc = (b["grounded_and_correct"] / b["grounded"]) if b["grounded"] else 0.0
        out[dd] = {
            "n": n,
            "grounding_rate": round(grounding_rate, 4),
            # surfaced somewhere in top-k, but NOT the doc actually used —
            # a distinct failure mode from "never retrieved at all"
            "grounded_but_not_attended_rate": round(grounding_rate - attended_rate, 4),
            "attended_rate": round(attended_rate, 4),
            "synthesis_accuracy_given_grounded": round(synthesis_acc, 4),
            "naive_accuracy": round(naive_accuracy, 4),
        }
    return out


def score_all_arms(sessions_path: str, run_logs_path: str) -> dict:
    sessions = json.loads(Path(sessions_path).read_text())
    run_logs = json.loads(Path(run_logs_path).read_text())  # {arm_name: {session_id: {...}}}
    return {arm: score_run(sessions, log) for arm, log in run_logs.items()}


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--sessions", default="probe_sessions.json")
    ap.add_argument("--run-logs", default="run_logs.json")
    ap.add_argument("--out", default="context_probe_results.json")
    args = ap.parse_args()

    results = score_all_arms(args.sessions, args.run_logs)
    Path(args.out).write_text(json.dumps(results, indent=2))
    print(json.dumps(results, indent=2))
