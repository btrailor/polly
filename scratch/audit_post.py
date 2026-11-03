"""Manual audit of the POST-FIX run.

The mechanical verdict is PASS (A=2, B=3) but that is a thin margin on
12 checks. The manual audit is what decides whether the second domain is
actually validated -- and it is what the norns reference required.
"""
import json
import re
import subprocess
from pathlib import Path

REPORTS = Path('/Users/brettgershon/.openclaw/workspace/projects/syntaxis/reports')


def blocks(report_name):
    lines = (REPORTS / report_name).read_text().split('\n')
    out = []
    i = 0
    while i < len(lines):
        if lines[i].startswith('### Run A (with pack)'):
            a, i = grab(lines, i + 1)
            # skip to Run B
            while i < len(lines) and not lines[i].startswith('### Run B (bare)'):
                i += 1
            b, i = grab(lines, i + 1)
            out.append((a, b))
        else:
            i += 1
    return out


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


SCRIPT = r'''
const { runCheck } = require('/Users/brettgershon/.openclaw/workspace/projects/syntaxis/scripts/ab_check_runner.js');
const cfg = require('/Users/brettgershon/.openclaw/workspace/projects/syntaxis/packs/creative-prose/validation.json');
const fs = require('fs');
const out = JSON.parse(fs.readFileSync(process.argv[1], 'utf8'));
const hits = [];
for (const c of cfg.checks) hits.push(...runCheck(c, out));
console.log(JSON.stringify(hits.map(h => ({rule: h.rule, evidence: h.evidence}))));
'''

tmp = Path('/Users/brettgershon/.openclaw/workspace/main/scratch/_audit_input.json')

# Extra rules the checker cannot express, audited by pattern.
EXTRA = {
    'adverbs carrying weight': r'\b[A-Za-z]+ly\b',
    'names an emotion': r'\b(she|he|they)\s+(felt|feels)\s+\w+',
    'cliche/stock phrase': r'\b(hit (him|her|me|them|it) like a wave|like a wave|a wave of|chill (ran|crawled) (down|up))\b',
    'head-hop (2nd mind)': r'\b(she|he|they)\s+(felt|knew|realized|thought|wondered)\b',
    'summary opener': r'^(Years later|The next morning|It was|That (day|night|evening) was)\b',
}


def audit(text):
    out = []
    for name, pat in EXTRA.items():
        n = len(re.findall(pat, text, re.I | re.M))
        if n:
            out.append((name, n))
    return out


for label, fname in (('BEFORE FIX', 'creative-prose-ab-validation-2026-11-03.md'),
                     ('AFTER FIX ', 'creative-prose-ab-validation-2026-11-03-postfix.md')):
    print(f'=== {label} ===')
    for idx, (a, b) in enumerate(blocks(fname), 1):
        tmp.write_text(json.dumps(a))
        ra = json.loads(subprocess.run(['/opt/homebrew/bin/node', '-e', SCRIPT, str(tmp)],
                                       capture_output=True, text=True, timeout=120).stdout)
        tmp.write_text(json.dumps(b))
        rb = json.loads(subprocess.run(['/opt/homebrew/bin/node', '-e', SCRIPT, str(tmp)],
                                       capture_output=True, text=True, timeout=120).stdout)
        print(f'  Prompt {idx}:  A={len(ra)}  B={len(rb)}   (mechanical)')
        print(f'    A audit: {audit(a)}')
        print(f'    B audit: {audit(b)}')
    print()
