#!/usr/bin/env python3
"""Shared Aleph/BEES source model for the `aleph` conductor domain's gates.

Everything here is derived by parsing the Aleph source tree. Nothing is
hardcoded from a table, because the tree is the thing being validated: a
gate that quotes yesterday's numbers cannot tell "the tree changed" apart
from "the gate is stale".

The baseline file (../baseline/aleph-baseline.json) records what the tree
looked like at a known commit. Gates compare *observed* against *baseline* so
that a pre-existing quirk (the Aleph tree has several) does not fail a
pristine checkout, while a newly-introduced drift does fail.

The parser is deliberately tolerant. The Aleph tree carries three copies of
the event enum -- canonical (libavr32/src/events.h), simulator
(utils/avr32_sim/src/event_types.h) and bootloader
(utils/avr32_boot/src/event_types.h) -- and they disagree by design: the
simulator grew monome tilt/ring events the firmware never had, and the
canonical enum carries events the simulator dropped. Disagreement is
recorded and compared, never judged in isolation.
"""
import os
import re
from pathlib import Path

DEFAULT_REPO = os.path.expanduser("~/aleph")

# The make runs in apps/bees. Every path in the makefiles is relative to
# that directory, and VPATH points at libavr32/asf for the library sources.
MAKE_CWD = "apps/bees"
VPATH_REL = "libavr32/asf"

# ---------------------------------------------------------------- parsing


def strip_comments(text):
    """Remove C comments, preserving string and character literals."""
    out = []
    i = 0
    n = len(text)
    while i < n:
        c = text[i]
        if c == "/" and i + 1 < n and text[i + 1] == "*":
            j = text.find("*/", i + 2)
            i = n if j < 0 else j + 2
            continue
        if c == "/" and i + 1 < n and text[i + 1] == "/":
            j = text.find("\n", i)
            i = n if j < 0 else j
            continue
        if c in ('"', "'"):
            quote = c
            out.append(c)
            i += 1
            while i < n:
                out.append(text[i])
                if text[i] == "\\" and i + 1 < n:
                    out.append(text[i + 1])
                    i += 2
                    continue
                if text[i] == quote:
                    i += 1
                    break
                i += 1
            continue
        out.append(c)
        i += 1
    return "".join(out)


def _match_brace(text, open_idx):
    """Index of the '}' matching the '{' at open_idx, or -1."""
    depth = 0
    i = open_idx
    n = len(text)
    while i < n:
        c = text[i]
        if c in ('"', "'"):
            quote = c
            i += 1
            while i < n:
                if text[i] == "\\":
                    i += 2
                    continue
                if text[i] == quote:
                    break
                i += 1
        elif c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return -1


def iter_typedef_enums(text):
    """Yield (tag, body) for every `typedef enum { ... } TAG;` in text."""
    for m in re.finditer(r"typedef\s+enum\b", text):
        i = m.end()
        while i < len(text) and text[i].isspace():
            i += 1
        if i >= len(text) or text[i] != "{":
            continue
        close = _match_brace(text, i)
        if close < 0:
            continue
        body = text[i + 1:close]
        rest = text[close + 1:]
        tm = re.match(r"\s*([A-Za-z_][A-Za-z0-9_]*)\s*;", rest)
        if tm:
            yield tm.group(1), body


def enum_entries(body):
    """Every enum member in declaration order, duplicates preserved.

    Each entry is reduced to its bare identifier: `kEventFoo = 3` becomes
    `kEventFoo`. Empty entries (from a trailing comma) are dropped.
    """
    out = []
    for raw in body.split(","):
        tok = raw.strip()
        if not tok:
            continue
        # Strip an explicit value assignment.
        tok = tok.split("=")[0].strip()
        m = re.match(r"^([A-Za-z_][A-Za-z0-9_]*)", tok)
        if m:
            out.append(m.group(1))
    return out


def enum_tokens(body, prefix):
    """Ordered identifiers with the given prefix, duplicates preserved."""
    pat = re.compile(r"\b(" + re.escape(prefix) + r"[A-Za-z0-9_]*)\b")
    return pat.findall(body)


