#!/usr/bin/env python3
"""D10 regression test: conductor param substitution must not be shell-executable.

Defect proven on 2026-10-28: ActionExecutor.execute() substituted params into
the command template with a naive str.replace() and ran the result through the
shell. A param value of `$(touch <marker>)` was EXECUTED.

The story-idea domain's mktemp/--idea-file mitigation did NOT close it: the
substitution happened before the temp file was written and the payload sat
inside a double-quoted string.

The fix passes values through the subprocess environment and substitutes a
shell variable reference, so the value is expanded after parsing and can never
be interpreted as syntax.

Run:  python3 test_d10_injection.py
Exits 0 on success, 1 on failure.
"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

CONDUCTOR_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(CONDUCTOR_DIR))

from conductor import ActionExecutor, substitute_params_safely  # noqa: E402

FAILURES = []


def check(name: str, condition: bool, detail: str = "") -> None:
    status = "PASS" if condition else "FAIL"
    print(f"  [{status}] {name}" + (f" — {detail}" if detail and not condition else ""))
    if not condition:
        FAILURES.append(name)


def test_marker_not_created(payload: str, template: str, label: str) -> None:
    """A payload attempting command substitution must not create its marker."""
    with tempfile.TemporaryDirectory() as tmp:
        marker = Path(tmp) / "marker"
        tmpl = template.replace("MARKER", str(marker))
        params = {"param": payload.replace("MARKER", str(marker))}

        command, env_overrides = substitute_params_safely(tmpl, params)
        full_env = os.environ.copy()
        full_env.update(env_overrides)

        proc = subprocess.run(
            command, shell=True, capture_output=True, text=True, env=full_env, timeout=30
        )
        check(
            f"{label}: marker NOT created",
            not marker.exists(),
            f"command={command!r} marker={marker}",
        )
        check(
            f"{label}: no shell error",
            proc.returncode == 0,
            f"rc={proc.returncode} stderr={proc.stderr[:200]!r}",
        )


def test_value_delivered_literally() -> None:
    """The value must arrive intact, not be mangled by the shell."""
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "out.txt"
        # Unquoted slot -> the helper adds the quotes itself.
        tmpl = f'printf %s {{{{param}}}} > {out}'
        command, env_overrides = substitute_params_safely(tmpl, {"param": "hello world"})
        full_env = os.environ.copy()
        full_env.update(env_overrides)
        subprocess.run(command, shell=True, capture_output=True, text=True, env=full_env, timeout=30)
        check(
            "unquoted placeholder delivers value as ONE argument",
            out.exists() and out.read_text() == "hello world",
            f"got={out.read_text()!r}" if out.exists() else "no output file",
        )


def test_already_quoted_slot_not_double_quoted() -> None:
    """A template slot already inside double quotes must not become \"\"${VAR}\"\".

    `printf "[%s]" "{{x}}"` with value "hello world" must produce
    "[hello world]", not "[hello][world]" (word-split).
    """
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "out.txt"
        tmpl = f'printf "[%s]" "{{{{param}}}}" > {out}'
        command, env_overrides = substitute_params_safely(tmpl, {"param": "hello world"})
        full_env = os.environ.copy()
        full_env.update(env_overrides)
        subprocess.run(command, shell=True, capture_output=True, text=True, env=full_env, timeout=30)
        got = out.read_text() if out.exists() else ""
        check(
            "already-quoted slot stays one argument",
            got == "[hello world]",
            f"got={got!r} (word-split if '[hello][world]')",
        )


def test_executor_end_to_end() -> None:
    """The real ActionExecutor.execute() path must not execute a payload."""
    with tempfile.TemporaryDirectory() as tmp:
        marker = Path(tmp) / "e2e_marker"
        workspace = Path(tmp)
        executor = ActionExecutor.__new__(ActionExecutor)
        executor.workspace = workspace
        executor.timeout = 30

        action_def = {
            "id": "probe",
            "execute": f'printf "%s" "{{{{param}}}}" > {workspace}/out.txt',
            "timeout": 30,
        }
        payload = f"$(touch {marker})"
        result = executor.execute({"_action_def": action_def, "params": {"param": payload}})

        check(
            "ActionExecutor.execute: marker NOT created",
            not marker.exists(),
            f"marker={marker} stdout={result.get('stdout','')[:100]!r}",
        )
        check(
            "ActionExecutor.execute: exit code 0",
            result.get("exit_code") == 0,
            f"rc={result.get('exit_code')} stderr={result.get('stderr','')[:200]!r}",
        )
        outf = workspace / "out.txt"
        check(
            "ActionExecutor.execute: value delivered literally",
            outf.exists() and outf.read_text() == payload,
            f"got={outf.read_text()!r}" if outf.exists() else "no output file",
        )


def main() -> int:
    print("D10 regression test — conductor param substitution")
    print("=" * 60)

    print("\n[1] command substitution payload (unquoted slot)")
    test_marker_not_created(
        "$(touch MARKER)",
        'printf "%s" {{param}}',
        "unquoted slot",
    )

    print("\n[2] command substitution payload (already-quoted slot)")
    test_marker_not_created(
        "$(touch MARKER)",
        'printf "%s" "{{param}}"',
        "quoted slot",
    )

    print("\n[3] backtick payload")
    test_marker_not_created(
        "`touch MARKER`",
        'printf "%s" {{param}}',
        "backtick slot",
    )

    print("\n[4] semicolon + quote breakout payload")
    test_marker_not_created(
        'x"; touch MARKER; echo "',
        'printf "%s" "{{param}}"',
        "breakout slot",
    )

    print("\n[5] literal delivery")
    test_value_delivered_literally()
    test_already_quoted_slot_not_double_quoted()

    print("\n[6] ActionExecutor.execute end-to-end")
    test_executor_end_to_end()

    print("\n" + "=" * 60)
    if FAILURES:
        print(f"FAILED: {len(FAILURES)} check(s): {FAILURES}")
        return 1
    print("ALL CHECKS PASSED — D10 is closed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
