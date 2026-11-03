"""Which of the pack's DO NOT rules are actually CHECKED?

The pack's rules live in the injected pack text; the A/B's
validation.json declares checks. Each check covers one rule. The gap is
the coverage question: rules stated but never verified are rules the pack
claims to enforce and does not.

This finds the gap so it can be closed deliberately -- by adding a
mechanical check where one is possible, and by marking the rest as
human-auditable so the gap is visible rather than implied.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

SYN = Path('/Users/brettgershon/.openclaw/workspace/projects/syntaxis')
PACK = SYN / 'packs' / 'creative-prose'

cfg = json.loads((PACK / 'validation.json').read_text())
checks = cfg['checks']

# Reuse the runner's own injection so the rules are exactly what the
# model sees.
sys.path.insert(0, str(SYN / 'scripts'))

# The runner injects via its runtime loader; replicate the rule
# extraction directly from the pattern files, which is where the text
# lives.
rules = []
for f in sorted((PACK / 'patterns').glob('*.json')):
    if f.name.endswith('.bak'):
        continue
    raw = f.read_text()
    for m in re.finditer(r'DO NOT\s+([^\n"\\]+)', raw):
        line = m.group(0).strip()
        # Unescape JSON-style quoting artifacts
        line = line.replace('\\n', ' ').replace('\\"', '"').strip()
        rules.append((f.name, line))

# Deduplicate on the rule text
seen = set()
uniq = []
for fname, rule in rules:
    key = re.sub(r'\s+', ' ', rule.lower())
    if key not in seen:
        seen.add(key)
        uniq.append((fname, rule))

print(f'  pattern files:  {len(list((PACK / "patterns").glob("*.json")))}')
print(f'  DO NOT rules:   {len(uniq)}')
print(f'  declared checks: {len(checks)}')
print()


def keywords(rule):
    words = re.findall(r"[a-z']{4,}", rule.lower())
    stop = {'that', 'this', 'with', 'from', 'they', 'them', 'their', 'when',
            'what', 'into', 'over', 'than', 'then', 'also', 'your', 'have',
            'been', 'will', 'each', 'more', 'less', 'most', 'some', 'just',
            'like', 'does', 'make', 'used', 'uses', 'using', 'without',
            'only', 'there', 'here', 'every', 'other', 'these', 'those',
            'same', 'both', 'such', 'very', 'much', 'many', 'well', 'even'}
    return [w for w in words if w not in stop][:7]


def check_covers(check, kws):
    blob = ' '.join(str(check.get(k, '')) for k in ('rule', 'pattern', 'description', 'note'))
    blob = blob.lower()
    return sum(1 for k in kws if k in blob)


matched, unmatched = [], []
for fname, rule in uniq:
    kws = keywords(rule)
    best, best_score = None, 0
    for c in checks:
        score = check_covers(c, kws)
        if score > best_score:
            best, best_score = c, score
    if best_score >= 2:
        matched.append((fname, rule, best.get('rule', ''), best_score))
    else:
        unmatched.append((fname, rule))

print(f'  covered by a check (>=2 keyword hits): {len(matched)}')
print(f'  NOT covered:                           {len(unmatched)}')
print()
print('  --- covered ---')
for fname, rule, c, sc in matched:
    print(f'    [{fname[:22]:<22}] {rule[:56]:<58} -> {c[:36]}')
print()
print(f'  --- NOT covered ({len(unmatched)}) — the real gap ---')
for fname, rule in unmatched:
    print(f'    [{fname[:22]:<22}] {rule[:88]}')
