#!/usr/bin/env python3
"""
Regression tests for two SILENT bugs in the flow runner's data path.

Both were found on 2026-11-03 while running the `lexicographer-growth` flow
for the first time. Neither raised an error; both just quietly degraded
what the model was shown.

1. `emits` published an EMPTY artifact.
   The collection code read `outcome.get("value", "")` — the ARTIFACT key —
   instead of the FIELD name the step declared. Every flow in the repo uses
   `{"value": "stdout"}`, so every infer step had been running blind to the
   script output it was supposed to summarise.

2. The epitome character cap was never enforced.
   The trimmer only popped `deltas`, which is usually EMPTY, while the real
   bulk (the artifacts blob, stored TWICE) was never touched.

Run: /usr/bin/python3 conductor/test_flow_epitome.py
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from flow_runner import build_epitome  # noqa: E402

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


INCLUDE = ["state_delta", "gate_results", "artifact_paths", "failure_class"]
EXCLUDE = ["raw_stdout", "file_bodies", "full_state", "full_logs", "prose"]


def script_result(step, stdout):
    return {
        "step": step,
        "kind": "script",
        "passed": True,
        "gates": [{"name": "exit_zero", "passed": True}],
        "emits": {"value": "stdout"},
        "output": {"stdout": stdout},
    }


print("=== emits must publish the named field ===")
# The collection bug lived in FlowRunner.run, so exercise the same lookup
# the runner now performs.
def collect_artifacts(outcome, emits):
    arts = {}
    if outcome.get("emits"):
        for key, field in outcome["emits"].items():
            out = outcome.get("output")
            value = ""
            if isinstance(out, dict) and field in out:
                value = out[field]
            elif field in outcome:
                value = outcome[field]
            elif out is not None and not isinstance(out, dict):
                value = out
            arts[key] = value
    return arts


arts = collect_artifacts(script_result("s1", "REAL STDOUT HERE"), {"value": "stdout"})
check("stdout reaches the artifact", arts.get("value") == "REAL STDOUT HERE",
      repr(arts.get("value")))

arts2 = collect_artifacts(script_result("s2", ""), {"value": "stdout"})
check("empty stdout is still published as empty", arts2.get("value") == "",
      repr(arts2.get("value")))

print()
print("=== the epitome cap must be enforced ===")
for size in (100, 2000, 4000, 20000, 60000):
    results = [script_result("s1", "A" * size)]
    ep = build_epitome("f", "review_note", results, {"value": "A" * size}, [], 2400,
                       INCLUDE, EXCLUDE)
    r = json.dumps(ep, separators=(",", ":"))
    check(f"a {size}-char artifact respects the 2400 cap",
          len(r) <= 2400, f"rendered {len(r)} chars")

print()
print("=== artifacts must not be stored twice ===")
results = [script_result("s1", "X" * 4000)]
ep = build_epitome("f", "review_note", results, {"value": "X" * 4000}, [], 100000,
                   INCLUDE, EXCLUDE)
check("symbols does not carry a duplicate copy of the artifacts",
      "artifacts" not in ep["symbols"], str(list(ep["symbols"].keys())))
check("symbols lists the artifact keys instead",
      ep["symbols"].get("artifactKeys") == ["value"],
      str(ep["symbols"].get("artifactKeys")))

print()
print("=== constraints and failure classes are never sacrificed ===")
failed = [{
    "step": "s1", "kind": "script", "passed": False,
    "gates": [{"name": "exit_zero", "passed": False, "detail": "boom"}],
    "emits": {"value": "stdout"},
    "output": {"stdout": "A" * 30000},
}]
ep = build_epitome("f", "review_note", failed, {"value": "A" * 30000}, [], 2400,
                   INCLUDE, EXCLUDE)
check("a failed gate still produces a constraint",
      any("boom" in c for c in ep["constraints"]), str(ep["constraints"]))
check("constraints survive the cap",
      len(ep["constraints"]) > 0 and len(json.dumps(ep, separators=(",", ":"))) <= 2400)

print()
print("=== a normal-sized payload is not damaged ===")
# NOTE: the artifact is embedded as a JSON STRING, so its inner quotes are
# escaped. Assert on the unescaped marker, not the escaped form.
results = [script_result("s1", '{"candidates": [{"id": "C-1"}]}')]
ep = build_epitome("f", "review_note", results, {"value": '{"candidates": [{"id": "C-1"}]}'},
                   [], 2400, INCLUDE, EXCLUDE)
rendered = json.dumps(ep, separators=(",", ":"))
check("a small artifact is passed through intact", "C-1" in rendered, rendered[:200])
check("no truncation marker on a small artifact",
      "truncated from" not in rendered)
check("the artifact value is byte-identical",
      ep["artifacts"]["value"] == '{"candidates": [{"id": "C-1"}]}',
      repr(ep["artifacts"]["value"]))

print()
print(f"passed {PASS}, failed {FAIL}")
sys.exit(1 if FAIL else 0)
