#!/bin/bash
# Aleph conductor domain state generator.
#
# Emits one compact JSON object describing the state of the Aleph tree:
# the operator model, the build inputs, the event model, and Git state.
#
# The state generator is a GATE INPUT, so it has a hard budget: it must
# finish quickly and never require Docker or hardware. It therefore
# PARSES the source tree rather than building it. `parse_compiled_sources`
# assembles the translation-unit list from the same makefiles the real
# build reads, with the same variable expansion and the same VPATH
# resolution -- so "what would be compiled" is answered without a build.
#
# `parse_event_model` is given the compiled-source list so the posted /
# assigned event scan is restricted to translation units the firmware
# actually links. A whole-tree scan reports violations belonging to the
# simulator and the bootloader, which ship their own event enums and are
# not part of the BEES firmware.
set -uo pipefail

DOMAIN_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="${GATE_PARAM_REPO:-$HOME/aleph}"

exec python3 - "$DOMAIN_DIR" "$REPO" <<'PYTHON_EOF'
import json
import os
import subprocess
import sys
from pathlib import Path

domain_dir = Path(sys.argv[1])
repo = Path(sys.argv[2]).expanduser()

sys.path.insert(0, str(domain_dir / "helpers"))
import aleph_source  # noqa: E402


def git(*args):
    """Run a git command; return None if git is missing or the tree is not one."""
    try:
        out = subprocess.run(
            ["git", "-C", str(repo)] + list(args),
            capture_output=True, text=True, timeout=10,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if out.returncode != 0:
        return None
    return out.stdout.strip()


def git_state():
    branch = git("rev-parse", "--abbrev-ref", "HEAD")
    head = git("rev-parse", "--short", "HEAD")
    status = git("status", "--porcelain")
    dirty = []
    if status is not None:
        dirty = [ln for ln in status.splitlines() if ln.strip()]
    return {
        "repo": str(repo),
        "is_git_repo": branch is not None,
        "branch": branch,
        "head": head,
        "dirty": bool(dirty),
        "dirty_count": len(dirty),
        "dirty_files": dirty[:40],
    }


def operator_state():
    try:
        ops = aleph_source.parse_operator_model(repo)
    except Exception as exc:  # noqa: BLE001 - state gen must not crash
        return {"error": "%s: %s" % (type(exc).__name__, exc)}
    keys = (
        "enum_count", "registry_count", "num_op_classes",
        "num_user_op_types", "excluded_operator_count",
        "user_op_types_initializers", "user_op_types_unique",
        "config_mk_source_count", "op_derived_include_count",
        "op_derived_unique_count", "on_disk_count",
        "compiled_not_included", "included_not_compiled",
        "on_disk_not_compiled", "compiled_not_on_disk",
        # Enum identity, resolved from each operator's implementation
        # source. The registry's `.name` is a display label, so the
        # registry's enum ids are reported separately from its labels.
        "registry_enum_ids_resolved", "registry_enum_id_unresolved",
        "registry_enum_id_position_mismatches",
    )
    out = {k: ops.get(k) for k in keys}
    out["registry_enum_ids"] = ops.get("registry_enum_ids", [])
    out["excluded_operators"] = ops.get("excluded_operators", [])
    out["enum_token_diagnostics"] = ops.get("enum_token_diagnostics", {})
    out["user_op_types_duplicates"] = sorted(
        {t for t in ops.get("user_op_types", [])
         if ops.get("user_op_types", []).count(t) > 1})
    # The initializer list is the one place where a silent overflow can
    # hide: excess initializers past the end of the array are discarded by
    # the compiler, so a newly appended operator can be unreachable while
    # the source still compiles. Surface both counts so the operator
    # action can reconcile them instead of appending blind.
    out["user_op_types_overflow"] = (
        ops.get("user_op_types_initializers", 0) - ops.get("num_user_op_types", 0))
    out["user_op_types_tail"] = ops.get("user_op_types", [])[-8:]
    return out


def build_state():
    try:
        sources, unresolved = aleph_source.parse_compiled_sources(repo)
    except Exception as exc:  # noqa: BLE001
        return {"error": "%s: %s" % (type(exc).__name__, exc)}
    return {
        "compiled_source_count": len(sources),
        "unresolved_source_count": len(unresolved),
        "unresolved_sources": unresolved[:20],
    }


def event_state():
    try:
        sources, _ = aleph_source.parse_compiled_sources(repo)
        ev = aleph_source.parse_event_model(repo, compiled_sources=sources)
    except Exception as exc:  # noqa: BLE001
        return {"error": "%s: %s" % (type(exc).__name__, exc)}
    keys = (
        "scope", "scanned_file_count", "canonical_count", "sim_count",
        "boot_count", "assigned_count", "posted_count",
        "posted_without_handler",
    )
    out = {k: ev.get(k) for k in keys}
    out["boot_missing"] = ev.get("boot_missing", [])
    return out


state = {
    "domain": "aleph",
    "timestamp": subprocess.run(
        ["date", "-u", "+%Y-%m-%dT%H:%M:%SZ"],
        capture_output=True, text=True).stdout.strip(),
    "repo": str(repo),
    "repo_exists": repo.is_dir(),
    "operators": operator_state(),
    "build": build_state(),
    "events": event_state(),
    "git": git_state(),
}

sys.stdout.write(json.dumps(state, indent=2, sort_keys=True) + "\n")
PYTHON_EOF
