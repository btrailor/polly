"""Fix a FALSE NEGATIVE in the named-emotion check, found in the wild.

THE FINDING

The creative-prose specialist's first live output contained:

    "Descending the stairs, Sarah's heart felt a strange mix of
     familiarity and unease."

That names an emotion (unease). But the check MISSED it, because the
pattern required "she|he|they" immediately before "felt":

    \\b(she|he|they)\\s+(felt|feels)\\s+(anxious|nervous|sad|...)

"Sarah's heart felt" has neither a bare pronoun nor a matching
subject. So the rule was stated, the check existed, the check was
declared as covering the rule -- and it still did not fire.

That is the blind spot showing up in production: a rule the pack
claims to enforce and does not, in the one place it was supposed to.

THE RULE

    "DO NOT name emotions when you can show them through gesture or
     free indirect thought. 'She felt sad' is always weaker than an
     alternative."

The target is a NAMED emotion -- an emotion word -- not a sensory use
of "felt" ("it felt smooth", "she felt the fabric").

THE FIX

Three gaps closed:

  1. SUBJECT: an emotion may be named through a body part
     ("Sarah's heart felt", "her chest felt").
  2. DISTANCE: the emotion word may sit up to 8 words after the
     feeling verb ("felt a strange mix of familiarity and unease" --
     6 words between).
  3. MORPHOLOGY: noun forms count ("unease", "sadness", "happiness",
     "anger", "fear", "joy", "sorrow"), not just the adjectives the
     original list had.

WHAT MUST NOT BREAK

The 26 A/B outputs from the 13-prompt run are the baseline. A broader
pattern that fires on correct prose would corrupt the measurement the
whole audit rests on. So the fix is tested against the baseline, and
every sentence it newly fires on is printed for a human read.
"""
import json
import re
import subprocess
from pathlib import Path

SYN = Path('/Users/brettgershon/.openclaw/workspace/projects/syntaxis')
PACK = SYN / 'packs' / 'creative-prose'
REPORT = SYN / 'reports' / 'creative-prose-ab-validation-2026-11-03-fullctx.md'

# Adjectives and the noun forms that name the same emotion.
EMOTIONS = (
    'anxious|anxiety|nervous|nervousness|sad|sadness|happy|happiness|'
    'angry|anger|afraid|fear|fearful|scared|frightened|excited|excitement|'
    'worried|worry|guilty|guilt|jealous|jealousy|ashamed|shame|proud|pride|'
    'relieved|relief|confused|confusion|upset|frustrated|frustration|'
    'lonely|loneliness|uneasy|unease|eager|eagerness|content|contentment|'
    'annoyed|annoyance|amused|amusement|tender|tenderness|wistful|'
    'sorrow|sorrowful|melancholy|melancholic|despair|desperate|panic|'
    'dread|trepidation|curiosity|nostalgia|heartache|heartbroken'
)

OLD = rf'\b(she|he|they)\s+(felt|feels)\s+({EMOTIONS})\b'

BODY = r"(?:[A-Z][a-z]+'s\s+)?(?:heart|chest|stomach|hands?|grip|throat|pulse|nerves|belly)"
# Up to 8 intervening words between the verb and the emotion.
GAP = r'(?:\s+\w+){0,8}?\s+'

NEW = (rf'(?:\b(?:she|he|they)\s+(?:felt|feels)|'
       rf'\b{BODY}\s+(?:felt|feels))'
       rf'{GAP}'
       rf'\b({EMOTIONS})\b')

MUST_CATCH = [
    "Descending the stairs, Sarah's heart felt a strange mix of familiarity and unease.",
    "She felt anxious about the call.",
    "He felt angry, and said nothing.",
    "They felt happy about the result.",
    "She felt a sudden sadness.",
    "His chest felt tight with panic.",
]

MUST_NOT_CATCH = [
    "It felt smooth under her hands.",
    "The door felt heavy.",
    "She felt the fabric between her fingers.",
    "He felt his way along the wall.",
    "It felt like a Tuesday.",
    "The rope felt rough and cold.",
    "She felt a sense of peace, which the pack permits.",
    "The metal felt cold against her palm.",
]


def fires(pattern, text):
    return bool(re.search(pattern, text, re.I))


def grab(text):
    m = re.search(r'```\n(.*?)\n```', text, re.S)
    return m.group(1) if m else ''


print(f'  OLD: {OLD}')
print()
print(f'  NEW: {NEW}')
print()

print('  must catch:')
bad = 0
for s in MUST_CATCH:
    hit = fires(NEW, s)
    old_hit = fires(OLD, s)
    if not hit:
        bad += 1
    print(f'    [{"ok  " if hit else "FAIL"}] old={"hit" if old_hit else "miss":<4} new={"hit" if hit else "miss":<4} {s[:60]}')
print()

print('  must NOT catch:')
for s in MUST_NOT_CATCH:
    hit = fires(NEW, s)
    if hit:
        bad += 1
    print(f'    [{"ok  " if not hit else "FAIL"}] {"FIRES" if hit else "quiet":<6} {s[:60]}')
print()

# --- the baseline ---
text = REPORT.read_text()
sections = re.split(r'^## Prompt \d+: ', text, flags=re.M)[1:]
old_hits = new_hits = 0
changed = []
for sec in sections:
    m = re.search(r'### Run A \(with pack\)(.*?)### Run B \(bare\)', sec, re.S)
    if not m:
        continue
    label = sec.split('\n', 1)[0].strip()
    for side, body in (('A', m.group(1)), ('B', sec[m.end():])):
        t = grab(body)
        if not t.strip():
            continue
        o = len(re.findall(OLD, t, re.I))
        n = len(re.findall(NEW, t, re.I))
        old_hits += o
        new_hits += n
        if n != o:
            changed.append((side, label, o, n, t))

print(f'  baseline (26 outputs): old fired {old_hits}, new fires {new_hits}')
for side, label, o, n, t in changed:
    print(f'    {side} {label[:34]:<36} {o} -> {n}')
    for sent in re.split(r'(?<=[.!?])\s+', t):
        if fires(NEW, sent) and not fires(OLD, sent):
            print(f'        NEW: "{sent.strip()[:92]}"')
            break
if not changed:
    print('  no baseline output changed count')
print()
print(f'  failures: {bad}')

if bad == 0 and not changed:
    print()
    print('  SAFE TO APPLY: catches the new case, no false positives, no baseline change.')
