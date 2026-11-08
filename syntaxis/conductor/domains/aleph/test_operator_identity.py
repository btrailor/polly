#!/usr/bin/env python3
"""Regression test — operator enum identity is resolved from the source.

Defect (confirmed 2026-11-07): the operator model compared the registry's
`.name` field against the `op_id_t` enum id set. But `.name` is a DISPLAY
LABEL -- "SW", "ENC", "ADD", "MUL", "GATE" -- not an enum id. Comparing
the two reported every one of the 66 operators as missing from the enum
("in_enum: false" 66/66), which reads exactly like a catastrophically
broken operator registry when nothing is wrong.

The true enum id lives in one place only: the operator's implementation
source, in the struct initialiser that sets `.type = eOp...`:

    sw->super.type = eOpSwitch;

So the id is read from the source, not inferred from the label and not
assumed from position.

These tests pin the repaired model:

  1. the canonical `op_id_t` count is 66;
  2. all 66 registry entries resolve to exactly one enum id each, and
     every resolved id agrees with the entry's positional expectation;
  3. display labels are not treated as enum ids (the bug cannot come back);
  4. the raw `eOp*` token diagnostics are reproducible -- 74 raw
     whole-file occurrences / 74 distinct, 72 stripped whole-file distinct,
     and the `op_id_t` body 68 raw -> 66 stripped, with the two
     comment-only ids named.

The raw numbers differ from the canonical count for two independent
reasons, and the diagnostics make both visible rather than leaving a
reader to suspect the parser:

  - op.h declares two enums sharing the `eOp` prefix: `op_id_t` (the
    operators) and `op_flag_t` (6 flags).
  - the `op_id_t` body still carries two commented-out members,
    `eOpMidiBend` and `eOpMidiTouch`.

Run:  python3 test_operator_identity.py [--repo ~/aleph]
Exits 0 on success, 1 on failure.
"""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

DOMAIN_DIR = Path(__file__).resolve().parent
HELPERS_DIR = DOMAIN_DIR / "helpers"
sys.path.insert(0, str(HELPERS_DIR))

import aleph_source  # noqa: E402

FAILURES = []


def check(name: str, condition: bool, detail: str = "") -> None:
    status = "PASS" if condition else "FAIL"
    print(f"  [{status}] {name}" + (f" — {detail}" if detail and not condition else ""))
    if not condition:
        FAILURES.append(name)


