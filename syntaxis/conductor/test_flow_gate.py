#!/usr/bin/env python3
"""Human-gate regression test for the Syntaxis Flow runner.

A flow spec executes shell commands. Unlike an ordinary script in a repo, a
flow can run unattended -- on a schedule, or on an agent's initiative -- so
nothing executes without explicit, attributed human approval.

The approval record lives in a SEPARATE directory from the spec and is bound
to the spec's exact bytes by SHA-256:
  - an agent editing a spec does not thereby approve it;
  - an edit after approval invalidates the approval.

Run:  python3 test_flow_gate.py
Exits 0 on success, 1 on failure.
"""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

CONDUCTOR_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(CONDUCTOR_DIR))

import flow_runner  # noqa: E402
from flow_runner import FlowError, check_approval  # noqa: E402

FAILURES = []
NODE = "/opt/homebrew/bin/node"
PROMOTE = CONDUCTOR_DIR.parent / "scripts" / "promote-flow.js"


def check(name: str, condition: bool, detail: str = "") -> None:
    status = "PASS" if condition else "FAIL"
    print(f"  [{status}] {name}" + (f" — {detail}" if detail and not condition else ""))
    if not condition:
        FAILURES.append(name)


def expect_refused(path: Path, needle: str, label: str) -> None:
    """The runner must REFUSE (exit 3) and mention the expected reason."""
    proc = subprocess.run(
        [sys.executable, str(CONDUCTOR_DIR / "flow_runner.py"), "--flow", str(path)],
        capture_output=True, text=True, timeout=120,
    )
    combined = (proc.stdout + proc.stderr).lower()
    check(f"{label}: runner refuses (exit 3)", proc.returncode == 3,
          f"exit={proc.returncode} out={combined[:200]}")
    check(f"{label}: reason mentions '{needle}'", needle.lower() in combined,
          f"out={combined[:300]}")


def make_spec(directory: Path, name: str = "probe.flow.json") -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    spec = {
        "flowId": "gate-probe",
        "description": "Gate probe.",
        "steps": [
            {"id": "s1", "kind": "script", "command": "echo probe", "gates": ["exit_zero"]},
        ],
    }
    p = directory / name
    p.write_text(json.dumps(spec, indent=2))
    return p


def test_staging_spec_is_refused() -> None:
    print("\n[1] a spec OUTSIDE live/ is refused")
    with tempfile.TemporaryDirectory() as tmp:
        staging = Path(tmp) / "staging"
        spec = make_spec(staging)
        expect_refused(spec, "not in the live directory", "staging spec")


def test_live_spec_without_approval_is_refused() -> None:
    print("\n[2] a spec IN live/ with NO approval record is refused")
    with tempfile.TemporaryDirectory() as tmp:
        live = flow_runner.LIVE_DIR
        # Write into the real live dir, then clean up.
        name = "gate-probe-noapproval.flow.json"
        target = live / name
        try:
            make_spec(live, name)
            expect_refused(target, "no approval record", "live spec, no approval")
        finally:
            target.unlink(missing_ok=True)


def test_stale_approval_is_refused() -> None:
    print("\n[3] a spec edited AFTER approval is refused (stale hash)")
    with tempfile.TemporaryDirectory() as tmp:
        live = flow_runner.LIVE_DIR
        name = "gate-probe-stale.flow.json"
        target = live / name
        approval = flow_runner.APPROVALS_DIR / "gate-probe-stale.approval.json"
        try:
            make_spec(live, name)
            # Forge an approval bound to the ORIGINAL bytes...
            original = target.read_bytes()
            import hashlib
            record = {
                "flowId": "gate-probe",
                "specPath": str(target),
                "specSha256": hashlib.sha256(original).hexdigest(),
                "approvedBy": "test",
                "approvedAt": "2026-01-01T00:00:00Z",
                "note": None,
            }
            approval.write_text(json.dumps(record, indent=2))

            # ...then edit the spec. The approval must no longer match.
            spec = json.loads(original.decode())
            spec["description"] = "EDITED after approval"
            target.write_text(json.dumps(spec, indent=2))

            expect_refused(target, "does not match the current spec", "edited spec")

            # And the direct check must raise FLOW_APPROVAL_STALE.
            try:
                check_approval(target)
                check("stale approval raises FLOW_APPROVAL_STALE", False,
                      "no exception raised")
            except FlowError as e:
                check("stale approval raises FLOW_APPROVAL_STALE",
                      e.code == "FLOW_APPROVAL_STALE", f"code={e.code}")
        finally:
            target.unlink(missing_ok=True)
            approval.unlink(missing_ok=True)


def test_valid_approval_passes_the_check() -> None:
    print("\n[4] a correctly signed spec PASSES the approval check")
    with tempfile.TemporaryDirectory() as tmp:
        live = flow_runner.LIVE_DIR
        name = "gate-probe-valid.flow.json"
        target = live / name
        approval = flow_runner.APPROVALS_DIR / "gate-probe-valid.approval.json"
        try:
            make_spec(live, name)
            proc = subprocess.run(
                [NODE, str(PROMOTE), "--flow", str(target), "--approved-by", "test-suite"],
                # Generous timeout: under memory pressure (measured 2026-11-02
                # at 13% free) a cold `node` start can take well over a
                # minute, and a tight timeout turned a slow start into a
                # spurious FAIL. This test verifies the GATE, not the
                # scheduler.
                capture_output=True, text=True, timeout=180,
            )
            check("promote-flow.js succeeds", proc.returncode == 0,
                  f"exit={proc.returncode} err={proc.stderr[:200]}")
            try:
                record = check_approval(target)
                check("check_approval accepts the signed spec", True)
                check("approval records the approver",
                      record.get("approvedBy") == "test-suite",
                      f"approvedBy={record.get('approvedBy')}")
            except FlowError as e:
                check("check_approval accepts the signed spec", False, str(e))
        finally:
            target.unlink(missing_ok=True)
            approval.unlink(missing_ok=True)


def test_dry_run_may_inspect_unapproved() -> None:
    print("\n[5] --dry-run may inspect an UNAPPROVED spec (reviewers need this)")
    with tempfile.TemporaryDirectory() as tmp:
        staging = Path(tmp) / "staging"
        spec = make_spec(staging)
        proc = subprocess.run(
            [sys.executable, str(CONDUCTOR_DIR / "flow_runner.py"),
             "--flow", str(spec), "--dry-run"],
            capture_output=True, text=True, timeout=120,
        )
        check("dry-run on unapproved spec succeeds (exit 0)", proc.returncode == 0,
              f"exit={proc.returncode} out={(proc.stdout+proc.stderr)[:200]}")
        check("dry-run prints the plan", "FLOW PLAN" in proc.stdout,
              proc.stdout[:200])


def main() -> int:
    print("Flow human-gate regression test")
    print("=" * 62)

    test_staging_spec_is_refused()
    test_live_spec_without_approval_is_refused()
    test_stale_approval_is_refused()
    test_valid_approval_passes_the_check()
    test_dry_run_may_inspect_unapproved()

    print("\n" + "=" * 62)
    if FAILURES:
        print(f"FAILED: {len(FAILURES)} check(s): {FAILURES}")
        return 1
    print("ALL CHECKS PASSED — the human gate holds.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
