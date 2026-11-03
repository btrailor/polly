"""What is actually in the 13-prompt full-context result?

The headline numbers:
  raw violations:        with-pack 6, bare 6   (TIED)
  per 100 sentences:     with-pack 1.42, bare 1.61
  per 100 words:         with-pack 0.11, bare 0.11  (TIED)

The earlier 3-prompt, truncated-pack run read 2.6x. Three things differ:
the pack is complete now (9220 tokens, not 8192), the sample is 13
prompts, and the 10 new prompts were chosen to exercise rules that have
NO mechanical check.

That last point matters: if a prompt targets a rule with no check, the
check cannot see whether the pack helped. So the measurement is blind to
exactly the rules the new prompts were built for.

This prints which rules the violations belong to, and which prompts
target unchecked rules -- so the size of the blind spot is a number.
"""
import json
import re
import subprocess
from pathlib import Path

SYN = Path('/Users/brettgershon/.openclaw/workspace/projects/syntaxis')
PACK = SYN / 'packs' / 'creative-prose'
REPORT = SYN / 'reports' / 'creative-prose-ab-validation-2026-11-03-fullctx.md'
RUNNER = SYN / 'scripts' / 'ab_check_runner.js'

cfg = json.loads((PACK / 'validation.json').read_text())
rules = json.loads((PACK / 'rules.json').read_text())['rules']
checked = {c['ruleId'] for c in cfg['checks'] if c.get('ruleId')}
rule_text = {r['id']: r['text'] for r in rules}


def grab(text):
    m = re.search(r'```\n(.*?)\n```', text, re.S)
    return m.group(1) if m else ''


text = REPORT.read_text()
sections = re.split(r'^## Prompt \d+: ', text, flags=re.M)[1:]

print('  which rule did each violation belong to?')
print()
blind = set()
for sec in sections:
    label = sec.split('\n', 1)[0].strip()
    a_m = re.search(r'### Run A \(with pack\)(.*?)### Run B \(bare\)', sec, re.S)
    if not a_m:
        continue
    a_text = grab(a_m.group(1))
    b_text = grab(sec[a_m.end():])

    # Which rules does THIS prompt target?
    p = next((p for p in cfg['prompts'] if p['label'] == label), None)
    targets = p.get('exercises', []) if p else []
    unchecked_targets = [t for t in targets if t not in checked]
    if unchecked_targets:
        blind.update(unchecked_targets)

    for side, t in (('A', a_text), ('B', b_text)):
        if not t.strip():
            continue
        tmp = Path(f'/tmp/_audit_{side}.txt')
        tmp.write_text(t)
        proc = subprocess.run(
            ['node', str(RUNNER), '--pack', str(PACK), '--input', str(tmp), '--json'],
            capture_output=True, text=True, timeout=120)
        try:
            data = json.loads(proc.stdout)
        except Exception:
            continue
        for v in data.get('violations', []):
            rid = v.get('ruleId', '?')
            tgt = 'TARGETED' if rid in targets else ('checked-rule' if rid in checked else 'other')
            print(f'    {side}  {label[:34]:<36} {rid:<28} {tgt}')

print()
print('  the blind spot:')
print(f'    rules the 13 prompts target that have NO mechanical check: {len(blind)}')
for r in sorted(blind):
    print(f'      {r:<32} {rule_text.get(r, "")[:60]}')
print()
print(f'    rules with a check that the prompts never target: '
      f'{len([c for c in checked if c not in {t for p in cfg["prompts"] for t in p.get("exercises", [])}])}')
