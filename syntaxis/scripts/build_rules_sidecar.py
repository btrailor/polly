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


def shared_score(check_rule: str, pack_rule: str) -> int:
    cr = re.sub(r'[^a-z0-9 ]', ' ', check_rule.lower()).split()
    pr = re.sub(r'[^a-z0-9 ]', ' ', pack_rule.lower()).split()
    shared = {w for w in cr if len(w) > 3} & {w for w in pr if len(w) > 3}
    ex = re.search(r'`([^`]+)`', pack_rule)
    if ex and ex.group(1).lower() in check_rule.lower():
        shared.add('example')
    return len(shared)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--pack', required=True)
    ap.add_argument('--write', action='store_true')
    ap.add_argument('--report', action='store_true')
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

    # Re-point each check at the rule whose TEXT it verifies.
    for c in checks:
        best, best_score = None, 0
        for rec in records:
            s = shared_score(c.get('rule', ''), rec['text'])
            if s > best_score:
                best, best_score = rec, s
        c['ruleId'] = best['id'] if best else None
        c['matchScore'] = best_score

    if args.write:
        # Preserve any notCheckable notes already recorded.
        existing = {}
        sidecar_path = pack_dir / 'rules.json'
        if sidecar_path.exists():
            for r in json.loads(sidecar_path.read_text()).get('rules', []):
                if r.get('notCheckable'):
                    existing[r['text']] = r['notCheckable']
        for r in records:
            if r['text'] in existing:
                r['notCheckable'] = existing[r['text']]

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
            covered.setdefault(c.get('ruleId'), []).append(c)
        with_check = [r for r in covered if r]
        not_checkable = [r for r in records if r.get('notCheckable')]
        print(f'  pack:          {pack_dir.name}')
        print(f'  rules:         {len(records)}')
        print(f'  checks:        {len(checks)}')
        print(f'  rules covered: {len(with_check)}')
        print(f'  COVERAGE:      {100 * len(with_check) / max(1, len(records)):.1f}%')
        if not_checkable:
            print(f'  of which cross-scene (not checkable in this measurement): {len(not_checkable)}')
        print('')
        dupes = {rid: cs for rid, cs in covered.items() if rid and len(cs) > 1}
        if dupes:
            print('  DUPLICATE coverage (two checks on one rule):')
            for rid, cs in dupes.items():
                print(f'    {rid}')
                for c in cs:
                    print(f'        - {c.get("rule", "")[:70]}')
            print('')
        weak = [c for c in checks if c.get('matchScore', 0) < 3]
        if weak:
            print('  checks whose rule is NOT in the pack (phantom checks):')
            for c in weak:
                print(f'    score={c.get("matchScore")}  {c.get("rule", "")[:74]}')
            print('')
        print(f'  rules with NO check ({len(records) - len(with_check)}):')
        for r in records:
            if r['id'] not in covered:
                tag = '  [not checkable]' if r.get('notCheckable') else ''
                print(f'    {r["id"]:<52}{tag}')


if __name__ == '__main__':
    main()