def enum_sentinel(entries, prefix):
    """The enum's trailing count sentinel, detected independently.

    The sentinel is *not* required to share the member prefix -- `numOpClasses`
    sits at the end of the `eOp*` enum and `kNumEvents` at the end of the
    `kEvent*` boot enum. Looking for the sentinel by prefix would find
    nothing, which is how a previous version of this parser silently lost
    it.

    Rule: the sentinel is the last entry that does not match the prefix.
    If every entry matches, there is no sentinel.
    """
    for tok in reversed(entries):
        if not tok.startswith(prefix):
            return tok
    return None


def find_enum(text, tag, prefix):
    """(tokens, sentinel) for the enum with the given tag name."""
    for etag, body in iter_typedef_enums(text):
        if etag != tag:
            continue
        entries = enum_entries(body)
        sentinel = enum_sentinel(entries, prefix)
        if sentinel is not None:
            entries = [e for e in entries if e != sentinel]
        return enum_tokens(body, prefix), sentinel
    return None, None


def read_text(path):
    try:
        return Path(path).read_text(errors="replace")
    except OSError:
        return ""


# ------------------------------------------------------- operator system


def parse_operator_type_assignments(repo=DEFAULT_REPO):
    """Each operator source's enum id, read from its `.type =` assignment.

    The registry's `.name` field is a DISPLAY LABEL -- "SW", "ENC", "ADD"
    -- not an enum id. The only place an operator's true enum id lives is
    the implementation source, in the struct initialiser that sets
    `.type = eOp...`:

        sw->super.type = eOpSwitch;

    So the id is read from the source, not guessed from the label and not
    assumed from position. A source whose assignment count is not exactly
    one is reported in the diagnostics instead of being silently skipped.

    Returns (assignments, diagnostics):
      assignments: {source_stem: enum_id} for sources with exactly one
                   `.type = eOp...` assignment.
      diagnostics: {source_stem: {assignment_count, enum_ids, unique}}.
    """
    ops_dir = Path(repo) / "apps" / "bees" / "src" / "ops"
    assignments = {}
    diagnostics = {}
    if not ops_dir.is_dir():
        return assignments, diagnostics
    for path in sorted(ops_dir.glob("op_*.c")):
        src = strip_comments(read_text(path))
        found = re.findall(r"\.type\s*=\s*(eOp[A-Za-z0-9_]+)\b", src)
        unique = sorted(set(found))
        diagnostics[path.stem] = {
            "assignment_count": len(found),
            "enum_ids": unique,
            "unique": len(unique),
        }
        if len(unique) == 1:
            assignments[path.stem] = unique[0]
    return assignments, diagnostics


def operator_enum_token_diagnostics(repo=DEFAULT_REPO):
    """Reproducible counts of the `eOp*` tokens in op.h.

    A naive whole-file regex over op.h disagrees with the canonical
    operator count, for two independent reasons, and both are easy to
    mistake for a broken parser:

      1. op.h declares TWO enums whose members share the `eOp` prefix:
         `op_id_t` (the operators) and `op_flag_t` (the flags).
      2. the `op_id_t` body still carries two commented-out members,
         `eOpMidiBend` and `eOpMidiTouch`.

    The canonical count is the comment-stripped `op_id_t` body. The raw
    numbers are reported alongside it so a reader who runs a naive scan
    can see exactly where the extra tokens come from, instead of
    assuming the parser is wrong.
    """
    op_h_path = Path(repo) / "apps" / "bees" / "src" / "op.h"
    raw = read_text(op_h_path)
    stripped = strip_comments(raw)
    pat = re.compile(r"\beOp[A-Za-z0-9_]*\b")

    def counts(text):
        toks = pat.findall(text)
        return len(toks), len(set(toks))

    raw_total, raw_unique = counts(raw)
    strip_total, strip_unique = counts(stripped)

    per_tag = {}
    for tag, body in iter_typedef_enums(raw):
        total, unique = counts(body)
        per_tag[tag] = {"raw_total": total, "raw_unique": unique}
    for tag, body in iter_typedef_enums(stripped):
        total, unique = counts(body)
        entry = per_tag.setdefault(tag, {})
        entry["stripped_total"] = total
        entry["stripped_unique"] = unique

    # Tokens that appear in a raw enum body but not in its comment-stripped
    # body: members that only exist inside comments.
    comment_only = {}
    for tag in ("op_id_t", "op_flag_t"):
        raw_body = None
        for t, body in iter_typedef_enums(raw):
            if t == tag:
                raw_body = body
                break
        strip_body = None
        for t, body in iter_typedef_enums(stripped):
            if t == tag:
                strip_body = body
                break
        if raw_body is None or strip_body is None:
            continue
        comment_only[tag] = sorted(
            set(pat.findall(raw_body)) - set(pat.findall(strip_body)))

    return {
        "whole_file_raw_total": raw_total,
        "whole_file_raw_unique": raw_unique,
        "whole_file_stripped_total": strip_total,
        "whole_file_stripped_unique": strip_unique,
        "per_tag": per_tag,
        "comment_only_tokens": comment_only,
    }


