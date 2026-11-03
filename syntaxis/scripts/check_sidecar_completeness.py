"""Does the rules.json sidecar capture EVERY rule the pack states?

The A/B runner extracts 38 DO NOT rules from the injected text. The
sidecar lists 36. That gap of 2 is either a sidecar defect or a
difference in what the two extractors mean by "rule".

This compares the two extractions directly, so the coverage denominator
is right. A coverage number computed over a subset is not a coverage
number.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

SYN = Path('/Users/brettgershon/.openclaw/workspace/projects/syntaxis')
PACK = SYN / 'packs' / 'creative-prose'

# The runner's own extractor (case-insensitive).
out = subprocess.run(
    ['node', '-e',
     "const {SyntaxisRuntime}=require(process.argv[1]);"
     "process.stdout.write(new SyntaxisRuntime(process.argv[2]).load().inject());",
     str(SYN / 'runtime' / 'js' / 'syntaxis-runtime'), str(PACK)],
    capture_output=True, text=True, timeout=120)
injected = out.stdout

runner_rules = []
for line in injected.split('\n'):
    m = re.search(r'DO NOT\s+(.+)', line, re.I)
    if m:
        runner_rules.append(line.strip().lstrip('-* '))

sidecar = json.loads((PACK / 'rules.json').read_text())
sidecar_texts = [r['text'] for r in sidecar['rules']]

print(f'  runner extractor: {len(runner_rules)} rules')
print(f'  sidecar:         {len(sidecar_texts)} rules')
print()

# Which runner rules are missing from the sidecar?
def norm(s):
    return re.sub(r'\s+', ' ', s).strip().lower()

sidecar_norm = {norm(t) for t in sidecar_texts}

missing = []
for r in runner_rules:
    rn = norm(r)
    # The sidecar's text is the JOINED rule, which may be longer than the
    # single line. Match on a prefix.
    if not any(sn.startswith(rn[:50]) or rn.startswith(sn[:50]) for sn in sidecar_norm):
        missing.append(r)

print(f'  in the runner extraction but NOT in the sidecar: {len(missing)}')
for r in missing:
    print(f'    {r[:110]}')
print()

# Which sidecar rules are NOT in the runner's list? (the sidecar joins
# wrapped lines, so it may have FEWER line-entries -- that is expected)
print('  sidecar rules whose first line is not in the runner list (expected: the joined ones):')
sidecar_norm_runner = {norm(r) for r in runner_rules}
extra = 0
for t in sidecar_texts:
    if norm(t) not in sidecar_norm_runner:
        first = norm(t)[:50]
        if not any(rn.startswith(first) for rn in sidecar_norm_runner):
            extra += 1
            print(f'    {t[:100]}')
print(f'    -> {extra} genuinely absent from the runner extraction')
print()

# Are there rules in the pattern BODIES that neither extractor catches?
print('  DO NOT / Do not occurrences in the raw pattern bodies:')
from pathlib import Path as P
for f in sorted((PACK / 'patterns').glob('*.json')):
    if f.name.endswith('.bak'):
        continue
    b = json.loads(f.read_text()).get('body', '')
    upper = len(re.findall(r'(?<![A-Za-z])DO NOT\b', b))
    mixed = len(re.findall(r'(?<![A-Za-z])Do not\b', b))
    lower = len(re.findall(r'(?<![A-Za-z])do not\b', b))
    if upper or mixed or lower:
        print(f'    {f.name:<26} "DO NOT" x{upper:<3} "Do not" x{mixed:<3} "do not" x{lower}')
