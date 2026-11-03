"""Attribute every violation in a report to a rule, and count them.

Answers the question the 13-prompt run raised: of the 12 violations,
which rules do they belong to, and are they the rules the prompts were
built to exercise?
"""
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

SYN = Path('/Users/brettgershon/.openclaw/workspace/projects/syntaxis')
PACK = SYN / 'packs' / 'creative-prose'
RUNNER = SYN / 'scripts' / 'ab_check_runner.js'

cfg = json.loads((PACK / 'validation.json').read_text())
rules = {r['id']: r['text'] for r in json.loads((PACK / 'rules.json').read_text())['rules']}
checked = {c['ruleId'] for c in cfg['checks'] if c.get('ruleId')}
prompts_by_label = {p['label']: p for p in cfg['prompts']}


def grab(text):
    m = re.search(r'```\n(.*?)\n```', text, re.S)
    return m.group(1) if m else ''


def run(text, tag):
    tmp = Path(f'/tmp/_prof_{tag}.txt')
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

per_rule = Counter()
per_arm = Counter()
targeted_hits = 0
blind_hits = 0

for sec in sections:
    label = sec.split('\n', 1)[0].strip()
    m = re.search(r'### Run A \(with pack\)(.*?)### Run B \(bare\)', sec, re.S)
    if not m:
        continue
    targets = prompts_by_label.get(label, {}).get('exercises', [])
    for side, body in (('A', m.group(1)), ('B', sec[m.end():])):
        t = grab(body)
        if not t.strip():
            continue
        for v in run(t, side):
            rid = v.get('ruleId') or '?'
            per_rule[rid] += 1
            per_arm[side] += 1
            if rid in targets:
                targeted_hits += 1
            elif rid in checked:
                blind_hits += 1

print('  violations by rule:')
for rid, n in per_rule.most_common():
    tag = 'CHECKED' if rid in checked else 'NO CHECK'
    print(f'    {rid:<32} {n:>3}  {tag:<9} {rules.get(rid, "")[:56]}')
print()
print(f'  total violations: {sum(per_rule.values())}   with-pack {per_arm["A"]}  bare {per_arm["B"]}')
print()
print(f'  violations on a rule the prompt TARGETED: {targeted_hits}')
print(f'  violations on a checked rule the prompt did NOT target: {blind_hits}')
print()
exercised = {t for p in cfg['prompts'] for t in p.get('exercises', [])}
print(f'  rules the prompts target: {len(exercised)}')
print(f'    of those, WITH a mechanical check: {len(exercised & checked)}')
print(f'    of those, WITHOUT one (blind spot): {len(exercised - checked)}')