def parse_operator_model(repo=DEFAULT_REPO):
    """Everything the symbol gate needs to know about the operator system.

    The contract being checked is positional: `op_registry[]` is indexed by
    the `op_id_t` enum, so registry entry N must describe the operator named
    by enum value N. Four things must agree for that to hold:

      * the `op_id_t` enum in op.h          (the index space)
      * `op_registry[]` in op.c             (one descriptor per index)
      * `config.mk`                        (the .c file that gets compiled)
      * `op_derived.h`                     (the .h that gets included)

    A new operator that misses any one of them still compiles -- it simply
    has no registry entry, or is compiled but never included, or is included
    but never compiled. Those are the failures this gate exists to catch.
    """
    repo = Path(repo)
    op_h_path = repo / "apps" / "bees" / "src" / "op.h"
    op_c_path = repo / "apps" / "bees" / "src" / "op.c"
    op_h = strip_comments(read_text(op_h_path))
    op_c = strip_comments(read_text(op_c_path))

    # -- enum: eOp* identifiers of the op_id_t enum only (not op_flag_t) --
    ids, sentinel = find_enum(op_h, "op_id_t", "eOp")
    ids = ids or []
    num_op_classes = len(ids)  # the sentinel's value == count of members

    # -- registry: entries in declaration order --
    registry = []
    m = re.search(r"op_registry\s*\[\s*numOpClasses\s*\]\s*=\s*\{", op_c)
    if m:
        open_idx = op_c.index("{", m.end() - 1)
        close = _match_brace(op_c, open_idx)
        body = op_c[open_idx + 1:close] if close > 0 else ""
        names = re.findall(r'\.name\s*=\s*"([^"]*)"', body)
        sizes = re.findall(r"\.size\s*=\s*sizeof\(\s*([A-Za-z0-9_]+)\s*\)", body)
        inits = re.findall(r"\.init\s*=\s*&?([A-Za-z0-9_]+)", body)
        deinits = re.findall(r"\.deinit\s*=\s*(NULL|&?[A-Za-z0-9_]+)", body)
        count = min(len(names), len(sizes), len(inits))
        for i in range(count):
            registry.append({
                "index": i,
                "name": names[i],
                "size_type": sizes[i],
                "init": inits[i],
                "deinit": deinits[i] if i < len(deinits) else None,
            })

    # -- userOpTypes: the user-creatable subset, in declaration order.
    #    Duplicates are real (the compiler warns about exactly three excess
    #    elements) so they must be preserved, not collapsed.
    user_list = []
    um = re.search(r"userOpTypes\s*\[\s*NUM_USER_OP_TYPES\s*\]\s*=\s*\{", op_c)
    if um:
        open_idx = op_c.index("{", um.end() - 1)
        close = _match_brace(op_c, open_idx)
        body = op_c[open_idx + 1:close] if close > 0 else ""
        user_list = enum_tokens(body, "eOp")

    # -- NUM_USER_OP_TYPES: `#define NUM_USER_OP_TYPES (numOpClasses - 4)`.
    #    The macro is an expression, not a literal, so its *value* depends on
    #    the enum. Evaluating it needs numOpClasses, hence the ordering.
    num_user = None
    excluded_count = None
    nm = re.search(r"#define\s+NUM_USER_OP_TYPES\s+(.+)", read_text(op_h_path))
    if nm:
        expr = nm.group(1).strip()
        em = re.search(r"numOpClasses\s*-\s*(\d+)", expr)
        if em:
            excluded_count = int(em.group(1))
            num_user = num_op_classes - excluded_count

    user_set = set(user_list)
    excluded_ops = [t for t in ids if t not in user_set]

    # -- config.mk: which operator sources are compiled --
    cfg = read_text(repo / "apps" / "bees" / "config.mk")
    cfg_sources = re.findall(r"\$\(APP_DIR\)/src/ops/(op_[A-Za-z0-9_]+)\.c", cfg)

    # -- op_derived.h: which operator headers are included --
    od = strip_comments(read_text(repo / "apps" / "bees" / "src" / "op_derived.h"))
    od_includes = re.findall(r'#include\s+"ops/(op_[A-Za-z0-9_]+)\.h"', od)

    # -- on-disk operator sources --
    ops_dir = repo / "apps" / "bees" / "src" / "ops"
    on_disk = sorted(p.stem for p in ops_dir.glob("op_*.c")) if ops_dir.is_dir() else []

    # -- map registry index -> source file via the init function --
    # The .size field names a struct, not a file, and does not always match
    # the file's basename (eOpMonomeGridClassic uses op_mgrid_classic_t but
    # lives in op_monome_grid_classic.c). The init function is the reliable
    # link: it is defined in exactly one operator source.
    init_to_source = {}
    for stem in on_disk:
        src = strip_comments(read_text(ops_dir / (stem + ".c")))
        for fm in re.finditer(r"\b([A-Za-z0-9_]*_init)\s*\(", src):
            fname = fm.group(1)
            init_to_source.setdefault(fname, stem)

    for entry in registry:
        entry["source"] = init_to_source.get(entry["init"])

    # -- resolve each registry entry's true enum id --
    # The registry's `.name` is a DISPLAY LABEL ("SW", "ENC"), not an enum
    # id ("eOpSwitch", "eOpEnc"). The true id lives in the implementation
    # source, in the struct initialiser that sets `.type = eOp...`.
    # Resolving it through the source makes the mapping evidence-based
    # instead of positional-by-assumption, and lets the gate assert that
    # what the source declares and what the position implies agree.
    type_assignments, type_diagnostics = parse_operator_type_assignments(repo)
    for entry in registry:
        src = entry.get("source")
        entry["enum_id"] = type_assignments.get(src) if src else None
        idx = entry.get("index")
        entry["enum_id_positional"] = (
            ids[idx] if isinstance(idx, int) and 0 <= idx < len(ids) else None)
        entry["enum_id_matches_position"] = (
            entry["enum_id"] is not None
            and entry["enum_id"] == entry["enum_id_positional"])

    registry_enum_ids = [e["enum_id"] for e in registry if e.get("enum_id")]
    registry_enum_id_unresolved = [
        e["name"] for e in registry if not e.get("enum_id")]
    registry_enum_id_position_mismatches = [
        {
            "index": e["index"],
            "name": e["name"],
            "resolved": e.get("enum_id"),
            "positional": e.get("enum_id_positional"),
        }
        for e in registry if not e.get("enum_id_matches_position")
    ]

    cfg_set = set(cfg_sources)
    inc_set = set(od_includes)

    return {
        "enum_ids": ids,
        "enum_count": len(ids),
        "enum_sentinel": sentinel,
        "num_op_classes": num_op_classes,
        "registry": registry,
        "registry_count": len(registry),
        "registry_enum_ids": registry_enum_ids,
        "registry_enum_ids_resolved": len(registry_enum_ids),
        "registry_enum_id_unresolved": registry_enum_id_unresolved,
        "registry_enum_id_position_mismatches":
            registry_enum_id_position_mismatches,
        "operator_type_assignments": type_diagnostics,
        "enum_token_diagnostics": operator_enum_token_diagnostics(repo),
        "user_op_types": user_list,
        "user_op_types_initializers": len(user_list),
        "user_op_types_unique": len(user_set),
        "num_user_op_types": num_user,
        "excluded_operator_count": excluded_count,
        "excluded_operators": excluded_ops,
        "config_mk_sources": cfg_sources,
        "config_mk_source_count": len(cfg_sources),
        "op_derived_includes": od_includes,
        "op_derived_include_count": len(od_includes),
        "op_derived_unique_count": len(inc_set),
        "on_disk_sources": on_disk,
        "on_disk_count": len(on_disk),
        "compiled_not_included": sorted(cfg_set - inc_set),
        "included_not_compiled": sorted(inc_set - cfg_set),
        "on_disk_not_compiled": sorted(set(on_disk) - cfg_set),
        "compiled_not_on_disk": sorted(cfg_set - set(on_disk)),
    }


