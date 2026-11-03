"""Which of the pack's DO NOT rules are actually CHECKED?

The pack has N DO NOT rules; the A/B's validation.json declares M checks.
Each check covers one rule. The gap between N and M is the coverage
question: rules that are stated but never verified are rules the pack
claims to enforce and does not.

This finds the gap so it can be closed deliberately -- by adding a
mechanical check where one is possible, and by marking the rest as
human-auditable so the gap is visible rather than implied.
"""
import json
import re
from pathlib import Path

PACK = Path('/Users/brettgershon/.openclaw/workspace/projects/syntaxis/packs/creative-prose')

cfg = json.loads((PACK / 'validation.json').read_text())
checks = cfg['checks']

# The pack's DO NOT rules live in the injected text. The A/B runner
# extracts them the same way; replicate that extraction.
pack = json.loads((PACK / 'pack.json').read_text())
entries = pack['entries']

rules = []
for e in entries:
    for key in ('doNot', 'do_not', 'DO NOT', 'rules', 'avoid'):
        v = e.get(key)
        if v:
            rules += (v if isinstance(v, list) else [v])

if not rules:
    # Fall back to the injected body text.
    for e in entries:
        for key in ('body', 'content', 'text', 'guidance'):
            v = e.get(key)
            if isinstance(v, str):
                rules += re.findall(r'DO NOT[^\n]+', v)

print(f'  pack entries: {len(entries)}')
print(f'  DO NOT rules found: {len(rules)}')
print(f'  declared checks:   {len(checks)}')
print()

# Which rules does a check target? Match on distinctive keywords.
def keywords(rule):
    words = re.findall(r"[a-z']{4,}", rule.lower())
    stop = {'that', 'this', 'with', 'from', 'they', 'them', 'their', 'when',
            'what', 'into', 'over', 'than', 'then', 'also', 'your', 'have',
            'been', 'will', 'each', 'more', 'less', 'most', 'some', 'just',
            'like', 'does', 'make', 'used', 'uses', 'using', 'without'}
    return [w for w in words if w not in stop][:6]


print('  RULE -> CHECK COVERAGE')
print()
matched, unmatched = [], []
for r in rules:
    rs = r if isinstance(r, str) else str(r)
    kws = keywords(rs)
    hit = None
    for c in checks:
        ct = (c.get('rule', '') + ' ' + str(c.get('pattern', ''))).lower()
        if any(k in ct for k in kws):
            hit = c
            break
    if hit:
        matched.append((rs, hit.get('rule', '')))
    else:
        unmatched.append(rs)

print(f'  covered by a check: {len(matched)}')
print(f'  NOT covered:        {len(unmatched)}')
print()
print('  --- covered ---')
for r, c in matched:
    print(f'    {r[:66]:<68} -> {c[:44]}')
print()
print('  --- NOT covered (human-auditable) ---')
for r in unmatched:
    print(f'    {r[:100]}')
