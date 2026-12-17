#!/usr/bin/env python3
"""Which of the pack's DO NOT rules are actually CHECKED?

The pack's rules live in the injected pack text; the A/B's
validation.json declares checks. Each check covers one rule. The gap is
the coverage question: rules stated but never verified are rules the pack
claims to enforce and does not.

This finds the gap so it can be closed deliberately -- by adding a
mechanical check where one is possible, and by marking the rest as
human-auditable so the gap is visible rather than implied.

WHY THIS USES ruleId AND NOT A KEYWORD SCORE
---------------------------------------------

The first version of this script scored every (check, rule) pair by
shared keywords and called a rule "covered" when two keywords matched.
That is the same failure the rules sidecar exists to prevent. A keyword
score does not answer "which rule does this check verify?" -- it
answers "which rule looks most like this check?", and the two are not
the same thing. Measured 2026-11-05: the keyword score silently
re-pointed the "open a scene with exposition" check at the cross-scene
opening rule, because both rules contain the word "with". The reference
was not broken -- the id existed -- it just meant something else.

So coverage here is a LOOKUP, not an inference: the sidecar builder
resolved each check to its rule by EXACT TEXT and wrote the id into the
check. This script reads that id and counts.

The denominator is the SIDECAR's rule list, because that is the list
extracted from the same text the model is shown. A count computed over
a different extraction is a count of something else.
"""
import argparse
import json
import sys
from pathlib import Path

SYN = Path('/Users/brettgershon/.openclaw/workspace/projects/syntaxis')
sys.path.insert(0, str(SYN / 'scripts'))
from pack_resolver import resolve_pack  # noqa: E402


def packs_under_test(arg):
    """The packs to audit.

    With --pack, that one pack. Without it, EVERY pack that has both a
    rules sidecar and a validation file -- so a newly added pack is
    covered by default rather than by remembering to pass a flag.
    """
    if arg:
        return [resolve_pack(arg)]
    packs_dir = SYN / 'packs'
    return sorted(
        (d for d in packs_dir.iterdir()
         if d.is_dir()
         and (d / 'rules.json').exists()
         and (d / 'validation.json').exists()),
        key=lambda p: p.name)


def audit(pack_dir):
    sidecar = json.loads((pack_dir / 'rules.json').read_text())
    cfg = json.loads((pack_dir / 'validation.json').read_text())
    checks = cfg.get('checks', [])
    rules = sidecar.get('rules', [])

    rule_ids = {r['id'] for r in rules}

    # A check with no ruleId is an UNRESOLVED check: the sidecar
    # builder could not find a rule whose text it quotes exactly. It
    # verifies nothing known, so it must not be counted as coverage.
    resolved = [c for c in checks if c.get('ruleId')]
    unresolved = [c for c in checks if not c.get('ruleId')]

    # A check pointing at a rule the sidecar does not have is a DANGLING
    # reference -- a rule id that was renamed or deleted out from under
    # the check.
    dangling = [c for c in resolved if c['ruleId'] not in rule_ids]

    covered_ids = {c['ruleId'] for c in resolved if c['ruleId'] in rule_ids}

    # A rule with a notCheckable note cannot be verified by a mechanical
    # check. It is READER-AUDITED, not uncovered -- but it is still not
    # covered, so it is reported separately rather than folded into the
    # uncovered list.
    audited = [r for r in rules if r.get('notCheckable')]
    checkable = [r for r in rules if not r.get('notCheckable')]
    covered = [r for r in checkable if r['id'] in covered_ids]
    uncovered = [r for r in checkable if r['id'] not in covered_ids]

    # Two checks on one rule is DUPLICATE coverage: the rule is verified
    # twice, and something else is unverified.
    dupe_counts = {}
    for c in resolved:
        if c['ruleId'] in rule_ids:
            dupe_counts[c['ruleId']] = dupe_counts.get(c['ruleId'], 0) + 1
    duplicates = {k: v for k, v in dupe_counts.items() if v > 1}

    name = pack_dir.name
    print(f'\n=== {name} ===')
    print(f'  rules in sidecar:      {len(rules)}')
    print(f'  reader-audited:        {len(audited)}')
    print(f'  checkable rules:       {len(checkable)}')
    print(f'  declared checks:       {len(checks)}')
    print(f'  resolved checks:       {len(resolved)}')
    print(f'  UNRESOLVED checks:     {len(unresolved)}')
    print(f'  DANGLING rule ids:     {len(dangling)}')
    print(f'  DUPLICATE coverage:    {len(duplicates)}')
    print()
    print(f'  COVERAGE (of {len(checkable)} checkable rules): '
          f'{len(covered)}/{len(checkable)}'
          + (f' = {100.0 * len(covered) / len(checkable):.1f}%'
             if checkable else ' = n/a'))
    print(f'  COVERAGE (of {len(rules)} total rules):     '
          f'{len(covered)}/{len(rules)}'
          + (f' = {100.0 * len(covered) / len(rules):.1f}%' if rules else ' = n/a'))
    print()

    if uncovered:
        print(f'  --- NOT covered ({len(uncovered)}) -- the real gap ---')
        for r in uncovered:
            print(f'    [{r.get("source", "?")[:24]:<24}] {r["text"][:96]}')
        print()

    if audited:
        print(f'  --- reader-audited, not mechanically checkable '
              f'({len(audited)}) ---')
        for r in audited:
            print(f'    [{r.get("source", "?")[:24]:<24}] {r["text"][:88]}')
            print(f'        {r.get("notCheckable", "")[:110]}')
        print()

    if unresolved:
        print(f'  --- UNRESOLVED checks ({len(unresolved)}) ---')
        for c in unresolved:
            print(f'    {c.get("rule", "")[:100]}')
        print()

    if dangling:
        print(f'  --- DANGLING rule ids ({len(dangling)}) ---')
        for c in dangling:
            print(f'    {c["ruleId"]}  <- {c.get("rule", "")[:70]}')
        print()

    if duplicates:
        print(f'  --- DUPLICATE coverage ({len(duplicates)}) ---')
        for rid in sorted(duplicates):
            print(f'    {rid}  x{duplicates[rid]}')
        print()

    return {
        'pack': name,
        'rules': len(rules),
        'checkable': len(checkable),
        'audited': len(audited),
        'checks': len(checks),
        'resolved': len(resolved),
        'unresolved': len(unresolved),
        'dangling': len(dangling),
        'duplicates': len(duplicates),
        'covered': len(covered),
        'uncovered': len(uncovered),
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--pack', help='pack name or path; default: every pack')
    args = ap.parse_args()

    results = [audit(p) for p in packs_under_test(args.pack)]

    if len(results) > 1:
        print('\n=== summary ===')
        print(f'  {"pack":<18} {"rules":>6} {"checkable":>10} {"covered":>8} '
              f'{"uncovered":>10} {"unresolved":>11}')
        for r in results:
            print(f'  {r["pack"]:<18} {r["rules"]:>6} {r["checkable"]:>10} '
                  f'{r["covered"]:>8} {r["uncovered"]:>10} {r["unresolved"]:>11}')
        print()

    bad = [r for r in results
           if r['unresolved'] or r['dangling'] or r['duplicates']]
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
