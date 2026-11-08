#!/usr/bin/env python3
"""Gate: symbol-registered

The Aleph operator system is positional: `op_registry[]` is indexed by the
`op_id_t` enum, so registry entry N must describe the operator named by
enum value N. Four things must agree for that to hold:

  * the `op_id_t` enum in op.h          (the index space)
  * `op_registry[]` in op.c             (one descriptor per index)
  * `config.mk`                        (the .c file that gets compiled)
  * `op_derived.h`                     (the .h that gets included)

A new operator that misses any one of them still compiles. It simply has
no registry entry, or is compiled but never included, or is included but
never compiled -- and each of those is a real defect that a compile-only
check cannot see.

This gate compares the tree against the recorded baseline and fails only
on *new* drift. The Aleph tree at HEAD already contains two operators that
are included but never compiled (`op_cpu`, `op_life`); those are recorded
in the baseline and do not fail here.

Operator identity is read from the source, not from the registry label.
The registry's `.name` is a DISPLAY LABEL ("SW", "ENC"), while the enum id
("eOpSwitch", "eOpEnc") lives only in the implementation source's
`.type = eOp...` assignment. This gate resolves each entry's id from its
source and checks it against the positional expectation, so a registry that
is reordered or misaligned is caught rather than assumed correct.

Exit 0 = pass, Exit 1 = fail.
"""
import os
import sys

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "helpers"))

import aleph_source  # noqa: E402
from gate_common import (fail, load_baseline, pass_, param, repo_path,  # noqa: E402
                          require_baseline, require_repo, set_delta)


def main():
    repo = repo_path()
    require_repo(repo)
    baseline = require_baseline(load_baseline())

    ops = aleph_source.parse_operator_model(repo)
    base = baseline["operators"]
    problems = []

    # -- the index space itself must not shrink or grow without the
    #    registry following it.
    if ops["enum_count"] != base["enum_count"]:
        problems.append(
            "op_id_t enum has %d members, baseline has %d"
            % (ops["enum_count"], base["enum_count"]))
    if ops["registry_count"] != base["registry_count"]:
        problems.append(
            "op_registry[] has %d entries, baseline has %d"
            % (ops["registry_count"], base["registry_count"]))

    # -- the enum and the registry must be the same length: entry N is
    #    indexed by enum value N, so a mismatch means an off-by-one read.
    if ops["enum_count"] != ops["registry_count"]:
        problems.append(
            "op_id_t enum has %d members but op_registry[] has %d entries "
            "(registry is indexed by enum value)"
            % (ops["enum_count"], ops["registry_count"]))

    # -- a registry entry must point at a source that exists.
    missing_source = [e["name"] for e in ops["registry"] if not e.get("source")]
    if missing_source:
        problems.append(
            "registry entries whose init function matches no operator "
            "source: %s" % ", ".join(sorted(missing_source)))

    # -- every registry entry's enum id must resolve from its source.
    #    An unresolved entry means the source's `.type = eOp...` assignment
    #    could not be read, so the entry's identity is unknown -- which is
    #    exactly the condition under which the positional check below
    #    would be vacuous.
    unresolved_ids = ops.get("registry_enum_id_unresolved") or []
    if unresolved_ids:
        problems.append(
            "registry entries whose enum id could not be resolved from the "
            "implementation source: %s" % ", ".join(sorted(unresolved_ids)))

    # -- the resolved enum id must agree with the positional expectation.
    #    op_registry[] is indexed by enum value, so entry N must be the
    #    operator named by enum value N. Reading the id from the source
    #    makes this a real check instead of a tautology.
    mismatches = ops.get("registry_enum_id_position_mismatches") or []
    if mismatches:
        detail = []
        for mm in mismatches:
            detail.append(
                "index %s (%s): source declares %s, position %s expects %s"
                % (mm.get("index"), mm.get("name"), mm.get("resolved"),
                   mm.get("index"), mm.get("positional")))
        problems.append(
            "registry enum ids disagree with their positions:\n  "
            + "\n  ".join(detail))

    # -- the resolved enum ids must cover the enum exactly: no operator in
    #    the enum without a registry entry, and no registry entry naming
    #    an operator the enum does not declare.
    resolved_ids = set(ops.get("registry_enum_ids") or [])
    enum_ids = set(ops.get("enum_ids") or [])
    missing_from_registry = sorted(enum_ids - resolved_ids)
    extra_in_registry = sorted(resolved_ids - enum_ids)
    if missing_from_registry:
        problems.append(
            "operators in the enum with no registry entry: %s"
            % ", ".join(missing_from_registry))
    if extra_in_registry:
        problems.append(
            "registry entries naming an operator the enum does not declare: %s"
            % ", ".join(extra_in_registry))

    # -- new deviations from the "compiled <-> included" agreement.
    for key, label in (
            ("compiled_not_included", "compiled but never included in op_derived.h"),
            ("included_not_compiled", "included in op_derived.h but never compiled"),
            ("compiled_not_on_disk", "compiled but absent from the source tree"),
    ):
        new = set_delta(ops[key], base.get(key, []))
        if new:
            problems.append("operators %s: %s"
                            % (label, ", ".join(new)))

    # -- the user-creatable subset: a change in its size means either a
    #    new operator or a changed exclusion, and the count must still
    #    equal the enum size minus the excluded count.
    if ops["num_user_op_types"] != base["num_user_op_types"]:
        problems.append(
            "NUM_USER_OP_TYPES evaluates to %s, baseline has %s"
            % (ops["num_user_op_types"], base["num_user_op_types"]))
    if (ops["num_op_classes"] is not None
            and ops["excluded_operator_count"] is not None):
        expected = ops["num_op_classes"] - ops["excluded_operator_count"]
        if ops["num_user_op_types"] != expected:
            problems.append(
                "NUM_USER_OP_TYPES is %s but numOpClasses(%d) - %d = %d"
                % (ops["num_user_op_types"], ops["num_op_classes"],
                   ops["excluded_operator_count"], expected))

    # -- the excluded set must stay excluded. An operator silently
    #    becoming user-creatable (or ceasing to be) is a behaviour change.
    if sorted(ops["excluded_operators"]) != sorted(base["excluded_operators"]):
        problems.append(
            "excluded operators changed: now %s, baseline %s"
            % (sorted(ops["excluded_operators"]),
               sorted(base["excluded_operators"])))

    if problems:
        fail("operator symbol registration is inconsistent", "\n".join(problems))

    detail = [
        "enum=%d registry=%d user=%d excluded=%d"
        % (ops["enum_count"], ops["registry_count"],
           ops["num_user_op_types"], ops["excluded_operator_count"]),
        "compiled=%d derived-includes=%d"
        % (ops["config_mk_source_count"], ops["op_derived_include_count"]),
        "enum ids resolved from source: %d/%d"
        % (ops.get("registry_enum_ids_resolved") or 0, ops["registry_count"]),
    ]
    pass_("operator registry agrees with the enum and the build", "\n".join(detail))


if __name__ == "__main__":
    main()
