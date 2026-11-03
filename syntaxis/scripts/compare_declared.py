"""Measure what the SPEC measures, not what my probe measured.

My earlier probe counted every '-ly' word. The pack's rules target
adverbs ATTACHED TO SPEECH VERBS ('said angrily') and a handful of
other specific shapes. Those are different metrics, and the pack's own
declared checks are the authoritative ones.

This runs the pack's declared checks over every output from all three
A/B runs and reports the violation rate per 100 sentences -- the fair,
length-normalised measure -- for both arms.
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
CHECKS = cfg['checks']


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


def run_checks(text):
    tmp = Path('/tmp/_abcheck_input.txt')
    tmp.write_text(text)
    proc = subprocess.run(
        ['node', str(RUNNER), '--pack', str(PACK), '--input', str(tmp), '--json'],
        capture_output=True, text=True, timeout=120)
    if proc.returncode != 0:
        return None, proc.stderr[:300]
    try:
        data = json.loads(proc.stdout)
    except json.JSONDecodeError:
        return None, proc.stdout[:300]
    return data, None


def sents(t):
    return max(1, len([s for s in re.split(r'(?<=[.!?])\s+', t) if s.strip()]))


RUNS = [
    ('BEFORE (no cap)', 'creative-prose-ab-validation-2026-11-03.md'),
    ('AFTER  (no cap)', 'creative-prose-ab-validation-2026-11-03-postfix.md'),
    ('CAPPED (per-prompt)', 'creative-prose-ab-validation-2026-11-03-lengthcapped.md'),
]

print('  DECLARED CHECKS -- the metric the pack actually governs')
print()
print(f"  {'run':<22} {'arm':<12} {'viol':>5} {'sents':>6} {'per100s':>8}  per-check breakdown")
print('  ' + '-' * 115)

summary = {}
for label, fname in RUNS:
    pairs = arms(fname)
    for side, idx in (('A with pack', 0), ('B bare', 1)):
        tot_v = tot_s = 0
        per_check = {}
        for pi, pair in enumerate(pairs):
            data, err = run_checks(pair[idx])
            if data is None:
                print(f'  ! check runner failed: {err}')
                break
            viols = data.get('violations', data if isinstance(data, list) else [])
            n = len(viols)
            tot_v += n
            tot_s += sents(pair[idx])
            for v in viols:
                rule = v.get('rule', '?')[:34]
                per_check[rule] = per_check.get(rule, 0) + 1
        rate = 100 * tot_v / max(1, tot_s)
        summary[(label, side)] = (tot_v, tot_s, rate)
        bd = ', '.join(f'{k}:{v}' for k, v in sorted(per_check.items(), key=lambda kv: -kv[1])[:3])
        print(f'  {label:<22} {side:<12} {tot_v:>5} {tot_s:>6} {rate:>8.2f}  {bd or "(none)"}')
    print()

print('  The with-pack arm, per 100 sentences:')
print()
for label, _ in RUNS:
    a = summary[(label, 'A with pack')]
    b = summary[(label, 'B bare')]
    verdict = 'pack WINS' if a[2] < b[2] else ('tie' if a[2] == b[2] else 'pack LOSES')
    print(f'  {label:<22} A={a[2]:>6.2f}  B={b[2]:>6.2f}   -> {verdict}')
