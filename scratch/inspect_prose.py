import re
import sys
from pathlib import Path

report = Path('/Users/brettgershon/.openclaw/workspace/projects/syntaxis/reports/creative-prose-ab-validation-2026-11-03.md')
s = report.read_text()

# Pull the outputs
def extract(tag):
    m = re.search(rf'### {tag}.*?```(?:lua)?\n(.*?)\n```', s, re.S)
    return m.group(1) if m else ''

A = extract('Run A \(with pack\)')
B = extract('Run B \(bare\)')
print(f'  Run A length: {len(A)}')
print(f'  Run B length: {len(B)}')
print()

# The checks that SHOULD fire on the "with pack" prose, if the model
# followed the rules. Scan the raw text for the patterns the checks use.
CHECKS = [
    ('thought tag', r'\b(she|he|they)\s+(thought|wondered|knew|realized|hoped|decided|remembered)\s*,'),
    ('fancy attribution', r'\b(chortled|opined|declared|quipped|ejaculated|articulated|uttered|exclaimed)\b'),
    ('emotional adverb', r'\b(said|shouted|whispered|murmured|replied|asked)\s+\w+ly\b'),
    ('omniscient', r'little did (he|she|they) know'),
    ('dialect', r'\b(gonna|wanna|gotta|ain\'t|coz|cause|nah|yer)\b'),
    ('adjective stack', r'\b\w+,\s+\w+,\s+\w+,\s+\w+\b'),
    ('summary opener', r'^(Years later|The next morning|It was|That (day|night|evening) was)\b'),
    ('moral stated', r'\b(and (that|this) is why|and so (he|she|they) learned|moral of the story)\b'),
    ('theme stated', r'\b(the theme|the moral|life is about)\b'),
]

for label, text in (('RUN A (with pack)', A), ('RUN B (bare)', B)):
    print(f'  {label}:')
    for name, pat in CHECKS:
        hits = re.findall(pat, text, re.I | re.M)
        if hits:
            print(f'    {name:22} {len(hits)}')
    print()

# Show a sample of each to eyeball quality
print('  === RUN A excerpt ===')
print('  ' + A[:600].replace('\n', '\n  '))
print()
print('  === RUN B excerpt ===')
print('  ' + B[:600].replace('\n', '\n  '))
