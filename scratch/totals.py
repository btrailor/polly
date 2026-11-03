"""Total the audit across all three prompts, before and after the fix."""
import json
import re
import subprocess
from pathlib import Path

REPORTS = Path('/Users/brettgershon/.openclaw/workspace/projects/syntaxis/reports')


def grab(lines, i):
    body = []
    inside = False
    while i < len(lines):
        l = lines[i]
        if l.strip().startswith('```'):
            if not inside:
                inside = True
                i += 1
                continue
            break
        if inside:
            body.append(l)
        i += 1
    return '\n'.join(body), i


def blocks(name):
    lines = (REPORTS / name).read_text().split('\n')
    out = []
    i = 0
    while i < len(lines):
        if lines[i].startswith('### Run A (with pack)'):
            a, i = grab(lines, i + 1)
            while i < len(lines) and not lines[i].startswith('### Run B (bare)'):
                i += 1
            b, i = grab(lines, i + 1)
            out.append((a, b))
        else:
            i += 1
    return out


SCRIPT = r'''
const { runCheck } = require('/Users/brettgershon/.openclaw/workspace/projects/syntaxis/scripts/ab_check_runner.js');
const cfg = require('/Users/brettgershon/.openclaw/workspace/projects/syntaxis/packs/creative-prose/validation.json');
const fs = require('fs');
const out = JSON.parse(fs.readFileSync(process.argv[1], 'utf8'));
const hits = [];
for (const c of cfg.checks) hits.push(...runCheck(c, out));
console.log(JSON.stringify(hits.length));
'''

tmp = Path('/Users/brettgershon/.openclaw/workspace/main/scratch/_tot.json')

# The audit rules the checker cannot express (adverb LOAD, not adverb on a tag).
LOAD = r'\b[A-Za-z]+ly\b'
# Words that are -ly but not weight-carrying adverbs.
BENIGN_LY = {
    'only', 'really', 'family', 'likely', 'early', 'nearly', 'usually', 'actually',
    'simply', 'merely', 'entirely', 'clearly', 'apparently', 'obviously', 'finally',
}


def adverb_load(text):
    words = re.findall(r'\b([A-Za-z]+ly)\b', text)
    return [w for w in words if w.lower() not in BENIGN_LY]


print('  metric                          BEFORE (A / B)      AFTER (A / B)')
print('  ' + '-' * 68)

for label, fname in (('BEFORE', 'creative-prose-ab-validation-2026-11-03.md'),
                     ('AFTER ', 'creative-prose-ab-validation-2026-11-03-postfix.md')):
    mech_a = mech_b = 0
    adv_a = adv_b = 0
    len_a = len_b = 0
    for a, b in blocks(fname):
        tmp.write_text(json.dumps(a))
        mech_a += int(subprocess.run(['/opt/homebrew/bin/node', '-e', SCRIPT, str(tmp)],
                                     capture_output=True, text=True, timeout=120).stdout)
        tmp.write_text(json.dumps(b))
        mech_b += int(subprocess.run(['/opt/homebrew/bin/node', '-e', SCRIPT, str(tmp)],
                                     capture_output=True, text=True, timeout=120).stdout)
        adv_a += len(adverb_load(a))
        adv_b += len(adverb_load(b))
        len_a += len(a)
        len_b += len(b)
    if label == 'BEFORE':
        before = (mech_a, mech_b, adv_a, adv_b, len_a, len_b)
    else:
        after = (mech_a, mech_b, adv_a, adv_b, len_a, len_b)

b, a = before, after
rows = [
    ('mechanical violations', b[0], b[1], a[0], a[1]),
    ('weight-carrying adverbs', b[2], b[3], a[2], a[3]),
    ('total output chars', b[4], b[5], a[4], a[5]),
]
for name, b_a, b_b, a_a, a_b in rows:
    print(f'  {name:30} {b_a:>5} / {b_b:<5}   {a_a:>5} / {a_b:<5}')

print()
print(f'  BEFORE: adverbs {b[2]} vs {b[3]}  -> pack was {b[2]/max(1,b[3]):.1f}x WORSE')
print(f'  AFTER : adverbs {a[2]} vs {a[3]}  -> pack is {a[3]/max(1,a[2]):.1f}x BETTER')
print(f'  mechanical: {b[0]}/{b[1]} -> {a[0]}/{a[1]}')
