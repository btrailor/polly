"""Evaluate the specialist's first live output.

The specialist delivered prose -- but as a TOOL CALL EMITTED AS TEXT
(a JSON string in a text block), so the runtime never executed it and
no file landed. The prose is in the transcript, so it can still be
evaluated, and this is the first time the pack has been measured
THROUGH A SPECIALIST rather than against a bare model.

Two things to measure:
  1. the mechanical checks -- do they catch anything?
  2. the rules the checks CANNOT see -- read by eye, because that is
     exactly the blind spot the audit identified

The point of the blind spot: if the specialist's own output violates a
rule that no check covers, that is the blind spot showing up in the
wild, and it is worth capturing as a real example.
"""
import json
import re
import subprocess
from pathlib import Path

SYN = Path('/Users/brettgershon/.openclaw/workspace/projects/syntaxis')
PACK = SYN / 'packs' / 'creative-prose'
SCENE = Path('/Users/brettgershon/.openclaw/workspace/main/scratch/scene1.txt')

t = SCENE.read_text()
words = len(t.split())
sents = [x for x in re.split(r'(?<=[.!?])\s+', t) if x.strip()]

print(f'  length: {words} words (asked for ~300)   sentences: {len(sents)}')
print()

# --- 1. the mechanical checks ---
tmp = Path('/tmp/_scene1.txt')
tmp.write_text(t)
proc = subprocess.run(
    ['node', str(SYN / 'scripts' / 'ab_check_runner.js'),
     '--pack', str(PACK), '--input', str(tmp), '--json'],
    capture_output=True, text=True, timeout=180)
viols = json.loads(proc.stdout).get('violations', [])
print(f'  MECHANICAL VIOLATIONS: {len(viols)}')
for v in viols:
    print(f"    {v.get('ruleId', '?'):<44} {v.get('evidence', '')[:44]}")
print()

# --- 2. the rules the checks CANNOT see ---
# The named-emotion rule, read by eye rather than by pattern.
print('  RULES NO CHECK COVERS -- read by eye:')
print()

EYE = {
    'names an emotion (R-character-interiority-02)': [
        r'\b(?:felt|feels|feeling)\b', r'\ba sense of\b', r'\ba feeling of\b',
        r'\bheart (?:felt|was)\b', r'\bmind raced\b',
    ],
    'decorative metaphor (R-prose-style-05)': [
        r'\b(?:abyss|trapped in time|seemed to stretch on forever|'
        r'stirred echoes|blown away|refused to be silenced)\b',
    ],
    'ornate prose (R-prose-style-06)': [
        r'\b(?:abyss|treasures|silhouette|ephemeral|luminous|serene)\b',
    ],
    'explains the meaning (R-dialogue-craft-02)': [
        r'\b(?:what it meant|the meaning of|it stirred|unspoken weight|'
        r'knew that something was different)\b',
    ],
}

for rule, patterns in EYE.items():
    hits = []
    for sent in sents:
        for p in patterns:
            if re.search(p, sent, re.I):
                hits.append(sent.strip())
                break
    print(f'    {rule}')
    if hits:
        for h in hits:
            print(f'        "{h[:100]}"')
    else:
        print('        (none)')
    print()

# --- 3. what the mechanical check SHOULD have caught ---
print('  A FALSE NEGATIVE WORTH FIXING:')
cfg = json.loads((PACK / 'validation.json').read_text())
emo = next(c for c in cfg['checks'] if c.get('ruleId') == 'R-character-interiority-name-emotions-when')
print(f"    the named-emotion pattern: {emo['pattern']}")
for sent in sents:
    if re.search(r'\bheart felt\b', sent, re.I):
        print(f'    the text says: "{sent.strip()[:100]}"')
        print('    the pattern requires "she|he|they" before "felt", so "Sarah\'s heart felt"')
        print('    does NOT match -- a real violation the check missed.')
print()
print(f'  for comparison, the A/B baseline found 12 violations across 26 outputs.')
print(f'  this single output has {len(viols)} by the mechanical checks.')
