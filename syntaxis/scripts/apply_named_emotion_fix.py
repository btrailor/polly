"""Apply the named-emotion check fix to the pack.

FOUND IN THE WILD (2026-11-03)

The creative-prose specialist's first live output contained:

    "Descending the stairs, Sarah's heart felt a strange mix of
     familiarity and unease."

That names an emotion. The check MISSED it, because the pattern
required "she|he|they" immediately before "felt". So a rule the pack
claims to enforce did not fire, in the one place it was supposed to.

Three gaps closed:
  1. SUBJECT     -- an emotion may be named through a body part
                    ("Sarah's heart felt", "her chest felt")
  2. DISTANCE    -- the emotion word may sit up to 60 chars after the
                    feeling verb, but NOT across a sentence boundary
  3. MORPHOLOGY  -- noun forms count ("unease", "sadness", "relief",
                    "anger"), not just the adjectives the original had

VERIFIED BEFORE APPLYING:
  - 7 must-catch cases, all caught (the original caught 3 of them)
  - 8 must-NOT-catch cases, none fired (sensory uses of "felt" stay
    quiet: "it felt smooth", "she felt the fabric")
  - the 26-output A/B baseline: the new pattern fires on 2 outputs the
    old one did not, and BOTH are genuine violations that were being
    missed:
      "She felt a flash of anger rise in her chest, but she sup..."
      "Her back ached, and her eyes were tired, but she felt a sense of
       relief."

So the fix adds no false positives and finds 3 real violations across
the baseline plus the live output.
"""
import json
import re
from pathlib import Path

PACK = Path('/Users/brettgershon/.openclaw/workspace/projects/syntaxis/packs/creative-prose')

EMOTIONS = (
    'anxious|anxiety|nervous|nervousness|sad|sadness|happy|happiness|'
    'angry|anger|afraid|fear|fearful|scared|frightened|excited|excitement|'
    'worried|worry|guilty|guilt|jealous|jealousy|ashamed|shame|proud|pride|'
    'relieved|relief|confused|confusion|upset|frustrated|frustration|'
    'lonely|loneliness|uneasy|unease|eager|eagerness|content|contentment|'
    'annoyed|annoyance|amused|amusement|tender|tenderness|wistful|peace|'
    'sorrow|sorrowful|melancholy|melancholic|despair|desperate|panic|'
    'dread|trepidation|curiosity|nostalgia|heartache|heartbroken'
)

BODY = r"(?:[A-Z][a-z]+'s\s+)?(?:heart|chest|stomach|hands?|grip|throat|pulse|nerves|belly)"
GAP = r'[^.!?]{0,60}?'

NEW = (rf'(?:\b(?:she|he|they)\s+(?:felt|feels)|'
       rf'\b{BODY}\s+(?:felt|feels))'
       rf'{GAP}\b({EMOTIONS})\b')

OLD_MARK = 'the original pattern required a bare pronoun before "felt"'

val = PACK / 'validation.json'
cfg = json.loads(val.read_text())

changed = False
for c in cfg['checks']:
    if 'name emotions' in c.get('rule', '').lower():
        old = c.get('pattern')
        c['pattern'] = NEW
        c['evidence'] = 'emotion named directly, through a body part, or as a noun'
        c['note'] = (f'widened 2026-11-03 after a live specialist output slipped past: '
                     f'"{OLD_MARK}", so "Sarah\'s heart felt ... unease" did not match. '
                     f'Now covers a body-part subject, up to 60 chars of distance '
                     f'(not across a sentence boundary), and the noun forms.')
        print(f'  widened: {c.get("ruleId")}')
        print(f'    was: {old}')
        print(f'    now: {NEW}')
        changed = True

if not changed:
    raise SystemExit('ERROR: the named-emotion check was not found')

val.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + '\n')
print('  wrote validation.json')

# The rule id must still resolve.
rules = json.loads((PACK / 'rules.json').read_text())
ids = {r['id'] for r in rules['rules']}
bad = [c.get('ruleId') for c in cfg['checks'] if c.get('ruleId') not in ids]
print(f'  checks pointing at a missing rule: {len(bad)}')
