#!/usr/bin/env python3
"""
Regression tests for step-to-step references in flow specs.

Measured 2026-11-03: `${steps.<id>.<field>}` was resolved at PLAN time,
before any step had run, so it always yielded the empty string. The
mechanism looked like it worked (the template matched, the field name was
parsed) and simply produced nothing.

The fix resolves params at EXECUTION time instead, and renders a list/dict
as JSON rather than a Python repr so a shell consumer can read it.

Run: /usr/bin/python3 conductor/test_flow_step_refs.py
"""
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from flow_runner import FlowRunner  # noqa: E402

PASS = 0
FAIL = 0


def check(name, condition, detail=""):
    global PASS, FAIL
    if condition:
        PASS += 1
        print(f"  [PASS] {name}")
    else:
        FAIL += 1
        print(f"  [FAIL] {name}{(' — ' + detail) if detail else ''}")


class Args:
    dry_run = False
    tier = None
    router = "http://127.0.0.1:4200"
    params = {}
    temperature = 0.2
    allow_cloud = False
    state_file = None


def two_step(spec_params, producer_cmd="/bin/echo HELLO_FROM_PRODUCER"):
    spec = {
        "syntaxisVersion": "3.1.0-draft",
        "description": "probe",
        "domain": None,
        "workspace": tempfile.mkdtemp(),
        "defaultTier": "light",
        "steps": [
            {"id": "producer", "kind": "script", "description": "produce",
             "command": producer_cmd, "params": {}, "gates": ["exit_zero"],
             "timeout": 30, "on_fail": "warn", "emits": {"value": "stdout"}},
            {"id": "consumer", "kind": "script", "description": "consume",
             "command": "/bin/echo GOT=[${SYNTAXIS_PARAM_SEEN}]",
             "params": spec_params, "gates": ["exit_zero"], "timeout": 30,
             "on_fail": "warn"},
        ],
        "epitome": {"maxChars": 1200},
        "flowId": "step-ref-probe",
    }
    r = FlowRunner(spec, Args())
    r.run()
    return r.step_outputs.get("consumer", {}).get("stdout", ""), r


print("=== a step can read an earlier step's output ===")
out, _ = two_step({"seen": "${steps.producer.stdout}"})
check("the consumer received the producer's stdout",
      "HELLO_FROM_PRODUCER" in out, repr(out))

print()
print("=== plan() must not consume the template ===")
spec_params = {"seen": "${steps.producer.stdout}"}
spec = {
    "syntaxisVersion": "3.1.0-draft", "description": "probe", "domain": None,
    "workspace": tempfile.mkdtemp(), "defaultTier": "light",
    "steps": [
        {"id": "producer", "kind": "script", "description": "p",
         "command": "/bin/echo X", "params": {}, "gates": ["exit_zero"],
         "timeout": 30, "on_fail": "warn"},
        {"id": "consumer", "kind": "script", "description": "c",
         "command": "/bin/echo X", "params": spec_params, "gates": ["exit_zero"],
         "timeout": 30, "on_fail": "warn"},
    ],
    "epitome": {"maxChars": 1200}, "flowId": "plan-probe",
}
runner = FlowRunner(spec, Args())
plan = runner.plan()
check("the plan keeps the raw template",
      plan[1]["params"] == spec_params, str(plan[1]["params"]))

print()
print("=== a list field renders as JSON, not a python repr ===")
runner.step_outputs["review_note"] = {"worthWatching": ["C-1", "C-2"]}
val = runner._resolve_value("${steps.review_note.worthWatching}")
check("a list field renders as JSON",
      val == '["C-1","C-2"]', repr(val))
check("the python repr form is gone",
      "['" not in str(val), repr(val))

runner.step_outputs["review_note"] = {"summary": "a summary"}
val2 = runner._resolve_value("${steps.review_note.summary}")
check("a string field is unchanged", val2 == "a summary", repr(val2))

print()
print("=== an unknown reference is empty, not an error ===")
runner.step_outputs.clear()
val3 = runner._resolve_value("${steps.nope.stdout}")
check("an unknown step yields empty", val3 == "", repr(val3))

print()
print(f"passed {PASS}, failed {FAIL}")
sys.exit(1 if FAIL else 0)
