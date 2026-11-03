"""Is the length confound real, and in which direction?

The advisory in the post-fix audit said the with-pack output is ~36%
longer. Prompt 1 measures 323 vs 368 -- SHORTER. So either the claim was
wrong, or it holds only for some prompts. Either way it needs checking
per prompt, and the violation RATE (per 100 words) is the comparable
measure, not the raw count.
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


def words(t):
    return len(t.split())


def adverb_load(t):
    benign = {'only', 'really', 'family', 'likely', 'early', 'nearly', 'usually',
              'actually', 'simply', 'merely', 'entirely', 'clearly', 'apparently',
              'obviously', 'finally'}
    return [w for w in re.findall(r'\b([A-Za-z]+ly)\b', t) if w.lower() not in benign]


print('  prompt   A words  B words   ratio    A adv  B adv   per-100w A  per-100w B')
print('  ' + '-' * 82)

for label, fname in (('BEFORE', 'creative-prose-ab-validation-2026-11-03.md'),
                     ('AFTER ', 'creative-prose-ab-validation-2026-11-03-postfix.md')):
    print(f'  --- {label} ---')
    tot_a_words = tot_b_words = tot_a_adv = tot_b_adv = 0
    for idx, (a, b) in enumerate(arms(fname), 1):
        wa, wb = words(a), words(b)
        aa, ab = len(adverb_load(a)), len(adverb_load(b))
        tot_a_words += wa; tot_b_words += wb
        tot_a_adv += aa; tot_b_adv += ab
        rate_a = 100 * aa / max(1, wa)
        rate_b = 100 * ab / max(1, wb)
        print(f'  {idx:>6}   {wa:>8} {wb:>8}  {wa/max(1,wb):>5.2f}x {aa:>7} {ab:>7} '
              f'{rate_a:>12.1f} {rate_b:>12.1f}')
    rate_a = 100 * tot_a_adv / max(1, tot_a_words)
    rate_b = 100 * tot_b_adv / max(1, tot_b_words)
    print(f'  {"TOTAL":>6}   {tot_a_words:>8} {tot_b_words:>8}  {tot_a_words/max(1,tot_b_words):>5.2f}x '
          f'{tot_a_adv:>7} {tot_b_adv:>7} {rate_a:>12.1f} {rate_b:>12.1f}')
    print()
