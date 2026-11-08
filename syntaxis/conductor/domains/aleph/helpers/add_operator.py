#!/usr/bin/env python3
"""Helper: add_operator

Apply the five-point operator-add recipe to an Aleph tree, mechanically.

THE RECIPE (README.md §6.2), in order:

  1. apps/bees/src/op.h        append the enum id  (APPEND ONLY -- the enum
                               is the scene's index space; reordering breaks
                               scene compatibility)
  2. apps/bees/src/op.c        append one initializer to userOpTypes[] and
                               one entry to op_registry[]
  3. apps/bees/src/ops/op_x.{h,c}
                               the implementation
  4. apps/bees/src/op_derived.h
                               include the new header
  5. apps/bees/config.mk       add the new source to the compiled list

WHY THE ORDER IS LOAD-BEARING

`op_registry[]` is INDEXED BY ENUM VALUE. Registry entry N must describe the
operator named by enum value N. So a new operator is appended to BOTH the
enum and the registry -- appending to the enum alone would shift every
later index, and appending to the registry alone would misalign it.

`NUM_USER_OP_TYPES` is `(numOpClasses - 4)`, so adding one enum member grows
the user-creatable array by one slot. The helper therefore appends exactly
one initializer to userOpTypes[], keeping the array the right length for the
new enum size.

THE FOUR EXCEPTED OPERATORS

`NUM_USER_OP_TYPES` excludes four operators from the user-creatable set
(eOpSwitch, eOpEnc, eOpAdc, eOpPreset). A new operator is user-creatable
unless `--system` is passed, in which case it is added to the enum and the
registry but NOT to userOpTypes -- and the excluded count in op.h must then
be raised to match.

WHAT THIS TOOL WILL NOT DO

It will not touch the canonical tree by accident: it requires an explicit
`--repo` and refuses to run against a tree it has not been pointed at. Use
`--dry-run` to see the plan without writing.

Usage:
    add_operator.py --repo DIR --enum eOpFoo --name FOO --source op_foo
                    [--system] [--dry-run] [--json]

Output: a JSON object on stdout (schema aleph.add-operator.v1), so the
conductor's `valid_json_output` gate can judge it.
"""
import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import aleph_source  # noqa: E402

OP_HEADER = "apps/bees/src/op.h"
OP_REGISTRY_C = "apps/bees/src/op.c"
OP_DERIVED_HEADER = "apps/bees/src/op_derived.h"
CONFIG_MK = "apps/bees/config.mk"

OPS_DIR = "apps/bees/src/ops"

HEADER_TEMPLATE = """#ifndef _op_{component}_H_
#define _op_{component}_H_

#include "types.h"
#include "op.h"

//--- op_{component}_t : {label}
typedef struct op_{component}_struct {{
  op_t super;
}} op_{component}_t;
void op_{component}_init(void* mem);

#endif // header guard
"""

SOURCE_TEMPLATE = """#include "net_protected.h"
#include "op_{component}.h"

//-------------------------------------------------
//---- external func define
void op_{component}_init(void* mem) {{
  op_{component}_t* self = (op_{component}_t*)mem;
  self->super.numInputs = 0;
  self->super.numOutputs = 0;
  self->super.type = {enum_id};
}}

//-------------------------------------------------
//---- static func define
"""


def _read(path):
    with open(path, "r") as f:
        return f.read()


def _write(path, text):
    with open(path, "w") as f:
        f.write(text)


def _match_brace(text, open_idx):
    """Index of the '}' matching the '{' at open_idx, or -1."""
    depth = 0
    for i in range(open_idx, len(text)):
        c = text[i]
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return i
    return -1