# --------------------------------------------------------- event system


def _handler_table(events_c):
    """Parse the app_event_handlers[] declaration.

    The real declaration carries a parameter list after the bracket, which a
    naive `\\[...\\]\\s*=` pattern silently fails to match:

        void (*app_event_handlers[kNumEventTypes])(s32 data) = { handler_Ignore };

    It initialises element 0 only; every other slot stays NULL.
    """
    table = {
        "declared_size": None,
        "initialized_element": None,
        "initializer_count": 0,
        "declaration_found": False,
    }
    m = re.search(
        r"void\s*\(\s*\*\s*app_event_handlers\s*\[\s*([A-Za-z0-9_]+)\s*\]\s*\)"
        r"\s*(?:\([^)]*\))?\s*=\s*\{([^}]*)\}", events_c)
    if not m:
        return table
    table["declaration_found"] = True
    table["declared_size"] = m.group(1)
    init_text = m.group(2).strip()
    table["initializer_count"] = len(
        [t for t in init_text.split(",") if t.strip()])
    if init_text:
        table["initialized_element"] = init_text.split(",")[0].strip()
    return table


def _posted_events_in_file(path):
    """Event types posted from one translation unit.

    `event_post()` takes a pointer, not a type, so the type has to be
    recovered from the variable's assignment. For each call site the nearest
    preceding assignment to that variable wins:

        event_t e = { .type = kEventAppCustom, ... };
        event_post(&e);

        e.type = kEventSerial;
        event_post(&e);
    """
    text = strip_comments(read_text(path))
    out = {}
    for pm in re.finditer(r"event_post\s*\(\s*&?\s*([A-Za-z_][A-Za-z0-9_]*)\s*\)",
                          text):
        var = pm.group(1)
        before = text[:pm.start()]
        found = None
        # `var.type = kEventX;`
        am = re.search(
            r"\b" + re.escape(var) + r"\s*\.\s*type\s*=\s*(kEvent[A-Za-z0-9_]*)",
            before)
        if am:
            found = am.group(1)
        else:
            # `event_t var = { .type = kEventX, ... };`
            dm = re.search(
                r"event_t\s+" + re.escape(var) + r"\s*=\s*\{([^}]*)\}", before)
            if dm:
                tm = re.search(r"\.\s*type\s*=\s*(kEvent[A-Za-z0-9_]*)", dm.group(1))
                if tm:
                    found = tm.group(1)
        if found:
            out.setdefault(found, set()).add(str(path))
    return out


