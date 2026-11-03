import re
from pathlib import Path

report = Path('/Users/brettgershon/.openclaw/workspace/projects/syntaxis/reports/creative-prose-ab-validation-2026-11-03.md')
s = report.read_text()

# Extract each prompt's A and B outputs in order.
blocks = re.split(r'### Prompt ', s)[1:]
for b in blocks:
    label = b.split('\n')[0].strip()
    print('=' * 78)
    print(f'PROMPT: {label}')
    for tag, name in (('Run A \\(with pack\\)', 'A'), ('Run B \\(bare\\)', 'B')):
        m = re.search(rf'### {tag}.*?```(?:lua)?\n(.*?)\n```', b, re.S)
        out = m.group(1) if m else ''
        # strip trailing report boilerplate
        out = out.split('\n## ')[0]
        print(f'  --- {name} ({len(out)} chars) ---')
        print('  ' + out.strip()[:1500].replace('\n', '\n  '))
        print()
