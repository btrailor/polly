"""Are the adverb rule's violations REAL, or false positives I introduced?

When the two adverb checks were merged, the verb list became the UNION:
  said | replied | asked | answered | shouted | whispered | murmured |
  added | continued

But "added" and "continued" are not only dialogue tags:
  "the rain continued steadily"   -- not a dialogue tag
  "she added salt to the pot"      -- not a dialogue tag

If the check fires on those, the "pack hurts" reading on R-prose-style-02
is MY artifact -- the same class of error as the phantom check, which
marked the bare arm down for a rule it did not break.

This prints every adverb-rule hit with its sentence so the question can
be answered by reading, not by counting.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

SYN = Path('/Users/brettgershon/.openclaw/workspace/projects/syntaxis')
PACK = SYN / 'packs' / 'creative-prose'
RUNNER = SYN / 'scripts' / 'ab_check_runner.js'

cfg = json.loads((PACK / 'validation.json').read_text())
check = next(c for c in cfg['checks'] if 'adverb' in c.get('rule', '').lower() and c.get('kind') == 'pattern')
pattern = check['pattern']
print(f'  pattern: {pattern}')
print()


def flags(c):
    f = c.get('flags', 'gi') or 'gi'
    v = 0
    if 'i' in f: v |= re.I
    if 'm' in f: v |= re.M
    if 's' in f: v |= re.S
    return v


rx = re.compile(pattern, flags(check))


def grab(text):
    m = re.search(r'```\n(.*?)\n```', text, re.S)
    return m.group(1) if m else ''


report = Path(sys.argv[1])
text = report.read_text()
sections = re.split(r'^## Prompt \d+: ', text, flags=re.M)[1:]

# A dialogue tag is the verb followed by a QUOTED string (or coming
# after one). "he said calmly" -- said is the tag. "the rain continued
# steadily" -- continued is not.
print('  every adverb-rule hit, with the surrounding sentence:')
print()

for sec in sections:
    label = sec.split('\n', 1)[0].strip()
    m = re.search(r'### Run A \(with pack\)(.*?)### Run B \(bare\)', sec, re.S)
    if not m:
        continue
    for side, body in (('A', m.group(1)), ('B', sec[m.end():])):
        t = grab(body)
        if not t.strip():
            continue
        for hit in rx.finditer(t):
            start = max(0, t.rfind('.', 0, hit.start()) + 1)
            end = t.find('.', hit.end())
            end = len(t) if end == -1 else end + 1
            sent = ' '.join(t[start:end].split())
            verb = hit.group(1)
            # Heuristic: a dialogue tag is preceded by a closing quote
            # somewhere in the same sentence, or the verb is one that is
            # essentially always a tag.
            quote_before = '"' in sent[:sent.find(hit.group(0))]
            always_tag = verb in ('said', 'replied', 'asked', 'answered',
                                  'shouted', 'whispered', 'murmured')
            likely_tag = quote_before or always_tag
            verdict = 'LIKELY TAG ' if likely_tag else 'NOT A TAG  '
            print(f'  {side} [{verb:<9}] {verdict} {sent[:104]}')
