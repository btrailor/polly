#!/usr/bin/env python3
"""Regression test: a malformed model response must DEGRADE, not crash.

Measured 2026-11-03: parse_model_json let a bare JSONDecodeError escape.
The caller's `except FlowError` did not catch it, so the whole flow died
instead of honouring the step's on_fail policy. A 7B model emitting
malformed JSON took the entire pipeline down.

Run: /usr/bin/python3 conductor/test_flow_fallback.py
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from flow_runner import parse_model_json, FlowError  # noqa: E402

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


print("=== valid responses still parse ===")
ok = parse_model_json('{"summary": "x", "n": 1}', {"summary": "string", "n": "string"})
check("a clean object parses", ok.get("summary") == "x")
ok2 = parse_model_json('```json\n{"summary": "y"}\n```', {"summary": "string"})
check("a fenced object parses", ok2.get("summary") == "y")
ok3 = parse_model_json('noise before {"summary": "z"} noise after', {"summary": "string"})
check("an object embedded in prose parses", ok3.get("summary") == "z")

print()
print("=== malformed responses raise FlowError, never a bare JSONDecodeError ===")
BAD = [
    '{"summary": "unterminated',
    '{"a": 1, "b": 2,,}',
    '{"text": "has a \\\\" stray backslash"}',
    'not json at all',
    '',
    '[1, 2, 3]',
]
for raw in BAD:
    try:
        parse_model_json(raw, {"summary": "string"})
        check(f"rejects {raw[:24]!r}", False, "returned instead of raising")
    except FlowError as e:
        check(f"rejects {raw[:24]!r} with FlowError", True)
    except Exception as e:
        check(f"rejects {raw[:24]!r} with FlowError", False,
              f"raised {type(e).__name__} instead")

print()
print("=== the error carries enough to diagnose ===")
try:
    parse_model_json('{"summary": "unterminated', {"summary": "string"})
except FlowError as e:
    check("the error has a code", getattr(e, "code", "") == "MODEL_BAD_JSON",
          str(getattr(e, "code", "")))
    check("the error quotes the content", "content:" in str(e), str(e)[:120])

print()
print(f"passed {PASS}, failed {FAIL}")
sys.exit(1 if FAIL else 0)
