"""Generate the pack's rule sidecar and map its checks to rule ids.

The sidecar (`packs/<pack>/rules.json`) lists every DO NOT rule with a
stable id. The model never sees it -- the injected pack text is
unchanged -- but it lets a check say which rule it verifies, so rule
coverage becomes a lookup instead of an inference from prose.

Prose matching was measured to fail in both directions:
  - "DO NOT end with a moral or a lesson." was reported UNCOVERED even
    though a check covers it (the keyword fallback demanded 3 shared
    words; that rule's keyword is only 2).
  - "DO NOT pad with low-tension scenes..." was reported COVERED by the
    "open a scene with exposition" check -- both contain "with".
  - 3 of 4 exact-prefix misses were line-wrap artifacts: the injected
    text holds only the first 71 chars of an 85-char rule.

So the pack now carries a sidecar with a stable id per rule, and every
check names the rule it verifies.

TWO THINGS THIS FIXED AFTER THE FIRST VERSION:

1. COMPLETENESS. The sidecar listed 36 rules while the runner extracted
   38. The two it missed were neither list items nor did they open with
   "DO NOT" -- one was a plain paragraph ("Do not repeat the same
   closing image pattern ..."), the other had the prohibition in its
   second sentence ("Vary your opening technique across scenes. Do not
   default to ..."). A coverage number over a subset is not a coverage
   number, so the two extractors must agree.

2. ID STABILITY. Ids were assigned by POSITION (R-<file>-<NN>), which
   made an id a function of extraction order. Fixing (1) shifted the
   ids and the check for "DO NOT open a scene with exposition" silently
   came to point at the CROSS-SCENE OPENING rule instead. The reference
   was not broken -- the id existed -- it just meant something else.
   Ids are now derived from the rule's own text, so adding a rule does
   not renumber the others.

Usage:
  python3 build_rules_sidecar.py --pack packs/creative-prose
                                 [--write]     # write rules.json + ruleIds
                                 [--report]    # print the coverage map
"""
import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pack_resolver import resolve_pack  # noqa: E402

SYN = Path('/Users/brettgershon/.openclaw/workspace/projects/syntaxis')

# A prohibition, in any casing the pack uses.
PROHIBITION = re.compile(
    r"(?:^|[.!?]\s+|,\s+|;\s+)(?:DO NOT|Do not|do not|Do NOT|DON'T|don't)\b")


def slug(text: str) -> str:
    """A short, stable slug from the rule's opening clause.

    Derived from the rule's TEXT, not its position, so adding a rule
    does not renumber the others.
    """
    first = re.split(r'(?<=[.!?])\s+', text.strip())[0]
    first = re.sub(r"^(?:DO NOT|Do not|do not|DON'T|don't)\s+", '', first)
    words = re.findall(r"[a-z']{4,}", first.lower())[:3]
    return '-'.join(words) if words else hashlib.sha256(text.encode()).hexdigest()[:8]


def rule_id_for(pattern_file: str, text: str) -> str:
    return f'R-{Path(pattern_file).stem.replace("_", "-")}-{slug(text)}'


def find_rules(text: str):
    """Find DO NOT rules in a markdown body.

    A rule is a list item OR a standalone paragraph containing a
    prohibition. Wrapped lines are joined, so a rule is the whole block
    rather than one line -- the injected text holds only the first 71
    chars of an 85-char rule, which is why exact-prefix matching failed.
    """
    lines = text.split('\n')
    rules = []
    i = 0
    while i < len(lines):
        stripped = lines[i].strip()
        if not stripped or stripped.startswith('#') or stripped.startswith('|'):
            i += 1
            continue
        if re.match(r'^[-*]\s+', stripped):
            parts = [re.sub(r'^[-*]\s+', '', stripped)]
            j = i + 1
            while j < len(lines):
                nxt = lines[j].strip()
                if (not nxt or nxt.startswith('#') or nxt.startswith('|')
                        or re.match(r'^[-*]\s+', nxt)):
                    break
                parts.append(nxt)
                j += 1
            block = ' '.join(parts)
            i = j
        else:
            parts = [stripped]
            j = i + 1
            while j < len(lines):
                nxt = lines[j].strip()
                if (not nxt or nxt.startswith('#') or nxt.startswith('|')
                        or re.match(r'^[-*]\s+', nxt)):
                    break
                parts.append(nxt)
                j += 1
            block = ' '.join(parts)
            i = j
        if PROHIBITION.search(block):
            rules.append(block)
    return rules


def collect_rules(pack_dir: Path):
    records = []
    for f in sorted((pack_dir / 'patterns').glob('*.json')):
        if f.name.endswith('.bak'):
            continue
        body = json.loads(f.read_text()).get('body', '')
        for text in find_rules(body):
            records.append({
                'id': rule_id_for(f.name, text),
                'source': f.name,
                'text': text,
            })
    return records


