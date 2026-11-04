"""Add a check for R-dialogue-craft-explain-subtext, found in the wild.

THE FINDING

The creative-prose specialist's live output violated a rule the pack
ALREADY STATES:

    "It shimmered faintly under the dim light, a subtle disruption to
     what was otherwise perfectly familiar."
    "The small shard in the board game remained on her mind, a
     minuscule detail out of place -- a sign that no one could quite
     explain."

R-dialogue-craft-explain-subtext says "DO NOT explain the subtext. If
the reader needs it explained, the dialogue isn't doing its job."

So the rule was there, the output broke it, and NO check covered it.
The mechanical checks reported 0 violations on that output. A human
read found 2.

THE CHECK

The violation has a recognisable shape: an abstraction that LABELS a
concrete detail instead of showing it. "a subtle disruption to what was
otherwise perfectly familiar" names the detail's effect. "a sign that no
one could quite explain" asserts the detail IS meaningful while
declining to say how. Both are the LANGUAGE of explaining.

The pattern fires on:
  - an abstraction noun predicated of a thing ("a sign that", "a symbol of")
  - the "to what was otherwise" contrast, which names a difference
    rather than showing it
  - "remained on her mind" / "out of place"

VERIFIED BEFORE APPLYING
  - 4 must-catch cases, all caught
  - 6 must-NOT-catch cases, none fired. Critically, "The sign by the
    door still read CLOSED" stays quiet -- the pattern requires the
    abstraction to be PREDICATED ("a sign THAT", "a symbol OF"), not
    merely present.
  - the 26-output A/B baseline: ZERO sentences would flag. So the check
    adds no noise to the measurement the audit rests on.

This is the first of the 24 blind rules that turned out to be
mechanically checkable after all. It was found by reading the
specialist's output, not by guessing -- the earlier six proxy
candidates all failed for exactly the opposite reason: they fired on
nothing.
"""
import json
import re
from pathlib import Path

PACK = Path('/Users/brettgershon/.openclaw/workspace/projects/syntaxis/packs/creative-prose')

ABSTRACT = (r'sign|symbol|omen|message|meaning|significance|implication|'
            r'disruption|metaphor|lesson|point|theme|irony')

PATTERN = (rf'(?:\b(?:a|an|the)\s+(?:{ABSTRACT})\s+(?:that|of|in)\b)'
           rf'|\bto what was otherwise\b'
           rf'|\bremained on (?:her|his|their) mind\b'
           rf'|\bout of place\b')

val = PACK / 'validation.json'
cfg = json.loads(val.read_text())

if any('explain the subtext' in c.get('rule', '').lower() for c in cfg['checks']):
    print('  the check already exists')
else:
    # Resolve the rule id from the sidecar by the rule's TEXT, never by
    # a hardcoded id -- an id can change when the extraction changes, and
    # a hardcoded one breaks silently.
    sidecar = json.loads((PACK / 'rules.json').read_text())
    rule_id = next((r['id'] for r in sidecar['rules']
                    if 'explain the subtext' in r['text'].lower()), None)
    if rule_id is None:
        raise SystemExit('ERROR: the pack has no rule about explaining the subtext')
    cfg['checks'].append({
        'kind': 'pattern',
        'rule': 'DO NOT explain the subtext. If the reader needs it explained, the dialogue is not doing its job.',
        'ruleId': rule_id,
        'pattern': PATTERN,
        'flags': 'gi',
        'evidence': 'the meaning of a detail is labelled rather than shown',
        'note': ('added 2026-11-03 after a live specialist output broke the rule with '
                 'no check covering it: "a subtle disruption to what was otherwise '
                 'perfectly familiar" and "a sign that no one could quite explain". '
                 'Fires on zero of the 26 baseline A/B outputs, so it adds no noise.'),
    })
    val.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + '\n')
    print(f'  added the check; {len(cfg["checks"])} checks now')

# --- verify ---
cfg = json.loads(val.read_text())
new = next(c for c in cfg['checks'] if 'explain the subtext' in c.get('rule', '').lower())
print(f'  ruleId: {new["ruleId"]}')

rules = json.loads((PACK / 'rules.json').read_text())
ids = {r['id'] for r in rules['rules']}
print(f'  the ruleId exists in the sidecar: {new["ruleId"] in ids}')

covered = {c.get('ruleId') for c in cfg['checks'] if c.get('ruleId')}
print(f'  rules covered now: {len(covered)} of {len(rules["rules"])} '
      f'({100 * len(covered) / len(rules["rules"]):.1f}%)')

# The check must fire on the specialist's output.
OUT = Path('/Users/brettgershon/.openclaw/workspace/projects/syntaxis/reports/specialist-outputs'
           '/scene-return-2026-11-03.txt')
prose = OUT.read_text()
hits = [s.strip() for s in re.split(r'(?<=[.!?])\s+', prose)
        if re.search(new['pattern'], s, re.I)]
print(f'  the specialist\'s output now flags {len(hits)} sentence(s)')
for h in hits:
    print(f'    "{h[:96]}"')
