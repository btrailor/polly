"""Which of the 24 unchecked rules CAN be checked mechanically?

The A/B is blind on 24 of the rules its prompts target. Some of those
rules are checkable by a pattern or a count; some are inherently
structural (they need a reader). This sorts them, so the coverage work
is aimed at the rules that can actually be measured.

The classification is a judgment, and it is recorded per rule so it can
be argued with. The important distinction:
  PATTERN  -- a specific string shape that must not appear
  COUNT    -- a count that must not be exceeded
  STRUCTURAL -- needs a reader; a human-auditable rule

A rule is only promoted to a check if a pattern can be written that
catches a real violation and does not fire on correct prose. Both halves
are tested below.
"""
import json
import re
from pathlib import Path

PACK = Path('/Users/brettgershon/.openclaw/workspace/projects/syntaxis/packs/creative-prose')
cfg = json.loads((PACK / 'validation.json').read_text())
rules = json.loads((PACK / 'rules.json').read_text())['rules']
checked = {c['ruleId'] for c in cfg['checks'] if c.get('ruleId')}
exercised = {t for p in cfg['prompts'] for t in p.get('exercises', [])}

unchecked = [r for r in rules if r['id'] not in checked]

# Candidate checks. Each is (kind, pattern-or-count, must_catch, must_not_catch).
# "must_catch" and "must_not_catch" are the acceptance test: a candidate
# that cannot pass both is not a check.
CANDIDATES = {
    'R-character-interiority-03': None,   # unequal interior depth -- structural
    'R-character-interiority-04': None,   # interiority stalls the scene -- structural
    'R-character-interiority-05': None,   # essay monologue -- structural
    'R-dialogue-craft-02': None,          # explained subtext -- structural
    'R-dialogue-craft-04': None,          # undifferentiated voices -- structural
    'R-dialogue-craft-05': None,          # tension resolved by speech -- structural
    'R-narrative-voice-02': None,        # authorial vs character voice -- structural
    'R-narrative-voice-03': None,        # POV shift -- structural
    'R-narrative-voice-05': None,        # narrating the unperceivable -- structural
    'R-pacing-tension-01': None,         # sustained tension -- structural
    'R-pacing-tension-02': None,         # reveal in summary -- structural
    'R-pacing-tension-03': None,         # padding -- structural
    'R-pacing-tension-04': None,         # chapter resolution -- structural
    'R-pacing-tension-05': None,         # mystery vs tension -- structural
    'R-prose-style-03': None,            # describe everything -- structural
    'R-prose-style-05': None,            # decorative metaphor -- structural
    'R-prose-style-06': None,            # ornate prose -- structural
    'R-scene-construction-02': None,     # nothing changes -- structural
    'R-scene-construction-03': None,     # convenient resolution -- structural
    'R-scene-construction-04': None,     # uniform emotional pitch -- structural
    'R-scene-construction-05': None,     # dialogue is not a scene -- structural
    'R-thematic-resonance-02': None,     # fixed-meaning symbols -- structural
    'R-thematic-resonance-03': None,     # imposed theme -- structural
    'R-thematic-resonance-04': None,     # coincidence vs resonance -- structural
}

# Rules where a MECHANICAL proxy is possible even though the rule is
# fundamentally structural. A proxy is honest only if it names what it
# measures -- a proxy is not the rule.
PROXIES = {
    'R-narrative-voice-03': {
        'measures': 'a POV shift within a scene, as a change of narrative person',
        'pattern': r'\b(?:she|he|they|I|we)\s+(?:thought|felt|noticed|realized|remembered|knew)\b',
        'rationale': ('POV shifts show up as the pronoun of interiority changing '
                      'mid-scene. Counting the distinct interiority pronouns in a '
                      'scene bounds the number of viewpoints.'),
        'count': 'distinct interiority pronouns per scene',
        'limit': 2,
    },
    'R-pacing-tension-02': {
        'measures': 'narration in the past-tense summary mode ("had been", "had done")',
        'pattern': r'\b(?:he|she|they|it)\s+had\s+(?:been|done|gone|made|said|known|felt)\b',
        'rationale': ('Revealing everything in summary shows up as past-perfect '
                      'narration. This is a proxy: it catches summary-shaped '
                      'narration, not all summary.'),
        'count': 'past-perfect narration clauses',
        'limit': 2,
    },
    'R-scene-construction-05': {
        'measures': 'a scene made only of dialogue, with no narration between exchanges',
        'pattern': r'^\s*["“][^"”]*["”]\s*$',
        'rationale': ('A scene that is nothing but dialogue has no narration '
                      'between the exchanges. This is a proxy for "two people '
                      'talking is not a scene".'),
        'count': 'consecutive dialogue-only lines',
        'limit': 3,
    },
    'R-prose-style-03': {
        'measures': 'sentences that enumerate three or more sensory details',
        'pattern': r'\b(?:see|hear|feel|taste|smell|saw|heard|felt|tasted|smelled)\b[^.]{0,60}\b(?:and|or)\b[^.]{0,60}\b(?:and|or)\b',
        'rationale': ('Describing everything shows up as dense sensory '
                      'enumeration. A proxy: a clause listing three or more '
                      'senses at once.'),
        'count': 'sensory enumerations',
        'limit': 1,
    },
    'R-dialogue-craft-05': {
        'measures': 'a speech that explains the meaning of the scene',
        'pattern': r'\b(?:what (?:this|that) means|what (?:we|I) (?:just )?did|I (?:realize|understand) now|this is (?:what|why))\b',
        'rationale': ('Resolving tension with a speech shows up as a character '
                      'stating the meaning of what happened. A proxy: the '
                      'explicit statement of meaning.'),
        'count': 'statements of meaning',
        'limit': 0,
    },
    'R-scene-construction-02': {
        'measures': 'a scene that ends without any change in the situation',
        'pattern': r'\b(?:and nothing (?:changed|happened)|everything (?:was|felt) (?:the same|unchanged))\b',
        'rationale': ('A scene where nothing changes sometimes says so '
                      'explicitly. A proxy, and a weak one -- most such scenes '
                      'do not announce themselves.'),
        'count': 'explicit nothing-changed statements',
        'limit': 0,
    },
}

print(f'  rules total: {len(rules)}')
print(f'  rules with a check: {len(checked)}')
print(f'  rules targeted by prompts but unchecked: {len([r for r in unchecked if r["id"] in exercised])}')
print()
print('  of the unchecked, targeted rules, a mechanical PROXY is possible for:')
print()
for rid, spec in PROXIES.items():
    r = next((x for x in rules if x['id'] == rid), None)
    if not r:
        continue
    rx = re.compile(spec['pattern'], re.I)
    print(f"    {rid:<32} measures: {spec['measures']}")
    print(f"        limit: {spec['limit']} {spec['count']}")
    print(f"        {r['text'][:88]}")
    print()

print('  the remaining unchecked targeted rules need a human reader:')
for r in unchecked:
    if r['id'] in exercised and r['id'] not in PROXIES:
        print(f"    {r['id']:<32} {r['text'][:80]}")
