#!/usr/bin/env python3
"""Emit the monome focus contract parsed from an Aleph tree.

Focus in BEES is exclusive and global: one operator owns the grid or the
arc at a time. The ownership lives in net_monome.c, and the shape a
subclass has to satisfy lives in net_monome.h.

This script parses both files and reports the contract as data, with the
source line each rule was read from. It is a description, not a check --
the gate on it is exit_zero, because the point is to give the model an
accurate contract, not to judge the tree.

Usage:
    describe_focus.py [--repo ~/aleph]
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import aleph_source  # noqa: E402

HEADER_REL = os.path.join("apps", "bees", "src", "net_monome.h")
IMPL_REL = os.path.join("apps", "bees", "src", "net_monome.c")

# Each rule is a marker the implementation either contains or does not.
# A marker that is absent is reported as a hazard rather than silently
# dropped: the whole point is that the model should know the difference
# between "the tree does this" and "the tree does not do this".
RULES = [
    {
        "id": "focus_is_exclusive",
        "statement": "Only one operator holds focus. monomeOpFocus points at "
                     "the current holder.",
        "marker": "monomeOpFocus",
    },
    {
        "id": "steal_notifies_previous_holder",
        "statement": "Taking focus clears the previous holder's focus flag "
                     "before claiming it, unless the previous holder is "
                     "the same operator.",
        "marker": "monomeOpFocus != op_monome",
    },
    {
        "id": "scene_load_double_call",
        "statement": "set_focus is called twice on scene load (once at "
                     "init, once at unpickle). The second call must not "
                     "unset focus, so the steal check compares the "
                     "pointer rather than clearing unconditionally.",
        "marker": "called twice in a row on scene load",
    },
    {
        "id": "grid_handler_swap",
        "statement": "Claiming focus installs the operator's handler as the "
                     "device-level grid key handler.",
        "marker": "monome_grid_key_handler = op_monome->handler",
    },
    {
        "id": "arc_handler_swap",
        "statement": "Claiming focus installs the operator's handler as the "
                     "device-level ring encoder handler.",
        "marker": "monome_ring_enc_handler = op_monome->handler",
    },
    {
        "id": "led_buffer_swap",
        "statement": "Claiming focus points the device at the operator's LED "
                     "buffer, so the operator owns the display while it "
                     "holds focus.",
        "marker": "monomeLedBuffer = op_monome->opLedBuffer",
    },
    {
        "id": "release_restores_defaults",
        "statement": "Releasing focus restores the dummy handler and the "
                     "default LED buffer.",
        "marker": "dummyHandler",
    },
    {
        "id": "init_clears_led_buffer",
        "statement": "net_monome_init zeroes the operator's LED buffer, so "
                     "a subclass inherits a blank display.",
        "marker": "opLedBuffer[i] = 0",
    },
]


def read(path):
    try:
        with open(path, "r", errors="replace") as f:
            return f.read()
    except OSError:
        return ""


def find_line(lines, marker):
    for idx, line in enumerate(lines, 1):
        if marker in line:
            return idx
    return None


def parse_struct_fields(header_text):
    """The fields of the op_monome_t struct, in declaration order."""
    fields = []
    start = header_text.find("typedef struct _op_monome")
    if start == -1:
        return fields
    open_brace = header_text.find("{", start)
    close_brace = header_text.find("};", open_brace)
    if open_brace == -1 or close_brace == -1:
        return fields
    body = header_text[open_brace + 1:close_brace]
    for raw in body.split(";"):
        line = raw.strip()
        if not line or line.startswith("//") or line.startswith("/*"):
            continue
        line = line.split("//")[0].strip()
        if not line:
            continue
        parts = line.split()
        if len(parts) < 2:
            continue
        fields.append({"type": " ".join(parts[:-1]), "name": parts[-1]})
    return fields


def parse_globals(header_text):
    globals_ = []
    for line in header_text.splitlines():
        stripped = line.strip()
        if not stripped.startswith("extern "):
            continue
        if "(" in stripped:
            continue
        name = stripped.rstrip(";").split()[-1]
        globals_.append(name)
    return globals_


def parse_functions(header_text):
    functions = []
    for line in header_text.splitlines():
        stripped = line.strip()
        if "(" not in stripped or stripped.startswith("//"):
            continue
        if stripped.startswith("typedef"):
            continue
        name = stripped.split("(")[0].split()[-1]
        if name in ("extern", "void"):
            continue
        functions.append(name)
    seen = set()
    unique = []
    for fn in functions:
        if fn not in seen:
            seen.add(fn)
            unique.append(fn)
    return unique


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=aleph_source.DEFAULT_REPO)
    args = ap.parse_args()

    repo = os.path.abspath(os.path.expanduser(args.repo))
    header_path = os.path.join(repo, HEADER_REL)
    impl_path = os.path.join(repo, IMPL_REL)

    header_text = read(header_path)
    impl_text = read(impl_path)
    if not header_text or not impl_text:
        sys.stderr.write(
            "FAIL: could not read the monome focus sources\n"
            "  header=%s\n  impl=%s\n" % (header_path, impl_path))
        return 1

    header_lines = header_text.splitlines()
    impl_lines = impl_text.splitlines()

    rules = []
    hazards = []
    for rule in RULES:
        marker = rule["marker"]
        line = find_line(impl_lines, marker)
        if line is None:
            line = find_line(header_lines, marker)
            where = HEADER_REL
        else:
            where = IMPL_REL
        if line is None:
            hazards.append({
                "id": rule["id"],
                "statement": rule["statement"],
                "reason": "marker not found in the tree: %s" % marker,
            })
            continue
        rules.append({
            "id": rule["id"],
            "statement": rule["statement"],
            "evidence": "%s:%d" % (where, line),
        })

    out = {
        "schema": "aleph.focus-contract.v1",
        "repo": repo,
        "sources": {
            "header": HEADER_REL,
            "implementation": IMPL_REL,
        },
        "struct": {
            "name": "op_monome_t",
            "fields": parse_struct_fields(header_text),
        },
        "globals": parse_globals(header_text),
        "functions": parse_functions(header_text),
        "rules": rules,
        "hazards": hazards,
    }

    json.dump(out, sys.stdout, indent=2, sort_keys=True)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
