"""Verify all FOUR guidance edits landed, by normalising whitespace."""
import json
import re
from pathlib import Path

PACK = Path('/Users/brettgershon/.openclaw/workspace/projects/syntaxis/packs/creative-prose/patterns')


def flat(path):
    body = json.load(open(path))['body']
    return re.sub(r'\s+', ' ', body)


d = flat(PACK / 'dialogue-craft.json')
p = flat(PACK / 'prose-style.json')

EDITS = [
    ('dialogue-craft', d, 'DO move the emotion into the dialogue and the action, never into the tag.'),
    ('dialogue-craft', d, 'This is the alternative to the adverb'),
    ('dialogue-craft', d, 'An action beat is where the emotion goes when a dialogue tag would otherwise need an adverb.'),
    ('prose-style', p, 'Put the weight in the verb or in the action beat instead'),
    ('prose-style', p, 'If a tag needs a modifier, the scene is missing an action beat.'),
    ('prose-style', p, 'that is the adverb problem wearing a different hat'),
]

print('  the four guidance edits, verified by normalised whitespace:')
allok = True
for where, text, needle in EDITS:
    ok = needle in text
    allok = allok and ok
    print(f'    [{"OK " if ok else "MISS"}] {where}: {needle[:62]}')
print()
print(f'  ALL EDITS PRESENT: {allok}')

# And confirm the PRE-fix text is gone.
print()
print('  the old wording replaced:')
for where, text, old in [
    ('dialogue-craft', d, '- DO use "said" as the default attribution. It is invisible. - DO intersperse'),
    ('prose-style', p, 'DO NOT use adverbs to carry emotional weight ("she said angrily"). The dialogue and action should carry it.'),
    ('prose-style', p, '"Whispered" over "said quietly." The concrete word does the work of a phrase.'),
]:
    print(f'    [{"still present" if old in text else "replaced"}] {where}: {old[:56]}')