def _plan_enum(op_h_text, enum_id):
    """Append `enum_id` to the op_id_t enum. Returns (new_text, notes)."""
    m = re.search(r"typedef\s+enum\s*\{", op_h_text)
    if not m:
        raise SystemExit("ERROR: no enum found in op.h")
    # Find the enum whose tag is op_id_t.
    search_from = 0
    target = None
    for em in re.finditer(r"typedef\s+enum\s*\{", op_h_text):
        open_idx = op_h_text.index("{", em.end() - 1)
        close = _match_brace(op_h_text, open_idx)
        if close < 0:
            continue
        tail = op_h_text[close + 1:close + 80]
        if re.search(r"op_id_t", tail):
            target = (open_idx, close)
            break
    if not target:
        raise SystemExit("ERROR: op_id_t enum not found in op.h")
    open_idx, close = target
    body = op_h_text[open_idx + 1:close]
    # The sentinel `numOpClasses` must stay last: insert BEFORE it.
    sentinel = re.search(r"\n\s*numOpClasses\b[^,;]*", body)
    if sentinel:
        insert_at = sentinel.start()
        new_body = body[:insert_at] + "\n  %s," % enum_id + body[insert_at:]
    else:
        new_body = body.rstrip().rstrip(",") + ",\n  %s," % enum_id
    new_text = op_h_text[:open_idx + 1] + new_body + op_h_text[close:]
    return new_text, ["appended %s to the op_id_t enum (before the sentinel)" % enum_id]


def _plan_user_op_types(op_c_text, enum_id, add_to_user):
    """Append one initializer to userOpTypes[]. Returns (new_text, notes)."""
    if not add_to_user:
        return op_c_text, ["userOpTypes[] untouched (system operator)"]
    m = re.search(r"userOpTypes\s*\[[^\]]*\]\s*=\s*\{", op_c_text)
    if not m:
        raise SystemExit("ERROR: userOpTypes[] not found in op.c")
    open_idx = op_c_text.index("{", m.end() - 1)
    close = _match_brace(op_c_text, open_idx)
    if close < 0:
        raise SystemExit("ERROR: could not match the userOpTypes[] braces")
    body = op_c_text[open_idx + 1:close]
    # Append after the last initializer, preserving the trailing comma style.
    stripped = body.rstrip()
    if stripped.endswith(","):
        new_body = stripped + "\n  %s," % enum_id + "\n"
    else:
        new_body = stripped + ",\n  %s," % enum_id + "\n"
    new_text = op_c_text[:open_idx + 1] + new_body + op_c_text[close:]
    return new_text, ["appended %s to userOpTypes[]" % enum_id]


def _plan_registry(op_c_text, display_name, component):
    """Append one descriptor to op_registry[]. Returns (new_text, notes)."""
    m = re.search(r"op_registry\s*\[[^\]]*\]\s*=\s*\{", op_c_text)
    if not m:
        raise SystemExit("ERROR: op_registry[] not found in op.c")
    open_idx = op_c_text.index("{", m.end() - 1)
    close = _match_brace(op_c_text, open_idx)
    if close < 0:
        raise SystemExit("ERROR: could not match the op_registry[] braces")
    body = op_c_text[open_idx + 1:close]
    stripped = body.rstrip()
    entry = (
        "\n  {\n"
        "    .name = \"%s\",\n"
        "    .size = sizeof(op_%s_t),\n"
        "    .init = &op_%s_init,\n"
        "    .deinit = NULL\n"
        "  }"
    ) % (display_name, component, component)
    if stripped.endswith(","):
        new_body = stripped + entry + ",\n"
    else:
        new_body = stripped + "," + entry + ",\n"
    new_text = op_c_text[:open_idx + 1] + new_body + op_c_text[close:]
    return new_text, ["appended the op_registry[] descriptor for %s" % component]


def _plan_derived(derived_text, component):
    """Insert the new header include, alphabetically. Returns (new_text, notes)."""
    inc = '#include "ops/op_%s.h"' % component
    if inc in derived_text:
        return derived_text, ["op_derived.h already includes %s" % inc]
    includes = list(re.finditer(r'#include\s+"ops/(op_[A-Za-z0-9_]+)\.h"', derived_text))
    if not includes:
        raise SystemExit("ERROR: no operator includes found in op_derived.h")
    # Alphabetical insert: find the first include whose name sorts after ours.
    target = None
    for m in includes:
        if m.group(1) > "op_%s" % component:
            target = m.start()
            break
    if target is None:
        target = includes[-1].end()
        new_text = derived_text[:target] + "\n" + inc + derived_text[target:]
    else:
        new_text = derived_text[:target] + inc + "\n" + derived_text[target:]
    return new_text, ["added %s to op_derived.h" % inc]


