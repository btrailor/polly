import json
import re
from pathlib import Path

PACK = Path('/Users/brettgershon/.openclaw/workspace/projects/syntaxis/packs/creative-prose')

# The two entries that carry the conflicting guidance.
prose = json.load(open(PACK / 'patterns/prose-style.json'))
dialogue = json.load(open(PACK / 'patterns/dialogue-craft.json'))

print('=== THE DEFECT, stated precisely ===')
print()
print('  dialogue-craft DO: "use \\"said\\" as the default attribution. It is invisible."')
print('     -> tells the model to use a BARE tag.')
print('     -> does NOT say where the emotional content goes instead.')
print()
print('  prose-style word choice: "\\"Whispered\\" over \\"said quietly.\\""')
print('     -> teaches attaching a manner to the speech verb.')
print()
print('  The DO NOT ("do not use adverbs to carry emotional weight") forbids the')
print('  result but does not offer the ALTERNATIVE, so the model has no')
print('  instruction for where the weight belongs.')
print()
print('  Measured on prompt 2:')
print('    Run A (with pack): 3 dialogue tags with -ly modifiers, 2 bare tags, 14 -ly words')
print('    Run B (bare):      0 dialogue tags with -ly modifiers, 0 bare tags, 2 -ly words')
print()

# The fix: every place the pack says to prefer 'said', it must also say
# WHERE THE WEIGHT GOES. And the adverb ban must have a positive
# instruction, not only a prohibition.
FIX_DIALOGUE = (
    '- DO use "said" as the default attribution. It is invisible.\n'
    '- DO NOT use "said" as the default attribution. It is invisible.\n'
)
FIX_PROSE = (
    '  "Whispered" over "said quietly." The concrete word does the work of a\n'
    '  phrase.\n'
)

print('=== WHAT THE FIX MUST ADD (three places) ===')
print()
print('  1. dialogue-craft DO: keep "use said as the default attribution",')
print('     but ADD where the emotion goes:')
print('       "DO move the emotion into the dialogue and the action, not the')
print('        tag. \\"Stop it,\\" Marcus said, his jaw tight."')
print()
print('  2. prose-style DO NOT: turn the ban into an instruction with a')
print('     positive alternative:')
print('       "DO NOT use adverbs to carry emotional weight. Put it in the')
print('        verb or the line instead."')
print()
print('  3. dialogue-craft: the action-beat instruction already exists')
print('     ("DO intersperse physical action beats"). It needs to be')
print('     connected to the adverb ban so the model knows the action beat')
print('     IS the alternative.')
print()
print('=== is the fix ALREADY implied anywhere in the pack? ===')
b = dialogue['body'] + prose['body']
for phrase, label in [
    ('action beats', 'action beats'),
    ('Where the emotion', 'where emotion goes'),
    ('the tag', 'the tag itself'),
    ('jaw tight', 'a concrete example of the alternative'),
]:
    print(f'  {label:38} present: {phrase.lower() in b.lower()}')
