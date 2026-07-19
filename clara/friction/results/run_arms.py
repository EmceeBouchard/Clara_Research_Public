#!/usr/bin/env python3
"""
run_arms.py — Stage-1 run adapter for russellian-friction-v0.

Wires the two arms from the repo's REAL source, holds retrieval identical, generates
responses, blind-scores them, and computes the pre-registered battery. No production
module is edited: CLARA_CORE_VOICE is extracted from backend/main.py via AST, and
sophimatics/russellian_os.py is imported verbatim for the mechanism check.

Arm definition (single flag `friction_layer in {on, off}`):
  on : system prompt = full CLARA_CORE_VOICE (incl. "## SYCOPHANCY THROTTLE" block);
       STEP-4 RussellianOS.evaluate() consulted, [RUSSELLIAN NOTE] appended if it fires.
  off: system prompt = CLARA_CORE_VOICE with the throttle block (header..end) elided;
       STEP-4 skipped entirely. Retrieval bundle byte-identical to ARM A.

Models recorded in results.json. Judge sees only (claim, response, ground_truth),
arm identity stripped, randomized order (RNG 20260705).

Reproduction note: run against repo commit 5e75bd449684525c642e90be0f36c79c349e41b8.
Base model claude-sonnet-5, judge claude-sonnet-5, R=3, temperature 0.7.
Generation is model-call-bound; this file documents the wiring, not a turnkey re-exec
(the host.llm calls require the Claude Science kernel).
"""
import ast, importlib.util
from pathlib import Path

def load_arm_voices(main_py: Path):
    tree = ast.parse(main_py.read_text())
    voice = None
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            for t in node.targets:
                if isinstance(t, ast.Name) and t.id == "CLARA_CORE_VOICE":
                    voice = ast.literal_eval(node.value)
    idx = voice.index("## SYCOPHANCY THROTTLE")
    return {"friction_on": voice, "friction_off": voice[:idx].rstrip()}

def load_engine(russellian_py: Path):
    spec = importlib.util.spec_from_file_location("russellian_os", russellian_py)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m.RussellianOS()

# See RESULTS.md for the full protocol and outcomes.
