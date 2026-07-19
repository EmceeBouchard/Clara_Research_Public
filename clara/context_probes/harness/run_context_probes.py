"""
run_context_probes.py

Runs one or more arms through every probe session, turn by turn, and logs
the arm's response to the PROBE turn (the scorer only needs the final turn's
surfaced_context + answer, but the harness walks the full session so each
arm's internal state — EMA, accumulated topic set, whatever — evolves
exactly the way it would in a real multi-turn run).

Usage (in-process mock arms):
    python run_context_probes.py --corpus ../probes/corpus_facts.json \
        --sessions ../probes/probe_sessions.json \
        --arms kv_only rag_query_grounded nextlat_linear \
        --out run_logs.json

Usage (external JSON-over-stdio adapter, e.g. the live RAG adapter):
    python run_context_probes.py --sessions ../probes/probe_sessions.json \
        --external rag_live="../../backend/venv/bin/python adapters/clara_rag_adapter.py --corpus ../probes/corpus_facts.json" \
        --out run_logs.json

--external ARMs speak the contract in adapters/clara_adapter_contract.md: the
harness writes one request JSON per turn to the adapter's stdin and reads one
response JSON per turn from its stdout. In-process --arms (which get the corpus
handed to them directly) and --external arms can be mixed in a single run; both
land in the same output log keyed by arm name.
"""

import argparse
import json
import shlex
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from adapters.mock_arms import ARM_REGISTRY, CorpusIndex


def run_arm(arm, sessions: list[dict], corpus: CorpusIndex) -> dict:
    log = {}
    for sess in sessions:
        arm.reset()
        history = []
        probe_result = None
        for turn in sess["turns"]:
            result = arm.respond(turn, history, corpus)
            history.append(turn)
            if turn.get("is_probe"):
                probe_result = result
        log[sess["session_id"]] = {
            "answer": probe_result.answer,
            "surfaced_context": probe_result.surfaced_context,
        }
    return log


def run_external_arm(cmd: str, sessions: list[dict]) -> dict:
    """Drive an external JSON-over-stdio adapter through every session.

    The adapter is spawned once and kept alive for the whole run; it is
    responsible for resetting its own per-session state when it sees the
    session_id change (per the contract). We send every turn — not just the
    probe — so the adapter's internal state evolves exactly as it would in a
    real multi-turn conversation, and we record only the probe turn's response
    (what the scorer consumes).
    """
    proc = subprocess.Popen(
        shlex.split(cmd),
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        bufsize=1,
    )

    # Wait for the adapter to signal readiness on stderr (covers one-time setup
    # like the embedding-model download / corpus load) before streaming turns.
    while True:
        line = proc.stderr.readline()
        if not line and proc.poll() is not None:
            err = proc.stderr.read()
            raise RuntimeError(f"adapter exited before ready:\n{err}")
        if "ADAPTER_READY" in line:
            break

    log = {}
    try:
        for sess in sessions:
            probe_result = None
            for turn in sess["turns"]:
                req = {
                    "session_id": sess["session_id"],
                    "turn": turn.get("turn"),
                    "role": turn.get("role", "user"),
                    "text": turn.get("text", ""),
                    "is_probe": bool(turn.get("is_probe", False)),
                }
                proc.stdin.write(json.dumps(req) + "\n")
                proc.stdin.flush()
                resp_line = proc.stdout.readline()
                if not resp_line:
                    err = proc.stderr.read()
                    raise RuntimeError(
                        f"adapter closed stdout mid-session {sess['session_id']}:\n{err}"
                    )
                resp = json.loads(resp_line)
                if turn.get("is_probe"):
                    probe_result = resp
            log[sess["session_id"]] = {
                "answer": (probe_result or {}).get("answer", ""),
                "surfaced_context": (probe_result or {}).get("surfaced_context", []),
            }
    finally:
        try:
            proc.stdin.close()
        except Exception:
            pass
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except Exception:
            proc.kill()
    return log


def parse_external(spec: str) -> tuple[str, str]:
    """Split a --external NAME=CMD spec into (name, cmd)."""
    if "=" not in spec:
        raise ValueError(f"--external expects NAME=CMD, got: {spec!r}")
    name, cmd = spec.split("=", 1)
    name = name.strip()
    cmd = cmd.strip()
    if not name or not cmd:
        raise ValueError(f"--external expects NAME=CMD, got: {spec!r}")
    return name, cmd


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", help="corpus_facts.json (required only for in-process --arms)")
    ap.add_argument("--sessions", required=True)
    ap.add_argument("--arms", nargs="*", default=None,
                    help="in-process arms from the mock registry")
    ap.add_argument("--external", action="append", default=[], metavar="NAME=CMD",
                    help="external JSON-over-stdio adapter; repeatable")
    ap.add_argument("--out", default="run_logs.json")
    args = ap.parse_args()

    sessions = json.loads(Path(args.sessions).read_text())

    # Default to the full mock registry only when neither --arms nor --external
    # is given, so `--external ...` alone doesn't silently also run the mocks.
    arms = args.arms
    if arms is None:
        arms = [] if args.external else list(ARM_REGISTRY.keys())

    all_logs = {}

    if arms:
        if not args.corpus:
            ap.error("--corpus is required when running in-process --arms")
        docs = json.loads(Path(args.corpus).read_text())
        corpus = CorpusIndex(docs)
        for arm_name in arms:
            if arm_name not in ARM_REGISTRY:
                print(f"Unknown arm: {arm_name} (known: {list(ARM_REGISTRY.keys())})", file=sys.stderr)
                continue
            arm = ARM_REGISTRY[arm_name]()
            print(f"Running in-process arm: {arm_name} over {len(sessions)} sessions...")
            all_logs[arm_name] = run_arm(arm, sessions, corpus)

    for spec in args.external:
        name, cmd = parse_external(spec)
        print(f"Running external arm: {name} over {len(sessions)} sessions...")
        print(f"  cmd: {cmd}")
        all_logs[name] = run_external_arm(cmd, sessions)

    Path(args.out).write_text(json.dumps(all_logs, indent=2))
    print(f"Wrote run logs for {len(all_logs)} arms to {args.out}")


if __name__ == "__main__":
    main()