def run_list_operators(repo: str):
    """Run the repaired helper as a subprocess: the action's real entry point."""
    out = subprocess.run(
        [sys.executable, str(HELPERS_DIR / "list_operators.py"), "--repo", repo],
        capture_output=True, text=True, timeout=120,
    )
    if out.returncode != 0:
        return None, out.stderr
    try:
        return json.loads(out.stdout), out.stderr
    except json.JSONDecodeError as exc:
        return None, "invalid JSON: %s" % exc


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=aleph_source.DEFAULT_REPO)
    args = ap.parse_args()
    repo = os.path.abspath(os.path.expanduser(args.repo))

    print("Aleph operator identity regression — repo=%s" % repo)

    if not Path(repo).is_dir():
        check("aleph tree present", False, repo)
        return 1

    model = aleph_source.parse_operator_model(repo)

    print("\n[1] canonical enum count")
    check("op_id_t count is 66", model.get("enum_count") == 66,
          "got %r" % model.get("enum_count"))

    print("\n[2] registry entries resolve uniquely and positionally")
    check("registry has 66 entries", model.get("registry_count") == 66,
          "got %r" % model.get("registry_count"))
    check("all 66 registry entries resolved an enum id",
          model.get("registry_enum_ids_resolved") == 66,
          "got %r" % model.get("registry_enum_ids_resolved"))
    check("no unresolved registry entries",
          not model.get("registry_enum_id_unresolved"),
          "unresolved: %r" % (model.get("registry_enum_id_unresolved"),))
    check("no positional mismatches",
          not model.get("registry_enum_id_position_mismatches"),
          "mismatches: %r" % (model.get("registry_enum_id_position_mismatches"),))

    resolved = list(model.get("registry_enum_ids") or [])
    check("resolved ids are unique", len(set(resolved)) == len(resolved),
          "%d ids, %d distinct" % (len(resolved), len(set(resolved))))
    enum_ids = list(model.get("enum_ids") or [])
    check("resolved id set equals the enum set",
          set(resolved) == set(enum_ids),
          "resolved-only=%r enum-only=%r"
          % (sorted(set(resolved) - set(enum_ids)),
             sorted(set(enum_ids) - set(resolved))))

    # Every operator source contributes exactly one `.type = eOp...`.
    diag = model.get("operator_type_assignments") or {}
    bad = {k: v for k, v in diag.items()
           if v.get("assignment_count") != 1 or v.get("unique") != 1}
    check("every operator source declares exactly one .type = eOp...",
          not bad, "offenders: %r" % sorted(bad))

    print("\n[3] display labels are not enum ids")
    labels = [e.get("name") for e in model.get("registry") or []]
    check("registry labels are non-empty strings",
          labels and all(isinstance(x, str) and x for x in labels))
    label_set = set(labels)
    enum_set = set(enum_ids)
    check("no registry label is an enum id",
          not (label_set & enum_set),
          "overlap: %r" % sorted(label_set & enum_set))
    check("labels look like display labels, not ids",
          not any(x.startswith("eOp") for x in labels),
          "label(s) starting with eOp: %r"
          % sorted(x for x in labels if x.startswith("eOp")))
    # The exact bug: comparing labels to the enum set must NOT be a
    # membership test over the same namespace.
    check("label-vs-enum comparison would report all 66 as missing "
          "(the old defect)",
          len(enum_set - label_set) == len(enum_ids) == 66,
          "enum-minus-labels=%d, enum count=%d"
          % (len(enum_set - label_set), len(enum_ids)))

    print("\n[4] list_operators reports the repaired model")
    state, stderr = run_list_operators(repo)
    if state is None:
        check("list_operators produced JSON", False, stderr.strip()[:200])
    else:
        check("list_operators produced JSON", True)
        check("operator state schema is aleph.operator-state.v1",
              state.get("schema") == "aleph.operator-state.v1",
              "got %r" % state.get("schema"))
        ops = state.get("operators") or []
        check("state reports 66 operators", len(ops) == 66,
              "got %d" % len(ops))
        in_enum = sum(1 for o in ops if o.get("in_enum"))
        check("all 66 operators report in_enum true", in_enum == 66,
              "got %d" % in_enum)
        check("every operator carries both a label and an enum id",
              all(o.get("name") and o.get("enum_id") for o in ops))
        check("no operator's label is used as its enum id",
              all(o.get("enum_id") != o.get("name") for o in ops))
        dis = state.get("disagreements") or {}
        check("no enum/registry disagreements",
              not dis.get("in_enum_not_in_registry")
              and not dis.get("in_registry_not_in_enum"),
              "in_enum_not_in_registry=%r in_registry_not_in_enum=%r"
              % (dis.get("in_enum_not_in_registry"),
                 dis.get("in_registry_not_in_enum")))
        check("no unresolved enum ids in the state",
              not dis.get("registry_enum_id_unresolved"))
        check("no positional mismatches in the state",
              not dis.get("registry_enum_id_position_mismatches"))

    print("\n[5] raw token diagnostics are reproducible")
    tok = model.get("enum_token_diagnostics") or {}
    check("whole-file raw: 74 occurrences / 74 distinct",
          tok.get("whole_file_raw_total") == 74
          and tok.get("whole_file_raw_unique") == 74,
          "got %r/%r" % (tok.get("whole_file_raw_total"),
                         tok.get("whole_file_raw_unique")))
    check("whole-file stripped: 72 distinct",
          tok.get("whole_file_stripped_unique") == 72,
          "got %r" % tok.get("whole_file_stripped_unique"))
    per_tag = tok.get("per_tag") or {}
    id_tag = per_tag.get("op_id_t") or {}
    check("op_id_t body: 68 raw -> 66 stripped",
          id_tag.get("raw_unique") == 68 and id_tag.get("stripped_unique") == 66,
          "got raw=%r stripped=%r"
          % (id_tag.get("raw_unique"), id_tag.get("stripped_unique")))
    flag_tag = per_tag.get("op_flag_t") or {}
    check("op_flag_t body: 6 stripped",
          flag_tag.get("stripped_unique") == 6,
          "got %r" % flag_tag.get("stripped_unique"))
    comment_only = (tok.get("comment_only_tokens") or {}).get("op_id_t") or []
    check("comment-only ids are exactly eOpMidiBend and eOpMidiTouch",
          sorted(comment_only) == ["eOpMidiBend", "eOpMidiTouch"],
          "got %r" % sorted(comment_only))

    print("")
    if FAILURES:
        print("FAILED (%d): %s" % (len(FAILURES), ", ".join(FAILURES)))
        return 1
    print("All operator identity regression checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
