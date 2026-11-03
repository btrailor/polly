"""WHY does the pack trip the adverb rule MORE than bare?

The numbers:
  with-pack: 5236 words in 424 sentences = 12.3 words/sentence
  bare:      5244 words in 372 sentences = 14.1 words/sentence

The with-pack arm writes SHORTER sentences. Shorter sentences mean more
sentence boundaries, and dialogue tags live at sentence boundaries. So
the with-pack arm may simply have MORE opportunities to trip a
dialogue-tag rule.

And the pack's own prose-style guidance says to vary sentence length --
"the master pattern: long, long, medium, short." So the pack's rhythm
advice produces shorter sentences, which produces more dialogue tags,
which produces more chances to violate the dialogue-tag rules.

If that is right, the pack is not "bad at" the adverb rule -- it is
making more opportunities, because one of its other rules pushes toward
short sentences.

This counts dialogue tags and sentence lengths per arm to test it.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

SYN = Path('/Users/brettgershon/.openclaw/workspace/projects/syntaxis')
PACK = SYN / 'packs' / 'creative-prose'

cfg = json.loads((PACK / 'validation.json').read_text())
prompts_by_label = {p['label']: p for p in cfg['prompts']}

# A dialogue tag: a speech verb, optionally with an adverb, next to a
# quoted string.
TAG = re.compile(
    r'"[^"]{2,}"\s*,?\s*(?:he|she|they|[A-Z][a-z]+)\s+(said|replied|asked|answered|shouted|whispered|murmured|added|continued)'
    r'|\b(he|she|they|[A-Z][a-z]+)\s+(said|replied|asked|answered|shouted|whispered|murmured|added|continued)\b\s*,?\s*"',
    re.I)
# Any speech verb at all (a tag, with or without an adverb).
SPEECH = re.compile(r'\b(said|replied|asked|answered|shouted|whispered|murmured)\b', re.I)


def grab(text):
    m = re.search(r'```\n(.*?)\n```', text, re.S)
    return m.group(1) if m else ''


report = Path(sys.argv[1])
text = report.read_text()
sections = re.split(r'^## Prompt \d+: ', text, flags=re.M)[1:]

stats = {'A': {'words': 0, 'sents': 0, 'tags': 0, 'speech': 0, 'quotes': 0},
         'B': {'words': 0, 'sents': 0, 'tags': 0, 'speech': 0, 'quotes': 0}}

per_prompt = []

for sec in sections:
    label = sec.split('\n', 1)[0].strip()
    m = re.search(r'### Run A \(with pack\)(.*?)### Run B \(bare\)', sec, re.S)
    if not m:
        continue
    row = {'label': label}
    for side, body in (('A', m.group(1)), ('B', sec[m.end():])):
        t = grab(body)
        if not t.strip():
            continue
        w = len(t.split())
        s = len([x for x in re.split(r'(?<=[.!?])\s+', t) if x.strip()])
        tg = len(TAG.findall(t))
        sp = len(SPEECH.findall(t))
        q = len(re.findall(r'"', t)) // 2
        stats[side]['words'] += w
        stats[side]['sents'] += s
        stats[side]['tags'] += tg
        stats[side]['speech'] += sp
        stats[side]['quotes'] += q
        row[side] = {'w': w, 's': s, 'tags': tg, 'speech': sp, 'quotes': q}
    per_prompt.append(row)

print('  THE MECHANISM TEST')
print()
print(f"  {'arm':<12} {'words':>7} {'sents':>7} {'w/sent':>7} {'tags':>6} {'speech':>7} {'quotes':>7}")
print('  ' + '-' * 60)
for side in ('A', 'B'):
    s = stats[side]
    wps = s['words'] / max(1, s['sents'])
    print(f"  {side:<12} {s['words']:>7} {s['sents']:>7} {wps:>7.1f} {s['tags']:>6} {s['speech']:>7} {s['quotes']:>7}")

A, B = stats['A'], stats['B']
print()
print('  the key ratio: dialogue tags per SPEECH VERB')
print(f"    with-pack: {A['tags']}/{A['speech']} = {A['tags']/max(1,A['speech']):.2f}")
print(f"    bare:      {B['tags']}/{B['speech']} = {B['tags']/max(1,B['speech']):.2f}")
print()
print('  if the pack arm tags at the SAME rate but has more tags overall,')
print('  the pack is not worse at the rule -- it has more chances.')
print()
print(f"  speech verbs per 100 sentences: A {100*A['speech']/max(1,A['sents']):.1f}  B {100*B['speech']/max(1,B['sents']):.1f}")
print(f"  speech verbs per 100 words:    A {100*A['speech']/max(1,A['words']):.1f}  B {100*B['speech']/max(1,B['words']):.1f}")
print()
print('  per prompt:')
print(f"  {'prompt':<40} {'A sents':>8} {'B sents':>8} {'A tags':>7} {'B tags':>7}")
for r in per_prompt:
    if 'A' not in r or 'B' not in r:
        continue
    print(f"  {r['label'][:38]:<40} {r['A']['s']:>8} {r['B']['s']:>8} {r['A']['tags']:>7} {r['B']['tags']:>7}")
