#!/usr/bin/env python3
"""Negative regression — the repaired operator checks must actually FIRE.

A check that passes on a good tree proves nothing unless it is also shown
to fail on a broken one. This test takes a copy of the Aleph tree, breaks
the operator system in four specific ways, and asserts that the repaired
model and the repaired gate catch each break.

The four breaks, and what each one exercises:

  1. REORDERED REGISTRY -- two registry entries swapped. The resolved
     enum id no longer agrees with the entry's position, so the
     positional check must fire. (Before the repair, position was never
     checked against the source at all: the id was simply assumed.)
  2. WRONG .type ASSIGNMENT -- an operator source declares a different
     enum id than the one its registry position implies. The positional
     check and the enum-coverage check must both fire.
  3. MISSING .type ASSIGNMENT -- an operator source no longer declares
     any enum id. Its identity is unknown, so it must be reported as
     unresolved rather than silently skipped.
  4. ENUM MEMBER WITH NO REGISTRY ENTRY -- an operator is declared in
     the enum but never registered. The enum-coverage check must fire.

The tree copy is built from the real tree with only the files the
operator model reads, so the mutations are surgical and the test never
touches the real tree.

Run:  python3 test_operator_identity_negative.py [--repo ~/aleph]
Exits 0 on success, 1 on failure.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

DOMAIN_DIR = Path(__file__).resolve().parent
HELPERS_DIR = DOMAIN_DIR / "helpers"
GATES_DIR = DOMAIN_DIR / "gates"
sys.path.insert(0, str(HELPERS_DIR))

import aleph_source  # noqa: E402

FAILURES = []

# The files the operator model reads. Copied into the mutation sandbox so
# a break is surgical and the real tree is never written to.
NEEDED_FILES = [
    "apps/bees/config.mk",
    "apps/bees/src/op.c",
    "apps/bees/src/op.h",
    "apps/bees/src/op_derived.h",
    "libavr32/src/events.h",
]


def check(name: str, condition: bool, detail: str = "") -> None:
    status = "PASS" if condition else "FAIL"
    print(f"  [{status}] {name}" + (f" — {detail}" if detail and not condition else ""))
    if not condition:
        FAILURES.append(name)


def make_sandbox(repo: str, dest: Path) -> Path:
    """Copy the files the operator model reads into a scratch tree."""
    for rel in NEEDED_FILES:
        src = Path(repo) / rel
        if not src.exists():
            raise SystemExit("missing required file: %s" % src)
        target = dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, target)
    src_ops = Path(repo) / "apps/bees/src/ops"
    dst_ops = dest / "apps/bees/src/ops"
    dst_ops.mkdir(parents=True, exist_ok=True)
    for path in src_ops.glob("op_*.c"):
        shutil.copy2(path, dst_ops / path.name)
    return dest


def mutate_registry_swap(repo: Path) -> None:
    """Swap the first two registry entries' initializers.

    Entry 0 (SW) and entry 1 (ENC) trade init functions, so entry 0 now
    resolves to eOpEnc and entry 1 to eOpSwitch -- each disagreeing with
    its position.
    """
    op_c = repo / "apps/bees/src/op.c"
    text = op_c.read_text()
    swapped = text.replace(".init = &op_sw_init", ".init = &op_enc_init", 1)
    swapped = swapped.replace(".init = &op_enc_init,", ".init = &op_sw_init,", 1)
    # The first replace turned entry 0 into op_enc_init; the second
    # replaces the FIRST remaining op_enc_init, which is now entry 0.
    # Undo and do it precisely instead.
    swapped = text
    m = re.search(r"(\.name\s*=\s*\"SW\".*?\.init\s*=\s*&)(op_sw_init)",
                  swapped, re.S)
    if not m:
        raise SystemExit("could not find the SW registry entry to swap")
    swapped = swapped[:m.start(2)] + "op_enc_init" + swapped[m.end(2):]
    m = re.search(r"(\.name\s*=\s*\"ENC\".*?\.init\s*=\s*&)(op_enc_init)",
                  swapped, re.S)
    if not m:
        raise SystemExit("could not find the ENC registry entry to swap")
    swapped = swapped[:m.start(2)] + "op_sw_init" + swapped[m.end(2):]
    op_c.write_text(swapped)


def mutate_wrong_type(repo: Path) -> None:
    """Make op_sw.c declare the wrong enum id."""
    path = repo / "apps/bees/src/ops/op_sw.c"
    text = path.read_text()
    mutated = text.replace("sw->super.type = eOpSwitch;",
                            "sw->super.type = eOpEnc;", 1)
    if mutated == text:
        raise SystemExit("could not find the .type assignment in op_sw.c")
    path.write_text(mutated)


def mutate_missing_type(repo: Path) -> None:
    """Remove op_sw.c's .type assignment entirely."""
    path = repo / "apps/bees/src/ops/op_sw.c"
    text = path.read_text()
    mutated = re.sub(r"[ \t]*sw->super\.type\s*=\s*eOpSwitch\s*;",
                     "  /* .type assignment removed for the negative test */",
                     text, count=1)
    if mutated == text:
        raise SystemExit("could not find the .type assignment in op_sw.c")
    path.write_text(mutated)