def _assigned_handlers_in_file(path):
    """Event types assigned a handler in one translation unit."""
    text = strip_comments(read_text(path))
    out = {}
    for am in re.finditer(
            r"app_event_handlers\s*\[\s*(kEvent[A-Za-z0-9_]*)\s*\]\s*=\s*&?([A-Za-z0-9_]+)",
            text):
        out.setdefault(am.group(1), set()).add(am.group(2))
    return out


def parse_event_model(repo=DEFAULT_REPO, compiled_sources=None):
    """The three event enums plus the handler table's actual contents.

    `app_event_handlers[]` is declared in libavr32/src/events.c as

        void (*app_event_handlers[kNumEventTypes])(s32 data) = { handler_Ignore };

    which initialises element 0 and leaves every other element NULL. The
    table is indexed by the event enum, so a posted event whose slot is still
    NULL is a null-pointer call. That is the contract the event gate checks.

    When `compiled_sources` is supplied, the posted/assigned scan is
    restricted to the translation units the BEES build actually compiles.
    A whole-tree scan reports violations that belong to code the firmware
    never links -- the simulator and the bootloader have their own event
    enums, and the canonical enum names events that only the uncompiled
    `libavr32/src/init_*.c` files post.
    """
    repo = Path(repo)
    canon_h = strip_comments(read_text(repo / "libavr32" / "src" / "events.h"))
    sim_h = strip_comments(
        read_text(repo / "utils" / "avr32_sim" / "src" / "event_types.h"))
    boot_h = strip_comments(
        read_text(repo / "utils" / "avr32_boot" / "src" / "event_types.h"))

    canonical, canon_sentinel = find_enum(canon_h, "etype", "kEvent")
    sim, sim_sentinel = find_enum(sim_h, "etype", "kEvent")
    boot, boot_sentinel = find_enum(boot_h, "eEventType", "kEvent")

    canonical = canonical or []
    sim = sim or []
    boot = boot or []

    events_c = read_text(repo / "libavr32" / "src" / "events.c")
    table = _handler_table(events_c)

    if compiled_sources is None:
        scan_files = _source_files(repo)
        scope = "tree"
    else:
        scan_files = [Path(p) for p in compiled_sources]
        scope = "compiled"

    assigned = {}
    for path in scan_files:
        for ev, handlers in _assigned_handlers_in_file(path).items():
            assigned.setdefault(ev, set()).update(handlers)

    posted = {}
    for path in scan_files:
        for ev, where in _posted_events_in_file(path).items():
            posted.setdefault(ev, set()).update(where)

    canon_set = set(canonical)
    sim_set = set(sim)
    boot_set = set(boot)

    return {
        "scope": scope,
        "scanned_file_count": len(scan_files),
        "canonical": canonical,
        "canonical_count": len(canonical),
        "canonical_sentinel": canon_sentinel,
        "sim": sim,
        "sim_count": len(sim),
        "sim_sentinel": sim_sentinel,
        "boot": boot,
        "boot_count": len(boot),
        "boot_sentinel": boot_sentinel,
        "sim_only": sorted(sim_set - canon_set),
        "canonical_only": sorted(canon_set - sim_set),
        "boot_only": sorted(boot_set - canon_set),
        "boot_missing": sorted(canon_set - boot_set),
        "table": table,
        "assigned": {k: sorted(v) for k, v in sorted(assigned.items())},
        "assigned_count": len(assigned),
        "posted": {k: sorted(v) for k, v in sorted(posted.items())},
        "posted_count": len(posted),
        "posted_without_handler": sorted(
            e for e in posted if e not in assigned),
    }


