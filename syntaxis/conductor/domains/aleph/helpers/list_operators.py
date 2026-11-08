#!/usr/bin/env python3
"""Emit the operator registration state of an Aleph tree as JSON.

Reads the tree's own declarations -- the op_id enum in op.h, the
userOpTypes list and the op_registry table in op.c, the compiled source
list in config.mk, and the operator headers listed in op_derived.h -- and
reports where they agree and where they do not.

The question this answers, without building anything: if an operator were
added right now, would it be reachable at runtime, and would the compiler
agree with the table? An operator in the enum but missing from
userOpTypes is unreachable. An initializer past the end of the array is
discarded by the compiler without an error, so the overflow count is
reported explicitly.

A note on identity, because it is easy to get wrong: the registry's
`.name` field is a DISPLAY LABEL -- "SW", "ENC", "ADD" -- not an enum id.
The enum id ("eOpSwitch", "eOpEnc") is declared only in the operator's
implementation source, in the `.type = eOp...` assignment. Comparing the
registry labels against the enum id set therefore reports every operator
as missing from the enum, which is false. This tool resolves each entry's
enum id from its source and compares THOSE.

Usage:
    list_operators.py [--repo ~/aleph]
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import aleph_source  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=aleph_source.DEFAULT_REPO)
    args = ap.parse_args()

    repo = os.path.abspath(os.path.expanduser(args.repo))
    model = aleph_source.parse_operator_model(repo)

    enum_ids = list(model.get("enum_ids") or [])
    registry = list(model.get("registry") or [])
    user_types = list(model.get("user_op_types") or [])

    enum_set = set(enum_ids)
    user_set = set(user_types)

    # The registry's enum ids, resolved from each entry's implementation
    # source. `registry_ids` is the set of operators that are actually
    # registered; `registry_labels` is the set of display strings, which
    # is NOT the enum id space and must never be compared against it.
    registry_ids = [e.get("enum_id") for e in registry if e.get("enum_id")]
    registry_id_set = set(registry_ids)
    registry_labels = [e.get("name") for e in registry]

    operators = []
    for entry in registry:
        enum_id = entry.get("enum_id")
        operators.append({
            "index": entry.get("index"),
            "name": entry.get("name"),
            "enum_id": enum_id,
            "enum_id_positional": entry.get("enum_id_positional"),
            "enum_id_matches_position": entry.get("enum_id_matches_position"),
            "size_type": entry.get("size_type"),
            "init": entry.get("init"),
            "deinit": entry.get("deinit"),
            "source": entry.get("source"),
            "in_enum": enum_id in enum_set,
            "in_user_op_types": enum_id in user_set if enum_id else False,
        })

    out = {
        "schema": "aleph.operator-state.v1",
        "repo": repo,
        "counts": {
            "enum": model.get("enum_count"),
            "registry": model.get("registry_count"),
            "registry_enum_ids_resolved": model.get("registry_enum_ids_resolved"),
            "num_op_classes": model.get("num_op_classes"),
            "num_user_op_types": model.get("num_user_op_types"),
            "user_op_types_initializers": model.get("user_op_types_initializers"),
            "user_op_types_unique": model.get("user_op_types_unique"),
            "compiled_sources": model.get("config_mk_source_count"),
            "op_derived_includes": model.get("op_derived_include_count"),
            "op_derived_unique": model.get("op_derived_unique_count"),
            "on_disk": model.get("on_disk_count"),
        },
        "overflow": {
            "user_op_types_overflow": model.get("user_op_types_overflow", 0),
            "excluded_operators": list(model.get("excluded_operators") or []),
        },
        "disagreements": {
            "in_enum_not_in_registry": sorted(enum_set - registry_id_set),
            "in_registry_not_in_enum": sorted(registry_id_set - enum_set),
            "registry_enum_id_unresolved": list(
                model.get("registry_enum_id_unresolved") or []),
            "registry_enum_id_position_mismatches": list(
                model.get("registry_enum_id_position_mismatches") or []),
            "user_op_types_not_in_enum": sorted(user_set - enum_set),
            "in_enum_not_in_user_op_types": sorted(enum_set - user_set),
            "compiled_not_included": list(model.get("compiled_not_included") or []),
            "included_not_compiled": list(model.get("included_not_compiled") or []),
            "on_disk_not_compiled": list(model.get("on_disk_not_compiled") or []),
            "compiled_not_on_disk": list(model.get("compiled_not_on_disk") or []),
        },
        "enum_ids": enum_ids,
        "registry_enum_ids": registry_ids,
        "registry_labels": registry_labels,
        "user_op_types": user_types,
        "operators": operators,
        "enum_token_diagnostics": model.get("enum_token_diagnostics"),
    }

    json.dump(out, sys.stdout, indent=2, sort_keys=True)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
