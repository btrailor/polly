"""Which of the unchecked rules CAN be checked mechanically?

The A/B is blind on most of the rules its prompts target. Some of those
rules are checkable by a pattern or a count; some are inherently
structural (they need a reader). This sorts them, so the coverage work
is aimed at the rules that can actually be measured.

The rules are keyed by a FRAGMENT OF THEIR TEXT, not by id. Ids were
positional once and are now derived from the rule text; a script that
hardcoded an id broke silently when they changed.

The classification is a judgment, and it is recorded per rule so it can
be argued with. The important distinction:
  PATTERN  -- a specific string shape that must not appear
  COUNT    -- a count that must not be exceeded
  STRUCTURAL -- needs a reader; a human-auditable rule

A rule is only promoted to a check if a pattern can be written that
catches a real violation and does not fire on correct prose. Both halves
are tested by validate_proxies.py against the REAL outputs -- and that
test is what stopped six candidate proxies from being promoted, because
none of them ever fired.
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

# Candidate checks, keyed by a TEXT FRAGMENT of the rule.
CANDIDATES = {
    'begin with one voice': {
        'measures': 'a POV shift within a scene, as a change of narrative person',
        'pattern': r'\b(?:she|he|they|I|we)\s+(?:thought|felt|noticed|realized|remembered|knew)\b',
        'rationale': ('POV shifts show up as the pronoun of interiority changing '
                      'mid-scene. Counting the distinct interiority pronouns in a '
                      'scene bounds the number of viewpoints.'),
        'count': 'distinct interiority pronouns per scene',
        'limit': 2,
    },
    'reveal everything in summary': {
        'measures': 'narration in the past-tense summary mode ("had been", "had done")',
        'pattern': r'\b(?:he|she|they|it)\s+had\s+(?:been|done|gone|made|said|known|felt)\b',
        'rationale': ('Revealing everything in summary shows up as past-perfect '
                      'narration. This is a proxy: it catches summary-shaped '
                      'narration, not all summary.'),
        'count': 'past-perfect narration clauses',
        'limit': 2,
    },
    'confuse dialogue with scene': {
        'measures': 'a scene made only of dialogue, with no narration between exchanges',
        'pattern': r'^\s*["“][^"”]*["”]\s*$',
        'rationale': ('A scene that is nothing but dialogue has no narration '
                      'between the exchanges. This is a proxy for "two people '
                      'talking is not a scene".'),
        'count': 'consecutive dialogue-only lines',
        'limit': 3,
    },
    'describe everything': {
        'measures': 'sentences that enumerate three or more sensory details',
        'pattern': r'\b(?:see|hear|feel|taste|smell|saw|heard|felt|tasted|smelled)\b[^.]{0,60}\b(?:and|or)\b[^.]{0,60}\b(?:and|or)\b',
        'rationale': ('Describing everything shows up as dense sensory '
                      'enumeration. A proxy: a clause listing three or more '
                      'senses at once.'),
        'count': 'sensory enumerations',
        'limit': 1,
    },
    'resolve tension with a speech': {
        'measures': 'a speech that explains the meaning of the scene',
        'pattern': r'\b(?:what (?:this|that) means|what (?:we|I) (?:just )?did|I (?:realize|understand) now|this is (?:what|why))\b',
        'rationale': ('Resolving tension with a speech shows up as a character '
                      'stating the meaning of what happened. A proxy: the '
                      'explicit statement of meaning.'),
        'count': 'statements of meaning',
        'limit': 0,
    },
    'write a scene where nothing changes': {
        'measures': 'a scene that ends without any change in the situation',
        'pattern': r'\b(?:and nothing (?:changed|happened)|everything (?:was|felt) (?:the same|unchanged))\b',
        'rationale': ('A scene where nothing changes sometimes says so '
                      'explicitly. A proxy, and a weak one -- most such scenes '
                      'do not announce themselves.'),
        'count': 'explicit nothing-changed statements',
        'limit': 0,
    },
}


def rule_for(fragment):
    for r in rules:
        if fragment.lower() in r['text'].lower():
            return r
    return None


print(f'  rules total: {len(rules)}')
print(f'  rules with a check: {len(checked)}')
print(f'  rules targeted by prompts but unchecked: {len([r for r in unchecked if r["id"] in exercised])}')
print(f'  COVERAGE: {100 * len(checked) / max(1, len(rules)):.1f}%')
print()
print('  of the unchecked, targeted rules, a mechanical PROXY is possible for:')
print()
for fragment, spec in CANDIDATES.items():
    r = rule_for(fragment)
    if not r:
        print(f'    [no rule matches {fragment!r}]')
        continue
    print(f"    {r['id']:<52} measures: {spec['measures']}")
    print(f"        limit: {spec['limit']} {spec['count']}")
    print(f"        {r['text'][:84]}")
    print()

print('  the remaining unchecked targeted rules need a human reader:')
for r in unchecked:
    if r['id'] in exercised and not any(f.lower() in r['text'].lower() for f in CANDIDATES):
        tag = '  [not checkable]' if r.get('notCheckable') else ''
        print(f"    {r['id']:<52}{tag}")
