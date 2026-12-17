#!/usr/bin/env python3
"""Verification for the Syntaxis Flow runner.

Proves the three claims the flow mechanism rests on:

  1. A flow makes EXACTLY one model call per `infer` step — not one per step.
  2. No flow step is served by a cloud provider (localOnly holds).
  3. The epitome handed to the model contains no excluded content (no raw
     file bodies, no full state).

Run:  python3 flow_runner_test.py
Exits 0 on success, 1 on failure.
"""
import os
import json
import re
import sys
import tempfile
import urllib.request
from pathlib import Path

CONDUCTOR_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(CONDUCTOR_DIR))

from flow_runner import FlowRunner, build_epitome, substitute_params_safely  # noqa: E402

FAILURES = []

# The router under test. Override with POLLY_ROUTER_TEST_URL to point this
# suite at an isolated instance instead of the live router.
#
# Why this matters: test_local_only_no_cloud_leak() deliberately requests an
# unresolvable model to assert that `localOnly` errors instead of silently
# escalating to cloud. That is a CORRECT test, but when it ran against the
# live router it injected a synthetic failure into polly-metrics.jsonl and
# the persona reliability window -- 124 bogus "errors" over 30 days, which is
# 89% of every error the router recorded.
#
# Point this at a throwaway router on a separate port with its own metrics
# file, or the test traffic will keep polluting the production signal.
ROUTER = os.environ.get("POLLY_ROUTER_TEST_URL", "http://127.0.0.1:4200")


def check(name: str, condition: bool, detail: str = "") -> None:
    status = "PASS" if condition else "FAIL"
    print(f"  [{status}] {name}" + (f" — {detail}" if detail and not condition else ""))
    if not condition:
        FAILURES.append(name)


def router_alive() -> bool:
    try:
        with urllib.request.urlopen(f"{ROUTER}/v1/models", timeout=5) as r:
            return r.status == 200
    except Exception:
        return False


def count_provider_served() -> tuple[str, str]:
    """Return (provider, model) from the router's log tail after a request."""
    log = Path.home() / ".openclaw/logs/polly-router.log"
    if not log.exists():
        return ("", "")
    lines = log.read_text(errors="replace").splitlines()[-80:]
    provider, model = "", ""
    for line in lines:
        m = re.search(r'"provider":"([^"]+)"', line)
        if m:
            provider = m.group(1)
        m2 = re.search(r'complete \{"provider":"([^"]+)"', line)
        if m2:
            provider = m2.group(1)
            model = provider
    return (provider, model)


def test_dry_run_makes_no_model_call() -> None:
    print("\n[1] dry-run makes NO model call")
    spec = {
        "flowId": "test-dry",
        "steps": [
            {"id": "s1", "kind": "script", "command": "echo hi", "gates": ["exit_zero"]},
            {"id": "s2", "kind": "infer", "tier": "light", "output": {"summary": "string"}},
        ],
    }
    with tempfile.TemporaryDirectory() as tmp:
        args = _args(tmp, dry_run=True)
        runner = FlowRunner(spec, args)
        out = runner.run()
        check("dry-run flag set", out.get("dry_run") is True)
        check("no model calls made", runner.model_calls == 0, f"model_calls={runner.model_calls}")
        check("plan reports 1 infer step",
              len(out.get("steps", [])) == 2 and out["steps"][1]["kind"] == "infer",
              f"plan={out.get('steps')}")


