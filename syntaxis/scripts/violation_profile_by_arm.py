"""Per-arm, per-rule violation counts.

The aggregate says 6 vs 6. This says WHICH rules differ -- which is the
difference between "the pack helps on some rules and hurts on others"
and "the pack does nothing".
"""
import json
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

SYN = Path('/Users/brettgershon/.openclaw/workspace/projects/syntaxis')
PACK = SYN / 'packs' / 'creative-prose'
RUNNER = SYN / 'scripts' / 'ab_check_runner.js'

cfg = json.loads((PACK / 'validation.json').read_text())
rules = {r['id']: r['text'] for r in json.loads((PACK / 'rules.json').read_text())['rules']}
prompts_by_label = {p['label']: p for p in cfg['prompts']}


def grab(text):
    m = re.search(r'```\n(.*?)\n```', text, re.S)
    return m.group(1) if m else ''


def run(text, tag):
    tmp = Path(f'/tmp/_pba_{tag}.txt')
    tmp.write_text(text)
    proc = subprocess.run(
        ['node', str(RUNNER), '--pack', str(PACK), '--input', str(tmp), '--json'],
        capture_output=True, text=True, timeout=120)
    try:
        return json.loads(proc.stdout).get('violations', [])
    except Exception:
        return []


report = Path(sys.argv[1])
text = report.read_text()
sections = re.split(r'^## Prompt \d+: ', text, flags=re.M)[1:]

by_rule = defaultdict(Counter)
prompts_touching = defaultdict(set)

for sec in sections:
    label = sec.split('\n', 1)[0].strip()
    m = re.search(r'### Run A \(with pack\)(.*?)### Run B \(bare\)', sec, re.S)
    if not m:
        continue
    for side, body in (('A', m.group(1)), ('B', sec[m.end():])):
        t = grab(body)
        if not t.strip():
            continue
        for v in run(t, side):
            rid = v.get('ruleId') or '?'
            by_rule[rid][side] += 1
            prompts_touching[rid].add(label)

print('  per-rule, per-arm (A = with pack, B = bare):')
print()
print(f"  {'rule':<32} {'A':>3} {'B':>3}   {'delta':>6}  prompts")
print('  ' + '-' * 88)
for rid in sorted(by_rule, key=lambda r: -(by_rule[r]['A'] + by_rule[r]['B'])):
    c = by_rule[rid]
    d = c['A'] - c['B']
    n = len(prompts_touching[rid])
    mark = 'pack helps' if d < 0 else ('pack hurts' if d > 0 else 'tie')
    print(f"  {rid:<32} {c['A']:>3} {c['B']:>3}   {d:>+6}  {n:>2} prompt(s)  {mark}")
    print(f"      {rules.get(rid, '')[:96]}")

print()
print('  reading it: a rule where the pack helps is one where the bare arm')
print('  trips the rule MORE often. The aggregate (6 vs 6) hides this.')