def mutate_enum_without_registry(repo: Path) -> None:
    """Add an enum member that the registry never gains an entry for."""
    op_h = repo / "apps/bees/src/op.h"
    text = op_h.read_text()
    mutated = text.replace("  numOpClasses // dummy/count ",
                           "  eOpNegativeTestOnly,\n  numOpClasses // dummy/count ", 1)
    if mutated == text:
        raise SystemExit("could not find numOpClasses in op.h")
    op_h.write_text(mutated)


def run_gate(repo: Path) -> tuple:
    """Run the symbol-registered gate against the sandbox tree."""
    env = dict(os.environ)
    env["GATE_PARAM_REPO"] = str(repo)
    out = subprocess.run(
        [sys.executable, str(GATES_DIR / "symbol-registered.py")],
        capture_output=True, text=True, env=env, timeout=120,
    )
    return out.returncode, out.stdout + out.stderr


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=aleph_source.DEFAULT_REPO)
    args = ap.parse_args()
    repo = os.path.abspath(os.path.expanduser(args.repo))

    print("Aleph operator identity NEGATIVE regression — repo=%s" % repo)
    if not Path(repo).is_dir():
        check("aleph tree present", False, repo)
        return 1

    base_model = aleph_source.parse_operator_model(repo)
    print("  sanity: clean tree resolves %d/%d enum ids"
          % (base_model.get("registry_enum_ids_resolved") or 0,
             base_model.get("registry_count") or 0))

    cases = [
        ("reordered registry", mutate_registry_swap,
         "registry enum ids disagree with their positions"),
        ("wrong .type assignment", mutate_wrong_type,
         "registry enum ids disagree with their positions"),
        ("missing .type assignment", mutate_missing_type,
         "could not be resolved"),
        ("enum member with no registry entry", mutate_enum_without_registry,
         "no registry entry"),
    ]

    for label, mutate, expect_phrase in cases:
        print("\n[mutation] %s" % label)
        with tempfile.TemporaryDirectory(prefix="aleph-neg-") as tmp:
            sandbox = make_sandbox(repo, Path(tmp) / "tree")
            mutate(sandbox)

            model = aleph_source.parse_operator_model(str(sandbox))
            mismatches = model.get("registry_enum_id_position_mismatches") or []
            unresolved = model.get("registry_enum_id_unresolved") or []
            resolved_ids = set(model.get("registry_enum_ids") or [])
            enum_ids = set(model.get("enum_ids") or [])
            missing = sorted(enum_ids - resolved_ids)
            extra = sorted(resolved_ids - enum_ids)

            check("%s: the model reports the break" % label,
                  bool(mismatches) or bool(unresolved) or bool(missing)
                  or bool(extra),
                  "mismatches=%r unresolved=%r missing=%r extra=%r"
                  % (mismatches, unresolved, missing, extra))

            code, output = run_gate(sandbox)
            check("%s: the gate fails (exit != 0)" % label, code != 0,
                  "exit=%d output=%s" % (code, output[:300]))
            check("%s: the gate names the cause" % label,
                  expect_phrase in output,
                  "expected %r in output: %s"
                  % (expect_phrase, output[:400]))

    print("\n[control] the unmutated tree still passes the gate")
    with tempfile.TemporaryDirectory(prefix="aleph-neg-") as tmp:
        sandbox = make_sandbox(repo, Path(tmp) / "tree")
        code, output = run_gate(sandbox)
        check("clean sandbox gate passes", code == 0,
              "exit=%d output=%s" % (code, output[:300]))

    print("")
    if FAILURES:
        print("FAILED (%d): %s" % (len(FAILURES), ", ".join(FAILURES)))
        return 1
    print("All negative regression checks passed: the repaired checks fire "
          "on every break, and pass on the clean tree.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
