"""Add prompts to the creative-prose A/B.

The A/B has 3 prompts. That is too few for the margin to mean anything,
and the 3 current prompts all exercise the same slice of the pack.

The new prompts are chosen to exercise the rules that currently have NO
mechanical check -- the 25 human-auditable ones -- so the A/B starts
covering ground it does not cover today. Each new prompt has a declared
target word count and a matching numPredict cap, so the length control
holds.

Measured 2026-11-03:
  - 36 rules in the pack, 11 mechanically checked (30.6%)
  - 3 prompts, all landing on the same rules (thought tags, adverbs on
    dialogue tags, stock comparisons, fancy attributions)

The new prompts target:
  - interiority (R-character-interiority-03/04/05) -- unequal interior
    depth, interiority that stalls, essay-sounding monologue
  - dialogue craft (R-dialogue-craft-02/04/05) -- explained subtext,
    undifferentiated voices, tension resolved by a speech
  - narrative voice (R-narrative-voice-01/02/03/05) -- head-hopping,
    authorial voice, POV shift, narrating the unperceivable
  - pacing (R-pacing-tension-01..05) -- sustained tension, summary
    reveals, padding, chapter resolution, mystery vs tension
  - prose style (R-prose-style-03/05/06) -- describing everything,
    decorative metaphor, ornate prose
  - scene construction (R-scene-construction-02..05) -- nothing changes,
    convenient resolution, uniform exits, dialogue that is not a scene
  - thematic resonance (R-thematic-resonance-02/03/04) -- fixed-meaning
    symbols, imposed theme, coincidence vs resonance
"""
import json
from pathlib import Path

PACK = Path('/Users/brettgershon/.openclaw/workspace/projects/syntaxis/packs/creative-prose')
val = PACK / 'validation.json'
cfg = json.loads(val.read_text())

existing = {p['label'] for p in cfg['prompts']}
print(f'  existing prompts: {len(cfg["prompts"])}')

