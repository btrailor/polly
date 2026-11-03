"""Add `exercises` to the three original prompts.

The 10 prompts added on 2026-11-03 each declare which rules they
exercise. The three original prompts did not, because the field did not
exist yet when they were written.

Without it, the coverage analysis under-counts: a prompt with no
`exercises` looks like it targets nothing, and the blind-spot number is
computed against a smaller denominator than the real one.

The rule ids are resolved BY TEXT against the current sidecar, so this
script does not hardcode an id and does not break when ids change.
"""
import json
import re
from pathlib import Path

PACK = Path('/Users/brettgershon/.openclaw/workspace/projects/syntaxis/packs/creative-prose')

# Which rules each original prompt targets, described by a TEXT FRAGMENT
# of the rule rather than by an id.
ORIGINAL = {
    'Simple: a scene with a clear point of view': [
        'use thought tags',
        'name emotions',
        'use adverbs to carry emotional weight',
        'open a scene with exposition',
    ],
    'Medium: dialogue that carries subtext': [
        'use adverbs to carry emotional weight',
        'use fancy attributions',
        'explain the subtext',
        'every character sound',
    ],
    'Complex: a scene that turns': [
        'use adverbs to carry emotional weight',
        'reach for a stock comparison',
        'end with a moral',
        'state the theme',
    ],
}

sidecar = json.loads((PACK / 'rules.json').read_text())
rules = sidecar['rules']


def find_rule(fragment):
    for r in rules:
        if fragment.lower() in r['text'].lower():
            return r['id']
    raise SystemExit(f'ERROR: no rule matches {fragment!r}')


cfg = json.loads((PACK / 'validation.json').read_text())
for p in cfg['prompts']:
    fragments = ORIGINAL.get(p['label'])
    if not fragments:
        continue
    p['exercises'] = [find_rule(f) for f in fragments]
    print(f"  {p['label'][:44]:<46} {len(p['exercises'])} rule(s)")

(PACK / 'validation.json').write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + '\n')

all_ex = {oid for p in cfg['prompts'] for oid in (p.get('exercises') or [])}
print(f'  distinct rules exercised: {len(all_ex)} of {len(rules)}')
print(f'  prompts with exercises: {sum(1 for p in cfg["prompts"] if p.get("exercises"))} of {len(cfg["prompts"])}')
