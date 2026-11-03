"""Show what the corrected checks actually flag, and where."""
import json
import re
import subprocess
from pathlib import Path

SYN = Path('/Users/brettgershon/.openclaw/workspace/projects/syntaxis')
R = SYN / 'reports'
PACK = SYN / 'packs' / 'creative-prose'
RUNNER = SYN / 'scripts' / 'ab_check_runner.js'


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


def check(text, tag):
    inp = Path(f'/tmp/_vv_{tag}.txt')
    inp.write_text(text)
    proc = subprocess.run(
        ['node', str(RUNNER), '--pack', str(PACK), '--input', str(inp), '--json'],
        capture_output=True, text=True, timeout=120)
    data = json.loads(proc.stdout)
    return data.get('violations', [])


name = 'creative-prose-ab-validation-2026-11-03-corrected.md'
pairs = arms(name)
for i, (a, b) in enumerate(pairs, 1):
    for side, text in (('A with pack', a), ('B bare', b)):
        viols = check(text, f'{side[0]}{i}')
        print(f'  prompt {i}, {side}: {len(viols)} violation(s)')
        for v in viols:
            print(f'      rule    : {v.get("rule", "?")[:78]}')
            print(f'      evidence: {v.get("evidence", "?")[:78]}')
        # Show the offending sentence.
        for v in viols:
            ev = v.get('evidence', '')
            for sent in re.split(r'(?<=[.!?])\s+', text):
                if any(w in sent.lower() for w in re.findall(r'[a-z]+ly\b', ev.lower())):
                    print(f'      text    : {sent.strip()[:78]}')
                    break
        print()
