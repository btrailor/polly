#!/usr/bin/env python3
"""Generate the Aleph baseline: the tree's state at a known commit.

The baseline is the reference the gates compare against. It records what
the tree looked like when the baseline was captured -- including its
quirks -- so a gate can distinguish "the tree always did this" from
"someone just broke this".

What is recorded:

  * the operator system's shape (enum size, registry size, the
    user-creatable subset, the operators excluded from it)
  * the known *deviations* from a naive "everything agrees" reading, in
    both directions (compiled but not included, included but not compiled)
  * the event system's three enums and the handler table's contents
  * the compiled translation-unit set and its digest
  * the linker budget (flash / INTRAM / SDRAM), when a map file is given

Usage:
    make_baseline.py [--repo DIR] [--map FILE] [--out FILE]
"""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

HELPERS = Path(__file__).resolve().parent
if str(HELPERS) not in sys.path:
    sys.path.insert(0, str(HELPERS))

import aleph_source  # noqa: E402

DEFAULT_REPO = os.path.expanduser("~/aleph")
DEFAULT_OUT = HELPERS.parent / "baseline" / "aleph-baseline.json"
SCHEMA = "aleph.baseline.v1"


def git_head(repo):
    try:
        return subprocess.check_output(
            ["git", "-C", repo, "rev-parse", "HEAD"],
            stderr=subprocess.DEVNULL).decode().strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def git_dirty(repo):
    try:
        out = subprocess.check_output(
            ["git", "-C", repo, "status", "--porcelain"],
            stderr=subprocess.DEVNULL).decode().strip()
        return bool(out)
    except (OSError, subprocess.CalledProcessError):
        return None


def build_baseline(repo, map_path=None):
    sources, unresolved = aleph_source.parse_compiled_sources(repo)
    ops = aleph_source.parse_operator_model(repo)
    events = aleph_source.parse_event_model(repo, compiled_sources=sources)

    baseline = {
        "schema": SCHEMA,
        "repo": os.path.abspath(repo),
        "git_head": git_head(repo),
        "git_dirty": git_dirty(repo),

        "operators": {
            "enum_count": ops["enum_count"],
            "enum_sentinel": ops["enum_sentinel"],
            "registry_count": ops["registry_count"],
            "num_user_op_types": ops["num_user_op_types"],
            "excluded_operator_count": ops["excluded_operator_count"],
            "excluded_operators": ops["excluded_operators"],
            "user_op_types_unique": ops["user_op_types_unique"],
            "user_op_types_initializers": ops["user_op_types_initializers"],
            "user_op_types_duplicates": sorted(
                {t for t in ops["user_op_types"]
                 if ops["user_op_types"].count(t) > 1}),
            "config_mk_source_count": ops["config_mk_source_count"],
            "op_derived_include_count": ops["op_derived_include_count"],
            "op_derived_unique_count": ops["op_derived_unique_count"],
            "on_disk_count": ops["on_disk_count"],
            # Known deviations. A gate fails on *new* entries in these
            # sets, not on the entries themselves.
            "compiled_not_included": ops["compiled_not_included"],
            "included_not_compiled": ops["included_not_compiled"],
            "on_disk_not_compiled": ops["on_disk_not_compiled"],
            "compiled_not_on_disk": ops["compiled_not_on_disk"],
            "registry_sources": sorted(
                e["source"] for e in ops["registry"] if e.get("source")),
            # Enum ids resolved from each operator's implementation
            # source. The registry's `.name` is a display label, so the
            # ids are recorded separately from the labels.
            "registry_enum_ids": list(ops.get("registry_enum_ids") or []),
            "registry_enum_id_unresolved": list(
                ops.get("registry_enum_id_unresolved") or []),
            "registry_enum_id_position_mismatches": list(
                ops.get("registry_enum_id_position_mismatches") or []),
            # Reproducible `eOp*` token counts for op.h. The canonical
            # operator count is the comment-stripped `op_id_t` body; the
            # raw counts are kept so a reader who runs a naive scan can
            # see exactly where the extra tokens come from.
            "enum_token_diagnostics": ops.get("enum_token_diagnostics"),
        },

        "events": {
            "canonical_count": events["canonical_count"],
            "canonical_sentinel": events["canonical_sentinel"],
            "sim_count": events["sim_count"],
            "sim_sentinel": events["sim_sentinel"],
            "boot_count": events["boot_count"],
            "boot_sentinel": events["boot_sentinel"],
            "sim_only": events["sim_only"],
            "canonical_only": events["canonical_only"],
            "boot_only": events["boot_only"],
            "boot_missing": events["boot_missing"],
            "table_declared_size": events["table"]["declared_size"],
            "table_initializer_count": events["table"]["initializer_count"],
            "assigned": events["assigned"],
            "posted_without_handler": events["posted_without_handler"],
        },

        "compiled": {
            "count": len(sources),
            "unresolved": unresolved,
            "digest": _digest(sources),
            "files": sorted(
                os.path.relpath(p, repo) for p in sources),
        },
    }

    if map_path:
        mapdata = aleph_source.parse_map(map_path)
        budget = aleph_source.budget_from_map(mapdata)
        if budget:
            baseline["budget"] = {
                "map_file": os.path.abspath(map_path),
                "flash": _budget_summary(budget.get("flash")),
                "sdram": _budget_summary(budget.get("sdram")),
                "intram": _budget_summary(budget.get("intrams")),
            }
            baseline["budget"]["intram"]["stack_base"] = \
                budget["intrams"].get("stack_base")
            baseline["budget"]["intram"]["stack_size"] = \
                budget["intrams"].get("stack_size")
            baseline["budget"]["intram"]["data_top"] = \
                budget["intrams"].get("data_top")
            baseline["budget"]["intram"]["headroom_to_stack"] = \
                budget["intrams"].get("headroom_to_stack")

    return baseline


def _digest(sources):
    import hashlib
    h = hashlib.sha256()
    for p in sorted(sources):
        h.update(os.path.basename(p).encode())
        h.update(b"\0")
    return h.hexdigest()


def _budget_summary(region):
    if not region:
        return None
    out = {
        "origin": region.get("origin"),
        "length": region.get("length"),
        "limit": region.get("limit"),
        "used": region.get("used"),
        "free": region.get("free"),
    }
    for key in ("data_used", "data_free", "data_top", "overlaps_stack"):
        if key in region:
            out[key] = region[key]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=DEFAULT_REPO)
    ap.add_argument("--map", dest="map_path", default=None,
                    help="Linker .map file, for the budget section")
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    args = ap.parse_args()

    baseline = build_baseline(args.repo, args.map_path)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w") as f:
        json.dump(baseline, f, indent=2, sort_keys=True)
        f.write("\n")

    print("baseline written: %s" % out)
    print("  git_head:       %s" % baseline["git_head"])
    print("  operators:      %d enum / %d registry / %d user"
          % (baseline["operators"]["enum_count"],
             baseline["operators"]["registry_count"],
             baseline["operators"]["num_user_op_types"]))
    print("  events:         %d canonical / %d sim / %d boot"
          % (baseline["events"]["canonical_count"],
             baseline["events"]["sim_count"],
             baseline["events"]["boot_count"]))
    print("  compiled TUs:   %d" % baseline["compiled"]["count"])
    if "budget" in baseline:
        print("  flash used:     %d / %d"
              % (baseline["budget"]["flash"]["used"],
                 baseline["budget"]["flash"]["length"]))
        print("  intram data:    %d used, %d to stack"
              % (baseline["budget"]["intram"]["data_used"],
                 baseline["budget"]["intram"]["headroom_to_stack"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
