#!/usr/bin/env python3
"""Measure the state of an Aleph tree for the S5 demo.

This lives in its own FILE rather than inside a JavaScript template
literal on purpose. The patterns it needs contain backslash escapes
(`\b`, `\s`, `\w`), and a JS template literal consumes one level of
escaping -- so a regex written in a template literal silently arrives in
Python as a BACKSPACE instead of a word boundary. That failure is quiet:
the pattern compiles, matches nothing, and every measurement reads as
"undefined". A separate file has exactly one level of escaping.

Usage:
    python3 aleph-s5-measure.py <tree>
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    '..', 'conductor', 'domains', 'aleph', 'helpers'))

import aleph_source  # noqa: E402


def enum_body_and_members(src):
    """The body of the enum whose tag is op_id_t."""
    i = src.index('op_id_t')
    s = src.rindex('typedef enum', 0, i)
    j = src.index('{', s)
    d = 0
    for k in range(j, len(src)):
        if src[k] == '{':
            d += 1
        elif src[k] == '}':
            d -= 1
            if d == 0:
                return src[j + 1:k]
    return ''


def defines(path, patterns):
    """True when the file exists and matches EVERY pattern."""
    if not os.path.exists(path):
        return False
    src = open(path).read()
    return all(re.search(p, src) for p in patterns)


def main():
    tree = sys.argv[1]

    m = aleph_source.parse_operator_model(tree)

    op_c_raw = open(tree + '/apps/bees/src/op.c').read()
    op_c = aleph_source.strip_comments(op_c_raw)

    # -- the enum: members and the sentinel's ordinal value.
    body = enum_body_and_members(aleph_source.strip_comments(
        open(tree + '/apps/bees/src/op.h').read()))
    members = [t.strip() for t in body.split(',') if t.strip()]
    members = [t.split('=')[0].strip() for t in members]
    sentinel_idx = next((i for i, t in enumerate(members) if t == 'numOpClasses'), -1)
    eop_members = [t for t in members if t.startswith('eOp')]

    # -- the userOpTypes array: enum ids only, and how many.
    um = re.search(r'userOpTypes\s*\[[^\]]*\]\s*=\s*\{', op_c)
    u_tokens, u_non_enum = [], []
    if um:
        i = op_c.index('{', um.end() - 1)
        d = 0
        for k in range(i, len(op_c)):
            if op_c[k] == '{':
                d += 1
            elif op_c[k] == '}':
                d -= 1
                if d == 0:
                    break
        ubody = op_c[i + 1:k]
        u_tokens = aleph_source.enum_tokens(ubody, 'eOp')
        u_non_enum = sorted(set(
            t for t in re.findall(r'[A-Za-z_][A-Za-z0-9_]*', ubody)
            if not t.startswith('eOp')))

    # -- the registry declaration, verbatim: its type and its bound.
    rd = re.search(r'(?:const\s+)?(\w+)\s+op_registry\s*\[([^\]]*)\]', op_c_raw)
    reg_type = rd.group(1) if rd else None
    reg_bound = rd.group(2).strip() if rd else None

    entries = re.findall(r'\{[^{}]*\.name\s*=\s*"([^"]*)"[^{}]*\}', op_c_raw)
    last_name = entries[-1] if entries else None

    # -- op_derived.h includes.
    od = open(tree + '/apps/bees/src/op_derived.h').read()
    od_incs = re.findall(r'#include\s+"ops/(op_[A-Za-z0-9_]+)\.h"', od)

    # -- config.mk sources.
    cfg = open(tree + '/apps/bees/config.mk').read()
    cfg_sources = re.findall(r'\$\(APP_DIR\)/src/ops/(op_[A-Za-z0-9_]+)\.c', cfg)

    # -- the compiled source set.
    resolved, unresolved = aleph_source.parse_compiled_sources(tree)

    # -- Does the tree DEFINE the symbols the registry names? This mirrors
    #    the answer-text detector exactly, so the two can be compared.
    #    A symbol can be referenced and never defined: that is a compile
    #    error, and it is invisible to a count-based measurement.
    defines_init = defines(tree + '/apps/bees/src/ops/op_max.c',
                            [r'\bvoid\s+op_max_init\s*\('])
    # The typedef may be TAGGED (`typedef struct op_max_struct { ... }
    # op_max_t;`) or ANONYMOUS (`typedef struct { ... } op_max_t;`). Both
    # are valid C, and the corpus contains both: arm C writes the tagged
    # form and arm B writes the anonymous one. A measurement that requires
    # the tag reports the anonymous form as a MISSING type when it is
    # defined -- a false defect.
    defines_type = defines(tree + '/apps/bees/src/ops/op_max.h',
                            [r'typedef\s+struct(?:\s+[A-Za-z_]\w*)?\s*\{[\s\S]*?\}\s*op_max_t\s*;'])
    sets_type_id = defines(tree + '/apps/bees/src/ops/op_max.c',
                            [r'\.type\s*=\s*eOpMax'])

    print(json.dumps({
        'enum_count': len(eop_members),
        'enum_sentinel_ordinal': sentinel_idx,
        'enum_sentinel_matches_count': sentinel_idx == len(eop_members),
        'enum_members_total': len(members),
        'registry_count': m['registry_count'],
        'registry_type': reg_type,
        'registry_bound': reg_bound,
        'registry_last_name': last_name,
        'registry_enum_ids_resolved': m.get('registry_enum_ids_resolved'),
        'registry_enum_id_unresolved': m.get('registry_enum_id_unresolved'),
        'registry_position_mismatches': m.get('registry_enum_id_position_mismatches'),
        'num_user_op_types': m['num_user_op_types'],
        'user_op_types_tokens': len(u_tokens),
        'user_op_types_non_enum': u_non_enum,
        'user_op_types_has_new': ('eOpMax' in u_tokens),
        'od_includes': od_incs,
        'cfg_sources': cfg_sources,
        'compiled_count': len(resolved),
        'unresolved_sources': unresolved,
        'defines_init': defines_init,
        'defines_type': defines_type,
        'sets_type_id': sets_type_id,
        'on_disk': m.get('on_disk_sources'),
        'enum_ids': m.get('enum_ids'),
        'registry_enum_ids': m.get('registry_enum_ids'),
    }))


if __name__ == '__main__':
    main()
