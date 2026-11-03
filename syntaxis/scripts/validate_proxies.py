"""Validate the candidate proxy checks against the REAL outputs.

A proxy that fires falsely corrupts the measurement in exactly the way
the phantom check did: it marks the bare arm down for a rule it did not
break. So no proxy is promoted on the strength of a plausible regex.
Each one is tested against the 26 real outputs from the 13-prompt run
(13 with-pack, 13 bare), and every hit is printed for a human read.

A proxy is only promoted if:
  - it fires on SOMETHING in the real outputs (otherwise it is dead code)
  - every hit it fires on reads as a real violation (a false positive
    disqualifies it)

MEASURED 2026-11-03, the first version of the POV proxy was a false
positive: it counted OCCURRENCES of an interiority verb, so "she
realized" and "She felt" -- both the same character, Ella, in one
unbroken third-person scene -- tripped it. It now counts DISTINCT
interiority SUBJECTS, which is what a POV shift actually looks like.

And five of the six candidate proxies turned out to be DEAD: they never
fire on real output. That is the honest answer for those rules --
mechanical coverage is not available with a regex, and a check that never
fires is worse than no check, because it implies coverage that is not
there.

The proxies are keyed by a TEXT FRAGMENT of their rule, not by an id:
ids were positional once and are now derived from the rule text.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

SYN = Path('/Users/brettgershon/.openclaw/workspace/projects/syntaxis')
PACK = SYN / 'packs' / 'creative-prose'
REPORT = SYN / 'reports' / 'creative-prose-ab-validation-2026-11-03-fullctx.md'

PROXIES = {
    'begin with one voice': {
        'measures': 'a POV shift: distinct subjects of interiority in one scene',
        # Count DISTINCT subjects, not occurrences. "she realized" and
        # "She felt" are the same viewpoint.
        'kind': 'distinct_subjects',
        'pattern': r'\b(he|she|they|I|we)\s+(?:thought|felt|noticed|realized|remembered|knew|wondered|hoped)\b',
        'limit': 2,
        'unit': 'distinct interiority subjects',
    },
    'reveal everything in summary': {
        'measures': 'narration in the past-tense summary mode',
        'kind': 'count',
        'pattern': r'\b(?:he|she|they|it)\s+had\s+(?:been|done|gone|made|said|known|felt)\b',
        'limit': 2, 'unit': 'past-perfect narration clauses',
    },
    'confuse dialogue with scene': {
        'measures': 'a scene made only of dialogue',
        'kind': 'count',
        'pattern': r'^\s*["“][^"”]{2,}["”]\s*$',
        'limit': 3, 'unit': 'consecutive dialogue-only lines',
    },
    'describe everything': {
        'measures': 'dense sensory enumeration',
        'kind': 'count',
        'pattern': r'\b(?:see|hear|feel|taste|smell|saw|heard|felt|tasted|smelled)\b[^.]{0,60}\b(?:and|or)\b[^.]{0,60}\b(?:and|or)\b',
        'limit': 1, 'unit': 'sensory enumerations',
    },
    'resolve tension with a speech': {
        'measures': 'a speech that states the meaning of the scene',
        'kind': 'pattern',
        'pattern': r'\b(?:what (?:this|that) means|what (?:we|I) (?:just )?did|I (?:realize|understand) now|this is (?:what|why))\b',
    },
    'write a scene where nothing changes': {
        'measures': 'a scene that says nothing changed',
        'kind': 'pattern',
        'pattern': r'\b(?:and nothing (?:changed|happened)|everything (?:was|felt) (?:the same|unchanged))\b',
    },
}

rules = json.loads((PACK / 'rules.json').read_text())['rules']


def rule_id_for(fragment):
    for r in rules:
        if fragment.lower() in r['text'].lower():
            return r['id']
    return None


def grab(text):
    m = re.search(r'```\n(.*?)\n```', text, re.S)
    return m.group(1) if m else ''


report = REPORT.read_text()
sections = re.split(r'^## Prompt \d+: ', report, flags=re.M)[1:]

outputs = []
for sec in sections:
    label = sec.split('\n', 1)[0].strip()
    m = re.search(r'### Run A \(with pack\)(.*?)### Run B \(bare\)', sec, re.S)
    if not m:
        continue
    a, b = grab(m.group(1)), grab(sec[m.end():])
    if a.strip():
        outputs.append(('A', label, a))
    if b.strip():
        outputs.append(('B', label, b))

print(f'  real outputs to test against: {len(outputs)}')
print()

promoted, rejected = [], []

for fragment, spec in PROXIES.items():
    rid = rule_id_for(fragment)
    rx = re.compile(spec['pattern'], re.I | re.M)
    hits = []
    for side, label, text in outputs:
        found = list(rx.finditer(text))
        if not found:
            continue
        if spec['kind'] == 'count':
            if len(found) > spec['limit']:
                hits.append((side, label, found, len(found)))
        elif spec['kind'] == 'distinct_subjects':
            subjects = {f.group(1).lower() for f in found}
            if len(subjects) > spec['limit']:
                hits.append((side, label, found, sorted(subjects)))
        else:
            hits.append((side, label, found, len(found)))

    print(f"  {rid or fragment}")
    print(f"    ({spec['measures']})")
    if not hits:
        print('    -> DEAD: never fires on real output. NOT promoted.')
        rejected.append((rid or fragment, 'never fires on real output'))
        print()
        continue

    for side, label, found, extra in hits[:4]:
        detail = extra if isinstance(extra, list) else f'{extra} occurrence(s)'
        for f in found[:2]:
            print(f"    [{side}] {label[:32]:<34} {f.group(0)[:48]!r}")
        print(f"           {detail}")
    print()

print('  VERDICT')
print(f"    proxies that fire on real output: {len(PROXIES) - len(rejected)} of {len(PROXIES)}")
for rid, why in rejected:
    print(f'      NOT promoted: {rid} -- {why}')
print()
print('  A proxy that never fires is worse than no check: it implies coverage')
print('  that is not there. The rules these were aimed at stay HUMAN-AUDITABLE.')
