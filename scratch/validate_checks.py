"""Validate the new checks against the REAL prompt-2 outputs.

The regression is in the with-pack output (3 dialogue tags with -ly
modifiers, 14 -ly words). The new checks must catch it there, and must
NOT fire on the bare output or on correct prose.
"""
import json
import re
import subprocess
from pathlib import Path

REPORT = Path('/Users/brettgershon/.openclaw/workspace/projects/syntaxis/reports/creative-prose-ab-validation-2026-11-03.md')
lines = REPORT.read_text().split('\n')


def output(start_line, end_line):
    out = []
    inside = False
    for i in range(start_line - 1, min(end_line, len(lines))):
        l = lines[i]
        if l.strip().startswith('```'):
            if not inside:
                inside = True
                continue
            break
        if inside:
            out.append(l)
    return '\n'.join(out)


A1 = output(64, 83)
B1 = output(92, 109)
A2 = output(126, 186)
B2 = output(195, 226)

# Run the declared checks over each output.
script = r'''
const { runCheck } = require('/Users/brettgershon/.openclaw/workspace/projects/syntaxis/scripts/ab_check_runner.js');
const cfg = require('/Users/brettgershon/.openclaw/workspace/projects/syntaxis/packs/creative-prose/validation.json');
const fs = require('fs');
const out = JSON.parse(fs.readFileSync(process.argv[1], 'utf8'));
const hits = [];
for (const c of cfg.checks) hits.push(...runCheck(c, out));
console.log(JSON.stringify(hits.map(h => ({rule: h.rule, evidence: h.evidence}))));
'''

tmp = Path('/Users/brettgershon/.openclaw/workspace/main/scratch/_check_input.json')
for label, text in (('A1', A1), ('B1', B1), ('A2', A2), ('B2', B2)):
    tmp.write_text(json.dumps(text))
    res = subprocess.run(['/opt/homebrew/bin/node', '-e', script, str(tmp)],
                         capture_output=True, text=True, timeout=120)
    hits = json.loads(res.stdout) if res.stdout.strip() else []
    print(f'  {label}: {len(hits)} violations')
    for h in hits:
        print(f'      {h["rule"][:62]}')
        print(f'         {h["evidence"][:76]}')
    print()

print('  EXPECTED:')
print('    A1 (with pack, simple scene): few - the pack helped here')
print('    B1 (bare, simple scene):       the cliche + emotion-naming')
print('    A2 (with pack, dialogue):      MORE - the regression')
print('    B2 (bare, dialogue):           few')