def _plan_config(config_text, component):
    """Add the source to the CSRCS list. Returns (new_text, notes).

    The list is a makefile continuation: every line ends with a backslash,
    and the LAST entry of the whole CSRCS block carries the backslash too.
    A new entry therefore has to be inserted as a WHOLE LINE, keeping its
    own trailing backslash and leaving the previous line's backslash
    exactly where it was. Appending a backslash to a line that already
    ends with one produces `... \\` -- a line continuation that ends the
    block and leaves make reading the next line as a separate rule. That
    silently drops sources from the build, so the insertion is done on
    line boundaries.
    """
    source_rel = "$(APP_DIR)/src/ops/op_%s.c" % component
    if source_rel in config_text:
        return config_text, ["config.mk already compiles op_%s.c" % component]
    m = re.search(r"CSRCS\s*\+=\s*\\\s*\n", config_text)
    if not m:
        raise SystemExit("ERROR: no 'CSRCS +=' block found in config.mk")
    block_start = m.end()

    # The CSRCS block runs until a line that does not continue.
    block_end = len(config_text)
    pos = block_start
    while pos < len(config_text):
        nl = config_text.find("\n", pos)
        if nl < 0:
            block_end = len(config_text)
            break
        line = config_text[pos:nl]
        block_end = nl + 1
        if not line.rstrip().endswith("\\"):
            break
        pos = nl + 1

    block = config_text[block_start:block_end]
    entries = list(re.finditer(r"\$\(APP_DIR\)/src/ops/(op_[A-Za-z0-9_]+)\.c", block))
    if not entries:
        raise SystemExit("ERROR: no operator sources found in the CSRCS block")

    # Alphabetical insert: before the first entry that sorts after ours.
    target = None
    for em in entries:
        if em.group(1) > "op_%s" % component:
            target = em.start()
            break

    if target is not None:
        # Insert a whole line before the target entry.
        line_start = block.rfind("\n", 0, target) + 1
        new_line = "\t" + source_rel + " \\\n"
        new_block = block[:line_start] + new_line + block[line_start:]
    else:
        # Append after the LAST ops/ entry: insert at the start of the
        # following line so the previous line keeps its own backslash.
        last = entries[-1]
        line_end = block.find("\n", last.end())
        if line_end < 0:
            line_end = len(block)
        else:
            line_end += 1
        new_line = "\t" + source_rel + " \\\n"
        new_block = block[:line_end] + new_line + block[line_end:]

    new_text = config_text[:block_start] + new_block + config_text[block_end:]
    return new_text, ["added %s to the config.mk CSRCS list" % source_rel]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True,
                    help="Aleph source tree to edit (required; nothing else is touched)")
    ap.add_argument("--enum", required=True, dest="enum_id",
                    help="enum id, e.g. eOpFoo")
    ap.add_argument("--name", required=True, dest="display_name",
                    help="registry display label, e.g. FOO")
    ap.add_argument("--source", required=True, dest="component",
                    help="component base name, e.g. op_foo")
    ap.add_argument("--system", action="store_true",
                    help="add as a system operator (not user-creatable)")
    ap.add_argument("--dry-run", nargs="?", const="true", default="false",
                    help="plan the edit without writing anything")
    ap.add_argument("--json", action="store_true",
                    help="emit JSON (always on; accepted for explicitness)")
    args = ap.parse_args()

    dry_run = str(args.dry_run).lower() in ("1", "true", "yes", "on")

    repo = os.path.abspath(os.path.expanduser(args.repo))
    if not os.path.isdir(repo):
        print("ERROR: no such directory: %s" % repo, file=sys.stderr)
        return 2

    enum_id = args.enum_id
    component = args.component
    if not re.match(r"^eOp[A-Za-z0-9_]+$", enum_id):
        print("ERROR: enum id %r is not an eOp... identifier" % enum_id,
              file=sys.stderr)
        return 2
    # The component may be given as "foo" or "op_foo"; the file names and
    # the identifiers are always op_<base>. Normalising here means every
    # later step uses one spelling, and "op_foo" cannot become "op_op_foo".
    if component.startswith("op_"):
        component = component[3:]
    if not re.match(r"^[a-z0-9_]+$", component):
        print("ERROR: source %r is not a valid component name" % component,
              file=sys.stderr)
        return 2

    paths = {
        "op_h": os.path.join(repo, OP_HEADER),
        "op_c": os.path.join(repo, OP_REGISTRY_C),
        "op_derived": os.path.join(repo, OP_DERIVED_HEADER),
        "config_mk": os.path.join(repo, CONFIG_MK),
    }
    for key, path in paths.items():
        if not os.path.exists(path):
            print("ERROR: not an Aleph source tree: missing %s"
                  % os.path.relpath(path, repo), file=sys.stderr)
            return 2

    # -- refuse a duplicate, and report what the tree already knows.
    model = aleph_source.parse_operator_model(repo)
    if enum_id in set(model.get("enum_ids") or []):
        print("ERROR: %s is already in the op_id_t enum" % enum_id,
              file=sys.stderr)
        return 3
    if component in set(model.get("on_disk_sources") or []):
        print("ERROR: %s.c already exists on disk" % component, file=sys.stderr)
        return 3

    notes = []
    plan = {}

    # 1. op.h
    op_h_text = _read(paths["op_h"])
    plan["op_h"], n = _plan_enum(op_h_text, enum_id)
    notes += n

    # 2. op.c -- userOpTypes[] then op_registry[]
    op_c_original = _read(paths["op_c"])
    op_c_text, n = _plan_user_op_types(op_c_original, enum_id, not args.system)
    notes += n
    op_c_text, n = _plan_registry(op_c_text, args.display_name, component)
    notes += n
    plan["op_c"] = op_c_text

    # 3. the implementation, if it does not exist yet
    ops_dir = os.path.join(repo, OPS_DIR)
    hdr_rel = "%s/op_%s.h" % (OPS_DIR, component)
    src_rel = "%s/op_%s.c" % (OPS_DIR, component)
    hdr_abs = os.path.join(repo, hdr_rel)
    src_abs = os.path.join(repo, src_rel)
    created = []
    if not os.path.exists(src_abs):
        plan["__new_source__"] = SOURCE_TEMPLATE.format(
            component=component, enum_id=enum_id)
        created.append(src_rel)
        notes.append("created %s (a stub -- replace the body with the "
                     "real implementation)" % src_rel)
    if not os.path.exists(hdr_abs):
        plan["__new_header__"] = HEADER_TEMPLATE.format(
            component=component, label=args.display_name)
        created.append(hdr_rel)
        notes.append("created %s" % hdr_rel)

    # 4. op_derived.h
    derived_text = _read(paths["op_derived"])
    plan["op_derived"], n = _plan_derived(derived_text, component)
    notes += n

    # 5. config.mk
    config_text = _read(paths["config_mk"])
    plan["config_mk"], n = _plan_config(config_text, component)
    notes += n

    changed_files = []
    if plan["op_h"] != op_h_text:
        changed_files.append(OP_HEADER)
    if plan["op_c"] != op_c_original:
        changed_files.append(OP_REGISTRY_C)
    if plan["op_derived"] != derived_text:
        changed_files.append(OP_DERIVED_HEADER)
    if plan["config_mk"] != config_text:
        changed_files.append(CONFIG_MK)
    changed_files += created

    # -- write phase
    if not dry_run:
        _write(paths["op_h"], plan["op_h"])
        _write(paths["op_c"], plan["op_c"])
        _write(paths["op_derived"], plan["op_derived"])
        _write(paths["config_mk"], plan["config_mk"])
        if "__new_header__" in plan:
            os.makedirs(os.path.dirname(hdr_abs), exist_ok=True)
            _write(hdr_abs, plan["__new_header__"])
        if "__new_source__" in plan:
            os.makedirs(os.path.dirname(src_abs), exist_ok=True)
            _write(src_abs, plan["__new_source__"])

    out = {
        "schema": "aleph.add-operator.v1",
        "repo": repo,
        "dry_run": dry_run,
        "enum_id": enum_id,
        "display_name": args.display_name,
        "component": component,
        "system": bool(args.system),
        "changed_files": changed_files,
        "steps": notes,
    }
    json.dump(out, sys.stdout, indent=2, sort_keys=True)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