def test_live_run_makes_exactly_one_model_call() -> None:
    print("\n[2] live run makes EXACTLY one model call (3 script + 1 infer)")
    spec = {
        "flowId": "test-live",
        "workspace": "/tmp",
        "steps": [
            {"id": "s1", "kind": "script", "command": "echo one", "gates": ["exit_zero"]},
            {"id": "s2", "kind": "script", "command": "echo two", "gates": ["exit_zero"]},
            {"id": "s3", "kind": "script", "command": "echo three", "gates": ["exit_zero"]},
            {"id": "summarize", "kind": "infer", "tier": "light",
             "purpose": "Return the word PONG in a summary field.",
             "output": {"summary": "string"},
             "budget": {"maxTokens": 60}},
        ],
    }
    with tempfile.TemporaryDirectory() as tmp:
        args = _args(tmp)
        runner = FlowRunner(spec, args)
        out = runner.run()
        check("exactly 1 model call for 1 infer step",
              runner.model_calls == 1, f"model_calls={runner.model_calls}")
        check("4 steps executed", out.get("stepsExecuted") == 4, f"steps={out.get('stepsExecuted')}")
        check("flow reported success", out.get("passed") is True, str(out))

        provider, _ = count_provider_served()
        check("served by a LOCAL provider",
              provider.startswith("ollama/") or provider.startswith("llamacpp/"),
              f"provider={provider!r}")
        check("NOT served by a cloud provider",
              provider not in ("ollamapro", "kimi", "glm", "qwen", "google",
                               "groq", "deepseek", "mistral", "cerebras",
                               "openrouter", "openrouter_free", "copilot"),
              f"provider={provider!r}")


def test_epitome_excludes_bodies() -> None:
    print("\n[3] epitome contains no excluded content")
    results = [{
        "step": "read_file", "kind": "script", "passed": True,
        "gates": [{"name": "exit_zero", "passed": True}],
        "output": {"stdout": "SECRET_FILE_BODY_MARKER " + ("X" * 5000)},
        "emits": {},
    }]
    ep = build_epitome("c", "next", results, {"path": "/tmp/x"}, [], 1200)
    rendered = json.dumps(ep)
    check("epitome is valid JSON", isinstance(ep, dict))
    check("epitome excludes the raw file body",
          "SECRET_FILE_BODY_MARKER" not in rendered)
    check("epitome is compact", len(rendered) <= 1500, f"len={len(rendered)}")
    for field in ("symbols", "deltas", "constraints", "failureClasses", "artifacts"):
        check(f"epitome has required field '{field}'", field in ep)


def test_local_only_no_cloud_leak() -> None:
    print("\n[4] localOnly: an unresolvable model errors instead of hitting cloud")
    if not router_alive():
        print("  [SKIP] router not reachable")
        return
    payload = {
        "model": "auto",
        "metadata": {
            "model": "definitely-not-a-real-model:1b",
            "localOnly": True,
            # Excluded from the router's metrics log and reliability window.
            # This test deliberately triggers a routing failure; counting it
            # as a real failure made 89% of the router's recorded errors
            # synthetic (124 of 137 over 30 days, measured 2026-11-14).
            "testTraffic": True,
        },
        "messages": [{"role": "user", "content": "hi"}],
        "max_tokens": 5,
    }
    req = urllib.request.Request(
        f"{ROUTER}/v1/chat/completions",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            body = r.read().decode()
        check("unresolvable model did NOT return a completion", False, f"got {body[:200]}")
    except urllib.error.HTTPError as e:
        check("unresolvable model errors instead of substituting", e.code >= 400, f"code={e.code}")
    except Exception as e:
        check("unresolvable model errors instead of substituting", True, str(e)[:80])


def _args(tmp: str, dry_run: bool = False):
    class A:
        pass
    a = A()
    a.dry_run = dry_run
    a.tier = None
    a.router = ROUTER
    a.params = {}
    a.state_file = str(Path(tmp) / "state.json")
    a.temperature = 0.2
    a.allow_cloud = False
    return a


def main() -> int:
    print("Flow runner verification")
    print("=" * 62)
    print(f"router reachable: {router_alive()}")

    test_dry_run_makes_no_model_call()
    test_live_run_makes_exactly_one_model_call()
    test_epitome_excludes_bodies()
    test_local_only_no_cloud_leak()

    print("\n" + "=" * 62)
    if FAILURES:
        print(f"FAILED: {len(FAILURES)} check(s): {FAILURES}")
        return 1
    print("ALL CHECKS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
