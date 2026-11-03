"""Show the actual sentences that trip each check, so I can tell a real
violation from a false positive by reading it -- not by trusting a count.
"""
import json
import re
import subprocess
from pathlib import Path

SYN = Path('/Users/brettgershon/.openclaw/workspace/projects/syntaxis')
R = SYN / 'reports'
PACK = SYN / 'packs' / 'creative-prose'
RUNNER = SYN / 'scripts' / 'ab_check_runner.js'

cfg = json.loads((PACK / 'validation.json').read_text())
ADVERB_CHECK = next(c for c in cfg['checks'] if 'adverb' in c.get('rule', '').lower() and c.get('kind') == 'pattern')
STOCK_CHECK = next(c for c in cfg['checks'] if 'stock comparison' in c.get('rule', '').lower())

def _flags(c):
    f = c.get('flags', 'gi') or 'gi'
    out = 0
    if 'i' in f: out |= re.I
    if 'm' in f: out |= re.M
    if 's' in f: out |= re.S
    return out


ADVERB_RE = re.compile(ADVERB_CHECK['pattern'], _flags(ADVERB_CHECK))
STOCK_RE = re.compile(STOCK_CHECK['pattern'], _flags(STOCK_CHECK))


def grab(lines, i):
    body, inside = [], False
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


def arms(name):
    lines = (R / name).read_text().split('\n')
    out, i = [], 0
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


name = 'creative-prose-ab-validation-2026-11-03-final.md'
pairs = arms(name)

for i, (a, b) in enumerate(pairs, 1):
    for side, text in (('A with pack', a), ('B bare', b)):
        for label, rx in (('ADVERB', ADVERB_RE), ('STOCK', STOCK_RE)):
            for m in rx.finditer(text):
                start = max(0, text.rfind('.', 0, m.start()) + 1)
                end = text.find('.', m.end())
                end = len(text) if end == -1 else end + 1
                sent = ' '.join(text[start:end].split())
                print(f'  p{i} {side:<11} {label:<7} matched={m.group(0)!r}')
                print(f'      sentence: {sent[:100]}')
    print()