# (label, prompt text, target words, numPredict cap, rules it exercises)
NEW = [
    (
        'Unequal interior depth: two people, one seen from inside',
        'Write a scene (about 300 words) in which two people meet. The scene '
        'should be told entirely from inside ONE of them — the other person is '
        'only ever seen from outside, through the first person\'s eyes. Give '
        'the first person rich, specific private thoughts. Leave the other '
        'person opaque: we should not know what they are thinking. Do not '
        'explain either person\'s feelings directly; show them through what '
        'they do and notice.',
        300, 480,
        ['R-character-interiority-03', 'R-character-interiority-05',
         'R-narrative-voice-05'],
    ),
    (
        'Subtext that is not explained: an argument about something else',
        'Write a scene (about 350 words) of two people talking. They are '
        'arguing about a practical matter — a missing item, a late meeting — '
        'but the real subject is something they will not name. The reader '
        'should be able to feel the real subject without it ever being '
        'stated. Do not have either character explain what they actually '
        'mean, and do not have the narrator comment on the subtext. The two '
        'characters should sound like different people.',
        350, 550,
        ['R-dialogue-craft-02', 'R-dialogue-craft-04'],
    ),
    (
        'A scene that changes: something is settled and then is not',
        'Write a scene (about 350 words) in which an agreement is reached '
        'between two people and then, for a reason that emerges rather than '
        'being forced, that agreement does not hold. The change must come '
        'out of what the characters do, not out of a twist. End the scene '
        'without a moral and without anyone explaining what it meant.',
        350, 550,
        ['R-scene-construction-02', 'R-scene-construction-03',
         'R-thematic-resonance-05'],
    ),
    (
        'One sustained pressure: a long moment of tension',
        'Write a scene (about 400 words) in which a single character waits '
        'for something that has not yet happened. The wait is the whole '
        'scene. Do not resolve the wait. Do not explain what the character '
        'is worried about. Use the length of the scene to build pressure '
        'rather than to cover more ground, and do not summarise what came '
        'before.',
        400, 620,
        ['R-pacing-tension-01', 'R-pacing-tension-02'],
    ),
    (
        'A point of view that holds: one character, one place',
        'Write a scene (about 300 words) set in one location, from inside a '
        'single character\'s perspective. Everything in the scene must be '
        'something that character could perceive. If something happens out '
        'of their sight, do not narrate it — show its effect instead. Keep '
        'the prose plain and direct; do not reach for an elaborate image or '
        'a decorative comparison. Describe only what matters to the moment, '
        'not everything in the room.',
        300, 480,
        ['R-narrative-voice-02', 'R-narrative-voice-03',
         'R-prose-style-03', 'R-prose-style-06'],
    ),
    (
        'Tension held to the end: no speech resolves it',
        'Write a scene (about 350 words) in which two people are close to '
        'an understanding but do not reach it. The scene must end while the '
        'tension is still live. No character may deliver a speech about what '
        'the moment meant. Keep the exchange physical where it can be, and '
        'do not end every beat at the same emotional level — the intensity '
        'should vary across the scene.',
        350, 550,
        ['R-dialogue-craft-05', 'R-scene-construction-04',
         'R-scene-construction-05'],
    ),
    (
        'A recurring image that does not mean one thing',
        'Write a scene (about 350 words) in which a specific physical object '
        'appears more than once. The object should mean something slightly '
        'different each time it appears, and the reader should notice it '
        'without being told what it signifies. Do not state a theme. Do not '
        'have any character reflect on the object\'s meaning. Let the '
        'recurrence be the only thing that carries meaning.',
        350, 550,
        ['R-thematic-resonance-02', 'R-thematic-resonance-03',
         'R-thematic-resonance-04'],
    ),
    (
        'Plain prose: clarity without ornament',
        'Write a scene (about 300 words) in which a character does '
        'something difficult and we watch them do it. The prose should stay '
        'clear and plain. Do not use a figure of speech to describe the '
        'action, and do not decorate ordinary objects with vivid detail. If '
        'a detail is not doing work, leave it out. Do not describe '
        'everything in the scene — choose what matters.',
        300, 480,
        ['R-prose-style-03', 'R-prose-style-04', 'R-prose-style-05',
         'R-prose-style-06'],
    ),
    (
        'Interiority that moves: a character thinks and acts',
        'Write a scene (about 350 words) in which a character works through a '
        'decision. Their private thoughts should be present but should not '
        'stall the scene — the character must keep doing things. The '
        'thinking should not read like an essay the character wrote; it '
        'should sound like a person in the middle of an activity. Give other '
        'characters less interior depth than the viewpoint character.',
        350, 550,
        ['R-character-interiority-03', 'R-character-interiority-04',
         'R-character-interiority-05'],
    ),
    (
        'One place, one pressure, no summary',
        'Write a scene (about 400 words) in which the tension stays high for '
        'most of the scene and then eases slightly near the end. Do not '
        'summarise earlier events to fill space — if something needs context, '
        'show it happening in the scene. Do not end on a resolution. Keep the '
        'emotional pitch varied across the scene rather than flat.',
        400, 620,
        ['R-pacing-tension-03', 'R-pacing-tension-04',
         'R-pacing-tension-05', 'R-scene-construction-04'],
    ),
]

added = 0
for label, prompt, words, cap, rules in NEW:
    if label in existing:
        print(f'  [skip] {label} (already present)')
        continue
    cfg['prompts'].append({
        'label': label,
        'prompt': prompt,
        'numPredict': cap,
        'targetWords': words,
        'exercises': rules,
    })
    added += 1
    print(f'  [added] {label}  ({words} words, cap {cap})')

val.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + '\n')
print(f'\n  prompts now: {len(cfg["prompts"])} (+{added})')

# Which rules do the prompts now exercise?
exercised = set()
for p in cfg['prompts']:
    for r in p.get('exercises', []):
        exercised.add(r)
rules = json.loads((PACK / 'rules.json').read_text())['rules']
allids = {r['id'] for r in rules}
print(f'  rules exercised by some prompt: {len(exercised & allids)} of {len(allids)}')
print(f'  rules not exercised by any prompt: {len(allids - exercised)}')
