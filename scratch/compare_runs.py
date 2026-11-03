"""Compare the three creative-prose A/B runs on the fair measure.

  BEFORE  : no cap, pack had the three self-defeating instructions
  AFTER   : no cap, pack fixed
  CAPPED  : per-prompt caps, so both arms wrote the same amount

The question each run answers differently:
  BEFORE vs AFTER  -> did the pack fix work?
  AFTER  vs CAPPED -> how much of the apparent win was a length artefact?
"""
import re
from pathlib import Path

R = Path('/Users/brettgershon/.openclaw/workspace/projects/syntaxis/reports')

BENIGN = {'only', 'really', 'family', 'likely', 'early', 'nearly', 'usually',
          'actually', 'simply', 'merely', 'entirely', 'clearly', 'apparently',
          'obviously', 'finally'}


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


def stats(t):
    words = len(t.split())
    sents = max(1, len([s for s in re.split(r'(?<=[.!?])\s+', t) if s.strip()]))
    adv = [w for w in re.findall(r'\b([A-Za-z]+ly)\b', t) if w.lower() not in BENIGN]
    return words, sents, adv


RUNS = [
    ('BEFORE (no cap)', 'creative-prose-ab-validation-2026-11-03.md'),
    ('AFTER  (no cap)', 'creative-prose-ab-validation-2026-11-03-postfix.md'),
    ('CAPPED (per-prompt)', 'creative-prose-ab-validation-2026-11-03-lengthcapped.md'),
]

print('  ADVERB LOAD -- the metric the pack actually governs')
print()
print(f"  {'run':<22} {'arm':<10} {'words':>7} {'sents':>7} {'adv':>5} {'adv/100s':>9}")
print('  ' + '-' * 64)
for label, fname in RUNS:
    pairs = arms(fname)
    for side, idx in (('A with pack', 0), ('B bare', 1)):
        w = s = a = 0
        for pair in pairs:
            ww, ss, aa = stats(pair[idx])
            w += ww; s += ss; a += len(aa)
        print(f'  {label:<22} {side:<10} {w:>7} {s:>7} {a:>5} {100*a/max(1,s):>9.2f}')
    print()

print('  The with-pack arm, normalised per sentence:')
print()
rows = []
for label, fname in RUNS:
    pairs = arms(fname)
    w = s = a = 0
    for pair in pairs:
        ww, ss, aa = stats(pair[0])
        w += ww; s += ss; a += len(aa)
    rows.append((label, 100 * a / max(1, s), a))
base = rows[0][1]
for label, rate, raw in rows:
    delta = rate - base
    print(f'  {label:<22} {rate:>6.2f} adv/100s   (raw {raw:>2})   '
          f'{delta:>+7.2f} vs BEFORE  ({100*delta/base:>+5.1f}%)')
