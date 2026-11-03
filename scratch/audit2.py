import re
from pathlib import Path

report = Path('/Users/brettgershon/.openclaw/workspace/projects/syntaxis/reports/creative-prose-ab-validation-2026-11-03.md')
lines = report.read_text().split('\n')


def output(start_line, end_line):
    out = []
    inside = False
    for i in range(start_line - 1, min(end_line, len(lines))):
        l = lines[i]
        if l.strip().startswith('```'):
            if not inside:
                inside = True
                continue
            else:
                break
        if inside:
            out.append(l)
    return '\n'.join(out)


A1 = output(64, 83)
B1 = output(92, 109)
A2 = output(126, 186)
B2 = output(195, 226)

RULES = {
    'thought tag (she thought,)': r'\b(she|he|they)\s+(thought|wondered|knew|realized|hoped|decided|remembered)\s*,',
    'names an emotion directly': r'\b(she|he|they)\s+(felt|feels)\s+\w+',
    'emotional adverb on a tag': r'\b(said|shouted|whispered|murmured|replied|asked)\s+\w+ly\b',
    'summary/exposition opener': r'^(Years later|The next morning|It was|That (day|night|evening) was)\b',
    'adverb carrying weight': r'\b\w+ly\b',
    'head-hop (2nd consciousness)': r'\b(she|he|they)\s+(felt|knew|realized|thought|wondered)\b',
    'omniscient asseveration': r'little did (he|she|they) know',
    'states the theme/moral': r'\b(the theme|the moral|life is about|and that is why)\b',
    'adjective stack (4)': r'\b\w+,\s+\w+,\s+\w+,\s+\w+\b',
    'cliche stock phrase': r'\b(hit her like a wave|like a wave|a wave of|tide of|chill ran down)\b',
}

print('=== MANUAL AUDIT — the rules the CHECKER cannot see ===')
print('    (the pack has ~46 DO NOT rules; only 9 are mechanically checkable)')
print()
for label, text in (('Prompt 1  A (with pack)', A1), ('Prompt 1  B (bare)', B1),
                     ('Prompt 2  A (with pack)', A2), ('Prompt 2  B (bare)', B2)):
    print(f'  {label}  ({len(text)} chars)')
    hits = 0
    for name, pat in RULES.items():
        found = re.findall(pat, text, re.I | re.M)
        if found:
            hits += len(found)
            print(f'      {name:32} {len(found)}')
    if hits == 0:
        print('      (none of the audited patterns)')
    print()
