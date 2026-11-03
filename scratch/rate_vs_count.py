"""Which measure is right: raw count, or rate per 100 words?

Raw count penalises the with-pack arm for writing more, which is not a
violation of the pack's rules. Rate per 100 words is the comparable
measure. But rate has its own bias: a model that writes dense, short
sentences produces fewer opportunities per word.

The honest answer: report BOTH, and make the harness measure the thing
that matters -- violations per word AND per sentence.

The A/B needs a length control. The cheapest correct control is to
CONSTRAIN the output length for both arms, so the arms are comparable by
construction rather than by post-hoc rate normalisation.
"""
import re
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


def arms(name):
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


def stats(t):
    words = len(t.split())
    sents = [s for s in re.split(r'(?<=[.!?])\s+', t) if s.strip()]
    benign = {'only', 'really', 'family', 'likely', 'early', 'nearly', 'usually',
              'actually', 'simply', 'merely', 'entirely', 'clearly', 'apparently',
              'obviously', 'finally'}
    adv = [w for w in re.findall(r'\b([A-Za-z]+ly)\b', t) if w.lower() not in benign]
    return words, len(sents), len(adv)


print('  Three measures, before and after:')
print()
print('  prompt   | BEFORE: adv/100w  adv/sent | AFTER: adv/100w  adv/sent')
print('  ' + '-' * 66)
for idx in range(3):
    row = []
    for fname in ('creative-prose-ab-validation-2026-11-03.md',
                  'creative-prose-ab-validation-2026-11-03-postfix.md'):
        a, b = arms(fname)[idx]
        wa, sa, aa = stats(a)
        wb, sb, ab = stats(b)
        row.append((100 * aa / max(1, wa), 100 * ab / max(1, wb),
                    100 * aa / max(1, sa), 100 * ab / max(1, sb)))
    (ba, bb, bas, bbs), (aa2, ab2, aas, abs2) = row
    print(f'  {idx+1:>6}    |    {ba:>5.2f}    {bb:>5.2f}   {bas:>7.2f} {bbs:>6.2f}  |'
          f'    {aa2:>5.2f}    {ab2:>5.2f}   {aas:>7.2f} {abs2:>6.2f}')

print()
print('  Reading it:')
print('    - per WORD, the pack is worse than bare both before AND after.')
print('    - per SENTENCE is the fairer measure (a sentence is a chance to')
print('      violate a rule, and longer output has more sentences).')
print()
print('  The with-pack arm writes ~1.39x the words, so it has ~1.39x the')
print('  opportunities. Neither raw count nor rate is clean.')
print()
print('  THE FIX IS A LENGTH CONTROL: constrain both arms to the same word')
print('  budget, so the arms are comparable by construction.')
