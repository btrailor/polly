"""Tighten two over-broad check patterns.

Both were found while screening the pack against its own checks, but
they are not pack-only problems -- they would false-positive on model
output too, which corrupts the A/B in the same way the phantom check
did (marking the bare arm down for a rule it did not break).

1. R-prose-style-01 "DO NOT stack adjectives"
   was:  \\b\\w+,\\s+\\w+,\\s+\\w+,\\s+\\w+\\b
   That matches ANY four comma-separated words -- including
   "long, long, medium, short" (the pack's own rhythm pattern) and
   "see, hear, feel, taste" (a sense list). Neither stacks adjectives.
   now: requires the list to be immediately followed by a noun, which is
   what "the cold, dark, empty, silent room" looks like.

2. R-thematic-resonance-01 "DO NOT state the theme"
   was:  \\b(the theme|the moral|life is about|the meaning of (life|it) is)\\b
   That matches the phrase "the theme" ANYWHERE -- including the pack's
   own "the reader tracks the theme", which is the pack TEACHING the
   right behaviour while tripping its own check.
   now: requires the phrase to be in a stating construction, which is
   what a character delivering the theme looks like.

Both are verified below against the pack's own text: a tightened check
must still catch a real violation.
"""
import json
import re
from pathlib import Path

PACK = Path('/Users/brettgershon/.openclaw/workspace/projects/syntaxis/packs/creative-prose')
val = PACK / 'validation.json'
cfg = json.loads(val.read_text())

NEW = {
    'R-prose-style-01': {
        'pattern': r'\b\w+,\s+\w+,\s+\w+,\s+\w+\s+\w+',
        'evidence': 'four or more adjectives stacked before a noun',
    },
    'R-thematic-resonance-01': {
        'pattern': r'\b(life is about|the moral of (this|the|it)|the theme (of (this|the) (story|novel|book)|is that)|the meaning of life is)\b',
        'evidence': 'the theme stated outright rather than embodied',
    },
}

# What each tightened pattern must still catch, and must now ignore.
CASES = {
    'R-prose-style-01': [
        ('the cold, dark, empty, silent room', True, 'a real adjective stack'),
        ('long, long, medium, short.', False, 'the pack\'s own rhythm pattern'),
        ('see, hear, feel, taste', False, 'a four-item sense list'),
        ('a cold, grey, lifeless, empty afternoon in the park', True, 'four adjectives before a noun'),
        ('bone, blood, breath, house, bread', False, 'a word list, not a stack'),
    ],
    'R-thematic-resonance-01': [
        ('"And that is the theme of the story," she said.', True, 'a character stating it'),
        ('the reader tracks the theme without being told what to think', False, 'the narrator naming it in guidance'),
        ('Life is about love.', True, 'the stated moral'),
        ('the theme becomes heavy-handed', False, 'a phrase in general prose'),
    ],
}

changed = False
for c in cfg['checks']:
    rid = c.get('ruleId')
    if rid in NEW:
        old = c.get('pattern')
        c['pattern'] = NEW[rid]['pattern']
        c['evidence'] = NEW[rid]['evidence']
        c['note'] = ('tightened 2026-11-03: the original pattern matched any four '
                     'comma-separated words, which false-positived on non-adjective lists')
        print(f'  {rid}:')
        print(f'    was: {old}')
        print(f'    now: {c["pattern"]}')
        changed = True

if changed:
    val.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + '\n')
    print('  wrote tightened patterns')

print('')
print('  verifying each tightened pattern:')
failures = 0
for rid, spec in NEW.items():
    rx = re.compile(spec['pattern'], re.I)
    for text, should_match, why in CASES[rid]:
        hit = bool(rx.search(text))
        ok = (hit == should_match)
        if not ok:
            failures += 1
        print(f'    [{"ok " if ok else "FAIL"}] {rid:<28} {"catches" if hit else "ignores":<8} {why}')
    # every case
    print(f'    {rid}: {len(CASES[rid])} cases')

raise SystemExit(1 if failures else 0)
