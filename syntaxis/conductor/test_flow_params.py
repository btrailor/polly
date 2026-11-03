#!/usr/bin/env python3
"""Regression tests for flow parameter resolution.

Defect (found 2026-10-29): flow parameters never reached the scripts.

Three compounding bugs, all in the live flow 'story-idea-world-domain':

  1. `run_script()` used the RAW spec params instead of
     `resolve_params()`. A step whose param is "${params.slug}" therefore
     passed the literal string "${params.slug}" onward, never the value
     given on the command line.

  2. The flow specs declared their params as EMPTY LITERALS (""), not
     "${params.x}" references, so even a correct resolver had nothing to
     bind. `resolve_params()` already supported the "${params.x}" form --
     it was simply never used.

  3. `substitute_params_safely()` did not recognize the EMITTED placeholder
     form "${SYNTAXIS_PARAM_X}" that the flow specs used in their command
     templates. Those placeholders passed through to the shell, which
     expanded them to empty strings.

Net effect: `list_world_domains` "passed" while silently listing the
DEFAULT project (empty --project), and `build_world_domain` then failed
with "Error: --domain <name>, --all, or --list-domains required" because
--domain had been expanded to empty.

The flow promoted as the D16 demonstration was never actually
demonstrating D16.

These tests pin all three fixes.
"""
import json
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from conductor import substitute_params_safely  # noqa: E402

FAILURES: list[str] = []


def check(name: str, condition: bool, detail: str = "") -> None:
    status = "PASS" if condition else "FAIL"
    print(f"  [{status}] {name}" + (f" — {detail}" if detail and not condition else ""))
    if not condition:
        FAILURES.append(name)


def test_legacy_placeholder_form() -> None:
    print("\n[1] substitute_params_safely recognizes ${SYNTAXIS_PARAM_X}")
    template = (
        'python3 worldbuild.py --project "${SYNTAXIS_PARAM_SLUG}" '
        '--domain "${SYNTAXIS_PARAM_DOMAIN}" --model "${SYNTAXIS_PARAM_MODEL}"'
    )
    command, env = substitute_params_safely(
        template, {"slug": "Underlight", "domain": "geography", "model": "qwen2.5:7b"}
    )
    check("env carries the values", env.get("SYNTAXIS_PARAM_SLUG") == "Underlight",
          f"env={env}")
    check("env carries the domain", env.get("SYNTAXIS_PARAM_DOMAIN") == "geography",
          f"env={env}")
    check("the command keeps a shell variable reference",
          "${SYNTAXIS_PARAM_SLUG}" in command, command)
    check("no raw value is interpolated into the command",
          "Underlight" not in command, command)


def test_unknown_placeholder_is_left_alone() -> None:
    print("\n[2] an unknown ${SYNTAXIS_PARAM_X} is left untouched")
    template = 'echo "${SYNTAXIS_PARAM_NOT_A_REAL_PARAM}"'
    command, env = substitute_params_safely(template, {"slug": "x"})
    check("unknown placeholder is preserved",
          "${SYNTAXIS_PARAM_NOT_A_REAL_PARAM}" in command, command)
    check("unknown placeholder sets no env var",
          "SYNTAXIS_PARAM_NOT_A_REAL_PARAM" not in env, f"env={env}")


def test_d10_still_holds() -> None:
    print("\n[3] the D10 guarantee survives the legacy-form support")
    payload = "$(touch /tmp/d10_marker_$$)"
    template = 'echo "{{value}}"'
    command, env = substitute_params_safely(template, {"value": payload})
    check("the value goes through the environment, not the command",
          payload not in command, command)
    check("the env var carries the literal value",
          env.get("SYNTAXIS_PARAM_VALUE") == payload, f"env={env}")


def test_run_script_uses_resolved_params() -> None:
    print("\n[4] run_script resolves params instead of using the raw spec")
    import flow_runner

    spec = {
        "flowId": "param-test",
        "workspace": str(Path(tempfile.gettempdir())),
        "steps": [{
            "id": "echo",
            "kind": "script",
            "command": 'printf "%s" "{{slug}}"',
            "params": {"slug": "${params.slug}"},
            "gates": ["exit_zero"],
            "timeout": 30,
            "emits": {"value": "stdout"},
        }],
    }

    class Args:
        params = {"slug": "Underlight"}
        tier = None
        dry_run = False
        router = None
        state_file = None
        temperature = 0.2
        allow_cloud = False
        model = None

    runner = flow_runner.FlowRunner(spec, Args())
    step = dict(spec["steps"][0])
    result = runner.run_script(step)

    check("the step exits zero", result["exit_code"] == 0,
          f"exit={result['exit_code']} stderr={result.get('failure_detail')}")
    check("the resolved value reached the script",
          result["output"]["stdout"] == "Underlight",
          f"stdout={result['output']['stdout']!r}")


def test_live_flows_bind_params_to_cli() -> None:
    print("\n[5] live flow specs bind their params to CLI references")
    flows_root = Path(__file__).resolve().parent / "flows"
    spec_paths = sorted(flows_root.glob("live/*.flow.json")) + \
                  sorted(flows_root.glob("staging/*.flow.json"))
    for spec_path in spec_paths:
        spec = json.loads(spec_path.read_text())
        for st in spec.get("steps", []):
            params = st.get("params") or {}
            for key, value in params.items():
                if value == "":
                    check(f"{spec_path.name}/{st.get('id')}/{key} is not an empty literal",
                          False, "an empty literal never binds to a CLI param")
                elif isinstance(value, str) and not value.startswith("${params.") \
                        and key in ("slug", "domain", "scene", "title"):
                    # A literal is allowed only if it is a real default, and
                    # the reference form is what the runner resolves.
                    check(f"{spec_path.name}/{st.get('id')}/{key} resolves",
                          value.startswith("${params."), f"value={value!r}")


def main() -> int:
    print("Flow parameter resolution regression test")
    print("=" * 62)

    test_legacy_placeholder_form()
    test_unknown_placeholder_is_left_alone()
    test_d10_still_holds()
    test_run_script_uses_resolved_params()
    test_live_flows_bind_params_to_cli()

    print("\n" + "=" * 62)
    if FAILURES:
        print(f"FAILED: {len(FAILURES)} check(s): {FAILURES}")
        return 1
    print("ALL CHECKS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
