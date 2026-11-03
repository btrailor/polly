"""Give the pack's DO NOT rules stable IDs in a SIDECAR, and point the
checks at them.

Why a sidecar and not inline markers in the body:

  The body is what the model sees. Rule IDs are framework bookkeeping
  and carry no meaning for the model, so putting them inline would
  spend context on noise. An earlier attempt tagged the bodies; it was
  reverted the moment the cost was measured (~490 chars over 35 rules,
  1.2% of a 40582-char injection, for zero model benefit). The rule text
  also wraps across lines, so an inline marker is fragile: it has to be
  re-anchored whenever the body is re-wrapped.

  A sidecar keeps the injected text byte-identical to what the model
  already gets, and puts the ID map where the framework can read it.

Why IDs at all: coverage cannot be measured by matching prose.

  Measured 2026-11-03, prose matching failed in BOTH directions:
    - "DO NOT end with a moral or a lesson." was reported UNCOVERED even
      though check 8 covers it (the keyword fallback demanded 3 shared
      words; that rule's keyword is only 2).
    - "DO NOT pad with low-tension scenes..." was reported COVERED by
      the "open a scene with exposition" check -- both contain "with".
    - 3 of 4 exact-prefix misses were line-wrap artifacts: the injected
      text holds only the first 71 chars of an 85-char rule.

  With IDs, coverage is a lookup.

This script:
  1. Writes packs/<pack>/rules.json -- the rule list, each with a stable
     id, its text, and its source file.
  2. Adds a `ruleId` to each check in validation.json.
  3. Reports the coverage gap: which rules have no check.

It also surfaces two real defects the mapping exposed:
  - check 11 ("stock comparison") verifies a rule the pack never states
  - checks 3 and 10 both verify R-prose-style-02 (duplicate)
"""
import json
import re
import shutil
from pathlib import Path

SYN = Path('/Users/brettgershon/.openclaw/workspace/projects/syntaxis')
PACK = SYN / 'packs' / 'creative-prose'
PATTERNS = PACK / 'patterns'
BACKUP = Path('/tmp/creative-prose-backup2')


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
    return rules, spans


if BACKUP.exists():
    shutil.rmtree(BACKUP)
shutil.copytree(PACK, BACKUP)
print(f'  backup: {BACKUP}')

# --- 1. build the rule list ---
rule_records = []
for f in sorted(PATTERNS.glob('*.json')):
    if f.name.endswith('.bak'):
        continue
    d = json.loads(f.read_text())
    rules, _ = find_rules(d.get('body', ''))
    for idx, text in enumerate(rules, 1):
        rule_records.append({
            'id': rule_id_for(f.name, idx),
            'source': f.name,
            'text': text,
        })

sidecar = {
    'packId': 'creative-prose',
    'description': (
        'The pack\'s DO NOT rules, each with a stable id. The ids let a check '
        'say which rule it verifies, so rule coverage is a lookup rather than '
        'an inference from prose. This file is framework bookkeeping: the '
        'model never sees it, and the injected pack text is unchanged.'
    ),
    'ruleCount': len(rule_records),
    'rules': rule_records,
}
(PACK / 'rules.json').write_text(json.dumps(sidecar, indent=2, ensure_ascii=False) + '\n')
print(f'  wrote rules.json: {len(rule_records)} rules')

# --- 2. map the checks ---
cfg = json.loads((PACK / 'validation.json').read_text())


def shared_score(check_rule: str, pack_rule: str):
    cr = re.sub(r'[^a-z0-9 ]', ' ', check_rule.lower()).split()
    pr = re.sub(r'[^a-z0-9 ]', ' ', pack_rule.lower()).split()
    shared = {w for w in cr if len(w) > 3} & {w for w in pr if len(w) > 3}
    ex = re.search(r'`([^`]+)`', pack_rule)
    if ex and ex.group(1).lower() in check_rule.lower():
        shared.add('example')
    return len(shared)


print('')
print('  check -> rule mapping:')
for c in cfg['checks']:
    best, best_score = None, 0
    for rec in rule_records:
        s = shared_score(c.get('rule', ''), rec['text'])
        if s > best_score:
            best, best_score = rec, s
    c['ruleId'] = best['id'] if best else None
    c['matchScore'] = best_score
    flag = '' if best_score >= 3 else '   <-- WEAK MATCH'
    print(f"    {c['ruleId']}  score={best_score}  {c.get('rule', '')[:52]}{flag}")

(PACK / 'validation.json').write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + '\n')

# --- 3. the coverage map ---
covered = {}
for c in cfg['checks']:
    covered.setdefault(c.get('ruleId'), []).append(c)

print('')
print(f'  rules: {len(rule_records)}   checks: {len(cfg["checks"])}')
print(f'  rules with >=1 check: {len([r for r in covered if r])}')
print(f'  COVERAGE: {100 * len([r for r in covered if r]) / len(rule_records):.1f}%')
print('')
print('  duplicate coverage (two checks on one rule):')
for rid, cs in covered.items():
    if rid and len(cs) > 1:
        print(f'    {rid} <- {[c.get("rule", "")[:44] for c in cs]}')
print('')
print('  checks with NO matching rule in the pack:')
for c in cfg['checks']:
    if c.get('matchScore', 0) < 3:
        print(f'    score={c.get("matchScore")}  {c.get("rule", "")[:80]}')
print('')
print(f'  rules with NO check ({len([r for r in rule_records if r["id"] not in covered])}):')
for r in rule_records:
    if r['id'] not in covered:
        print(f'    {r["id"]:<32} {r["text"][:66]}')