def _source_files(repo):
    """Every .c/.h file in the directories the firmware is built from."""
    repo = Path(repo)
    roots = [
        repo / "apps" / "bees" / "src",
        repo / "avr32" / "src",
        repo / "libavr32" / "src",
        repo / "common",
    ]
    out = []
    for root in roots:
        if not root.is_dir():
            continue
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if d not in (".git",)]
            for fn in filenames:
                if fn.endswith((".c", ".h")):
                    out.append(Path(dirpath) / fn)
    return sorted(out)


# ------------------------------------------------- compiled source set


def _make_vars(text):
    """Simple `NAME = value` assignments from a makefile fragment."""
    out = {}
    for line in text.splitlines():
        m = re.match(r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*[:+?]?=\s*(.*?)\s*$", line)
        if m:
            out[m.group(1)] = m.group(2)
    return out


def _expand(value, variables, depth=0):
    """Expand $(NAME) references using `variables`, repeatedly.

    Expansion has to iterate: `APP_DIR` is defined as `../../apps/$(APP)`,
    so one pass leaves an unexpanded `$(APP)` behind. The loop runs until the
    value stops changing, bounded so a self-referential definition cannot
    hang the gate.
    """
    for _ in range(10):
        def sub(m):
            name = m.group(1) or m.group(2)
            return variables.get(name, m.group(0))

        expanded = re.sub(
            r"\$\(([A-Za-z_][A-Za-z0-9_]*)\)|\$\{([A-Za-z_][A-Za-z0-9_]*)\}",
            sub, value)
        if expanded == value:
            break
        value = expanded
    return value


def _csrcs_block(text, varname):
    """Every source path assigned to `varname` via `+=` / `=` blocks."""
    out = []
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        m = re.match(r"^\s*" + re.escape(varname) + r"\s*\+?=\s*(.*)$", lines[i])
        if not m:
            i += 1
            continue
        chunk = m.group(1)
        while chunk.rstrip().endswith("\\"):
            chunk = chunk.rstrip()[:-1]
            i += 1
            if i >= len(lines):
                break
            chunk += " " + lines[i]
        for tok in chunk.split():
            if tok.startswith("#"):
                break
            out.append(tok)
        i += 1
    return out


def parse_compiled_sources(repo=DEFAULT_REPO):
    """Translation units the BEES build actually compiles.

    Assembled from the makefiles that feed CSRCS/ASSRCS, with the same
    variable expansion and the same VPATH search make performs:

      * `apps/bees/Makefile` sets PRJ_PATH (the VPATH) and includes the ASF
        makefile, which includes `config.mk` from the current directory.
      * `apps/bees/config.mk` sets APP, includes `../aleph_avr32_config.mk`
        (LIB_AVR32, ALEPH_COMMON, ALEPH_AVR32, APP_DIR) and then
        `../aleph_avr32_src.mk`, then adds the application sources.
      * `apps/aleph_avr32_src.mk` adds the libavr32 and aleph AVR32 sources.

    Paths are relative to the make working directory (`apps/bees`). A path
    that does not exist there is looked up in the VPATH directory
    (`libavr32/asf`) -- which is how `$(LIB_AVR32)src/events.c` resolves to
    `libavr32/src/events.c`.

    Reading this from the makefiles rather than from a build log keeps the
    gate usable without a Docker build, which the 15-second gate timeout
    requires.
    """
    repo = Path(repo)
    make_cwd = repo / MAKE_CWD
    vpath = repo / VPATH_REL

    variables = {}
    variables.update(_make_vars(
        read_text(repo / "apps" / "aleph_avr32_config.mk")))
    variables.update(_make_vars(
        read_text(repo / "apps" / "bees" / "config.mk")))
    variables["PRJ_PATH"] = VPATH_REL.replace("libavr32/asf", "../../libavr32/asf")
    variables["APP"] = variables.get("APP", "bees")

    src_mk = read_text(repo / "apps" / "aleph_avr32_src.mk")
    cfg_mk = read_text(repo / "apps" / "bees" / "config.mk")

    raw = []
    raw.extend(_csrcs_block(src_mk, "CSRCS"))
    raw.extend(_csrcs_block(src_mk, "ASSRCS"))
    raw.extend(_csrcs_block(cfg_mk, "CSRCS"))
    raw.extend(_csrcs_block(cfg_mk, "ASSRCS"))

    resolved = []
    unresolved = []
    for rel in raw:
        rel = _expand(rel, variables)
        if rel.startswith("$"):
            unresolved.append(rel)
            continue
        direct = (make_cwd / rel).resolve()
        if direct.is_file():
            resolved.append(direct)
            continue
        via_vpath = (vpath / rel).resolve()
        if via_vpath.is_file():
            resolved.append(via_vpath)
            continue
        unresolved.append(rel)

    return sorted(set(resolved)), sorted(set(unresolved))


# ------------------------------------------------------------ linker map


def parse_map(path):
    """Memory configuration and output sections from a GNU ld map file."""
    text = read_text(path)
    if not text:
        return None

    memory = {}
    mm = re.search(r"Memory Configuration\s*\n(.*?)\n\s*\*default\*", text, re.S)
    if mm:
        for line in mm.group(1).splitlines():
            em = re.match(
                r"\s*([A-Za-z_*][A-Za-z0-9_*]*)\s+(0x[0-9a-fA-F]+)\s+(0x[0-9a-fA-F]+)\s*(.*)$",
                line)
            if em:
                memory[em.group(1)] = {
                    "origin": int(em.group(2), 16),
                    "length": int(em.group(3), 16),
                    "attributes": em.group(4).strip(),
                }

    sections = {}
    for line in text.splitlines():
        sm = re.match(
            r"^\s*(\.[A-Za-z0-9_.]+)\s+(0x[0-9a-fA-F]+)\s+(0x[0-9a-fA-F]+)"
            r"(?:\s+load address\s+(0x[0-9a-fA-F]+))?\s*$", line)
        if sm:
            sections[sm.group(1)] = {
                "addr": int(sm.group(2), 16),
                "size": int(sm.group(3), 16),
                "load": int(sm.group(4), 16) if sm.group(4) else None,
            }

    return {"memory": memory, "sections": sections}


def budget_from_map(mapdata):
    """Flash/INTRAM/SDRAM consumption derived from a parsed map.

    Three details the naive version gets wrong:

    * Sections with a *load* address (`.data`, `.bss` and friends) are
      initialised from FLASH. Their flash footprint is [load, load+size),
      not [addr, addr+size), so the flash figure must account for both.
    * The linker script reserves the top of INTRAM for the stack
      (`.stack ORIGIN(INTRAM) + LENGTH(INTRAM) - __stack_size__`). The stack
      is *not* data, so it must be excluded from the data high-water mark.
    * "Data overlaps the stack" and "the region is full" are different
      failure modes: the first is a link-time overlap, the second is
      ordinary exhaustion of free space below the stack. The gate reports
      them separately.
    """
    if not mapdata:
        return None
    mem = mapdata["memory"]
    secs = mapdata["sections"]

    out = {}

    def extent(name, use_load):
        r = mem.get(name)
        if not r:
            return None
        lo = r["origin"]
        hi = lo + r["length"]
        top = lo
        for s in secs.values():
            starts = [s["addr"]]
            if use_load and s["load"] is not None:
                starts.append(s["load"])
            for start in starts:
                end = start + s["size"]
                if start >= lo and end <= hi:
                    top = max(top, end)
        return {"origin": lo, "length": r["length"], "top": top,
                "used": top - lo, "free": hi - top, "limit": hi}

    out["flash"] = extent("FLASH", True)

    # SDRAM: the `.heap` section reserves the whole region, so counting it
    # as "used" would report SDRAM as 100% full always. The heap is the
    # allocator's arena, not static data; what matters is how much of it
    # the image actually occupies.
    sdram = extent("SDRAM", False)
    if sdram:
        heap = secs.get(".heap")
        data_top = sdram["origin"]
        for name, s in secs.items():
            if name == ".heap" or s["size"] == 0:
                continue
            if s["addr"] >= sdram["origin"] and s["addr"] < sdram["limit"]:
                if s["addr"] + s["size"] <= sdram["limit"]:
                    data_top = max(data_top, s["addr"] + s["size"])
        sdram["data_top"] = data_top
        sdram["data_used"] = data_top - sdram["origin"]
        sdram["data_free"] = sdram["limit"] - data_top
    out["sdram"] = sdram

    intram = extent("INTRAM", False)
    if intram:
        # Data high-water mark: everything allocated in INTRAM *except* the
        # stack reservation.
        data_top = intram["origin"]
        contributors = []
        for name, s in secs.items():
            if name == ".stack":
                continue
            if s["size"] == 0:
                continue
            if s["addr"] >= intram["origin"] and s["addr"] < intram["limit"]:
                if s["addr"] + s["size"] <= intram["limit"]:
                    if s["addr"] + s["size"] > data_top:
                        data_top = s["addr"] + s["size"]
                        contributors = [name]
                    elif s["addr"] + s["size"] == data_top:
                        contributors.append(name)
        stack = secs.get(".stack")
        stack_base = stack["addr"] if stack else None
        stack_size = stack["size"] if stack else None
        intram["data_top"] = data_top
        intram["data_used"] = data_top - intram["origin"]
        intram["data_free"] = intram["limit"] - data_top
        intram["data_top_sections"] = sorted(contributors)
        intram["stack_base"] = stack_base
        intram["stack_size"] = stack_size
        intram["headroom_to_stack"] = (
            stack_base - data_top if stack_base is not None else None)
        intram["overlaps_stack"] = (
            stack_base is not None and data_top > stack_base)
    out["intrams"] = intram

    return out


# --------------------------------------------------------------- baseline


def load_baseline(path=None):
    """Load the recorded baseline for the Aleph tree.

    The baseline is what makes a gate useful on a tree that already
    contains quirks. The Aleph tree at HEAD has three of them (two
    operator headers that are never compiled, three duplicated user-op
    initialisers, and an enum/registry pair that disagrees about which
    operators are user-creatable). A gate that hardcodes "correct"
    would fail on a pristine checkout; a gate that compares against the
    recorded baseline fails only on *new* drift.
    """
    import json
    if path is None:
        path = Path(__file__).resolve().parent.parent / "baseline" / \
            "aleph-baseline.json"
    path = Path(path)
    if not path.exists():
        return None
    with open(path) as f:
        return json.load(f)