def normalize_rule_text(text: str) -> str:
    """Canonical form for comparing two rule texts.

    Whitespace is the only thing that legitimately differs between the
    rule as it appears in the pattern body and the rule as a check
    quotes it (line wrapping). Everything else is content.
    """
    return re.sub(r'\s+', ' ', text).strip()


def shared_score(check_rule: str, pack_rule: str) -> int:
    cr = re.sub(r'[^a-z0-9 ]', ' ', check_rule.lower()).split()
    pr = re.sub(r'[^a-z0-9 ]', ' ', pack_rule.lower()).split()
    shared = {w for w in cr if len(w) > 3} & {w for w in pr if len(w) > 3}
    ex = re.search(r'`([^`]+)`', pack_rule)
    if ex and ex.group(1).lower() in check_rule.lower():
        shared.add('example')
    return len(shared)


def resolve_check_rule(check: dict, records: list) -> dict:
    """Resolve a check to the rule it verifies, by EXACT RULE TEXT.

    The first version of this script scored every (check, rule) pair by
    shared keywords and wrote the winner's id into the check. That is the
    failure this whole sidecar exists to prevent: the keyword score
    silently re-pointed the "open a scene with exposition" check at the
    CROSS-SCENE opening rule, because both rules contain the word
    "with". The reference was not broken -- the id existed -- it just
    meant something else.

    So resolution is now exact-text only:

      - the check's `rule` text is normalized and looked up in the
        sidecar's normalized texts;
      - a check with no exact match gets `ruleId: None` and is
        reported as UNRESOLVED.

    A fuzzy score is still computed, but only to explain WHY a check
    could not be resolved. It never chooses the id.
    """
    want = normalize_rule_text(check.get('rule', ''))
    exact = None
    for rec in records:
        if normalize_rule_text(rec['text']) == want:
            exact = rec
            break
    if exact is not None:
        return {'ruleId': exact['id'], 'matchMethod': 'exact', 'matchScore': None}

    # No exact match. Find the nearest rule purely for the report.
    best, best_score = None, 0
    for rec in records:
        s = shared_score(check.get('rule', ''), rec['text'])
        if s > best_score:
            best, best_score = rec, s
    return {
        'ruleId': None,
        'matchMethod': 'unresolved',
        'matchScore': best_score,
        'nearestRuleId': best['id'] if best else None,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--pack', required=True)
    ap.add_argument('--write', action='store_true')
    ap.add_argument('--report', action='store_true')
    ap.add_argument(
        '--not-checkable', action='append', default=[], metavar='FRAGMENT::REASON',
        help='Mark the rule whose TEXT contains FRAGMENT as not mechanically '
             'checkable, with REASON as the note. The rule is located by a '
             'fragment of its own text, never by a hard-coded id. Repeatable.')
    args = ap.parse_args()

    pack_dir = resolve_pack(args.pack)
    records = collect_rules(pack_dir)
    val_file = pack_dir / 'validation.json'
    cfg = json.loads(val_file.read_text())
    checks = cfg.get('checks', [])

    # The ids must be unique, or a check could point at the wrong rule.
    ids = [r['id'] for r in records]
    dupes = {i for i in ids if ids.count(i) > 1}
    if dupes:
        print(f'ERROR: duplicate rule ids: {dupes}', file=__import__('sys').stderr)
        for d in dupes:
            for r in records:
                if r['id'] == d:
                    print(f'  {d}  {r["text"][:80]}', file=__import__('sys').stderr)
        raise SystemExit(1)

    # Re-point each check at the rule whose TEXT it verifies. Exact
    # text only -- see resolve_check_rule() for why a keyword score is
    # never allowed to choose the id.
    unresolved = []
    for c in checks:
        res = resolve_check_rule(c, records)
        c['ruleId'] = res['ruleId']
        c['matchMethod'] = res['matchMethod']
        if res['ruleId'] is None:
            unresolved.append((c, res))
            c['matchScore'] = res.get('matchScore')
            c['nearestRuleId'] = res.get('nearestRuleId')
        else:
            c.pop('matchScore', None)
            c.pop('nearestRuleId', None)

    if args.write:
        # Preserve notCheckable notes already recorded. They are keyed by
        # rule ID first: an id is derived from the rule's opening clause,
        # so it survives a reworded tail. Text is the fallback key.
        existing = {}
        sidecar_path = pack_dir / 'rules.json'
        if sidecar_path.exists():
            for r in json.loads(sidecar_path.read_text()).get('rules', []):
                if r.get('notCheckable'):
                    existing[r['id']] = r['notCheckable']
                    existing[normalize_rule_text(r['text'])] = r['notCheckable']

        # Apply the --not-checkable requests. A fragment that matches no
        # rule, or more than one, is an error: a note attached to the
        # wrong rule is worse than no note.
        for spec in args.not_checkable:
            if '::' not in spec:
                print(f"ERROR: --not-checkable needs 'FRAGMENT::REASON': {spec!r}",
                      file=sys.stderr)
                raise SystemExit(1)
            fragment, reason = spec.split('::', 1)
            hits = [r for r in records
                    if fragment.lower() in normalize_rule_text(r['text']).lower()]
            if len(hits) != 1:
                print(f"ERROR: --not-checkable fragment {fragment!r} matched "
                      f"{len(hits)} rules; it must match exactly one.", file=sys.stderr)
                for h in hits:
                    print(f'  {h["id"]}  {h["text"][:80]}', file=sys.stderr)
                raise SystemExit(1)
            hits[0]['notCheckable'] = reason.strip()

        for r in records:
            note = existing.get(r['id']) or existing.get(normalize_rule_text(r['text']))
            if note:
                r['notCheckable'] = note

        sidecar = {
            'packId': cfg.get('packId', pack_dir.name),
            'description': (
                "The pack's DO NOT rules, each with a stable id. The ids let a check say "
                'which rule it verifies, so rule coverage is a lookup rather than an '
                'inference from prose. This file is framework bookkeeping: the model '
                'never sees it, and the injected pack text is unchanged. An id is '
                "derived from the rule's own opening clause, NOT from its position, so "
                'adding a rule does not renumber the others. A rule with a '
                '"notCheckable" note cannot be verified by the current measurement -- it '
                'says why.'
            ),
            'ruleCount': len(records),
            'rules': records,
        }
        sidecar_path.write_text(json.dumps(sidecar, indent=2, ensure_ascii=False) + '\n')
        val_file.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + '\n')
        print(f'  wrote {sidecar_path} ({len(records)} rules)')
        print(f'  wrote ruleIds into {val_file}')

    if args.report:
        covered = {}
        for c in checks:
            if c.get('ruleId'):
                covered.setdefault(c['ruleId'], []).append(c)
        with_check = [r for r in covered if r]
        not_checkable = [r for r in records if r.get('notCheckable')]
        checkable = [r for r in records if not r.get('notCheckable')]
        covered_checkable = [r for r in checkable if r['id'] in covered]

        print(f'  pack:                    {pack_dir.name}')
        print(f'  rules:                   {len(records)}')
        print(f'  checks:                  {len(checks)}')
        print(f'  rules mechanically covered: {len(with_check)}')
        print('')
        # TWO denominators, because one number would misstate the pack.
        # The checkable denominator answers "is every rule we CAN verify
        # verified?". The all-rules denominator answers "what fraction
        # of what the pack claims is machine-checked at all?". Reporting
        # only the second makes an honest 41/41 look like a gap; reporting
        # only the first would hide that two rules are reader-audited.
        print(f'  COVERAGE (of {len(checkable)} checkable rules): '
              f'{len(covered_checkable)}/{len(checkable)} = '
              f'{100 * len(covered_checkable) / max(1, len(checkable)):.1f}%')
        print(f'  COVERAGE (of {len(records)} total rules): '
              f'{len(with_check)}/{len(records)} = '
              f'{100 * len(with_check) / max(1, len(records)):.1f}%')
        print(f'  reader-audited (notCheckable): {len(not_checkable)}')
        for r in not_checkable:
            print(f'    {r["id"]}')
            print(f'      {r["notCheckable"]}')
        print('')
        if unresolved:
            print(f'  UNRESOLVED checks ({len(unresolved)}) -- the check quotes a '
                  f'rule the sidecar does not contain:')
            for c, res in unresolved:
                print(f'    {c.get("rule", "")[:74]}')
                print(f'      nearest={res.get("nearestRuleId")} '
                      f'score={res.get("matchScore")}')
            print('')
        dupes = {rid: cs for rid, cs in covered.items() if rid and len(cs) > 1}
        if dupes:
            print('  DUPLICATE coverage (two checks on one rule):')
            for rid, cs in dupes.items():
                print(f'    {rid}')
                for c in cs:
                    print(f'        - {c.get("rule", "")[:70]}')
            print('')
        print(f'  rules with NO check ({len(records) - len(with_check)}):')
        for r in records:
            if r['id'] not in covered:
                tag = '  [reader-audited]' if r.get('notCheckable') else '  [UNCOVERED]'
                print(f'    {r["id"]:<52}{tag}')


if __name__ == '__main__':
    main()
