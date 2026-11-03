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
            break
        if inside:
            out.append(l)
    return '\n'.join(out)


A2 = output(126, 186)
B2 = output(195, 226)

# Every -ly word, and its sentence.
def adverbs(text):
    found = []
    for sent in re.split(r'(?<=[.!?])\s+', text):
        for m in re.finditer(r'\b([A-Za-z]+ly)\b', sent):
            found.append((m.group(1), sent.strip()[:110]))
    return found

print('=== RUN A (with pack), prompt 2: adverbs and their sentences ===')
for w, s in adverbs(A2):
    print(f'  {w:14} | {s}')
print()
print(f'  A total: {len(adverbs(A2))}')
print()
print('=== RUN B (bare), prompt 2: adverbs ===')
for w, s in adverbs(B2):
    print(f'  {w:14} | {s}')
print()
print(f'  B total: {len(adverbs(B2))}')
