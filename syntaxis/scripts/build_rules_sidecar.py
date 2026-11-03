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

Usage:
  python3 build_rules_sidecar.py --pack packs/creative-prose
                                 [--write]     # write rules.json + ruleIds
                                 [--report]    # print the coverage map
"""
import argparse
import json
import re
from pathlib import Path

SYN = Path('/Users/brettgershon/.openclaw/workspace/projects/syntaxis')


def rule_id_for(pattern_file: str, index: int) -> str:
    return f'R-{Path(pattern_file).stem.replace("_", "-")}-{index:02d}'


def find_rules(text: str):
    """Find DO NOT rules in a markdown body, joining wrapped lines."""
    lines = text.split('\n')
    rules, spans = [], []
    i = 0
    while i < len(lines):
        stripped = lines[i].strip()
        if re.match(r'^(?:[-*]\s+)?(?:\*\*)?DO NOT\b', stripped):
            start = i
            parts = [re.sub(r'^[-*]\s+', '', stripped)]
            j = i + 1
            while j < len(lines):
                nxt = lines[j].strip()
                if (not nxt or nxt.startswith('#') or nxt.startswith('|')
                        or re.match(r'^(?:[-*]\s+)?(?:\*\*)?(?:DO|DO NOT|DON\'T)\b', nxt)
                        or re.match(r'^[-*]\s+', nxt)):
                    break
                parts.append(nxt)
                j += 1
            rules.append(' '.join(parts))
            spans.append((start, j))
            i = j
        else:
            i += 1
    return rules


def collect_rules(pack_dir: Path):
    records = []
    for f in sorted((pack_dir / 'patterns').glob('*.json')):
        if f.name.endswith('.bak'):
            continue
        body = json.loads(f.read_text()).get('body', '')
        for idx, text in enumerate(find_rules(body), 1):
            records.append({'id': rule_id_for(f.name, idx), 'source': f.name, 'text': text})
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

    pack_dir = (SYN / args.pack).resolve() if not Path(args.pack).is_absolute() else Path(args.pack)
    records = collect_rules(pack_dir)
    val_file = pack_dir / 'validation.json'
    cfg = json.loads(val_file.read_text())
    checks = cfg.get('checks', [])

    for c in checks:
        best, best_score = None, 0
        for rec in records:
            s = shared_score(c.get('rule', ''), rec['text'])
            if s > best_score:
                best, best_score = rec, s
        c['ruleId'] = best['id'] if best else None
        c['matchScore'] = best_score

    if args.write:
        sidecar = {
            'packId': cfg.get('packId', pack_dir.name),
            'description': (
                "The pack's DO NOT rules, each with a stable id. The ids let a check say "
                'which rule it verifies, so rule coverage is a lookup rather than an '
                'inference from prose. This file is framework bookkeeping: the model '
                'never sees it, and the injected pack text is unchanged.'
            ),
            'ruleCount': len(records),
            'rules': records,
        }
        (pack_dir / 'rules.json').write_text(json.dumps(sidecar, indent=2, ensure_ascii=False) + '\n')
        val_file.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + '\n')
        print(f'  wrote {pack_dir / "rules.json"} ({len(records)} rules)')
        print(f'  wrote ruleIds into {val_file}')

    if args.report:
        covered = {}
        for c in checks:
            covered.setdefault(c.get('ruleId'), []).append(c)
        with_check = [r for r in covered if r]
        print(f'  pack:          {pack_dir.name}')
        print(f'  rules:         {len(records)}')
        print(f'  checks:        {len(checks)}')
        print(f'  rules covered: {len(with_check)}')
        print(f'  COVERAGE:      {100 * len(with_check) / max(1, len(records)):.1f}%')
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
                print(f'    {r["id"]:<32} {r["text"][:62]}')


if __name__ == '__main__':
    main()
