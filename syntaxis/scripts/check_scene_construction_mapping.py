"""Show the check that was silently mis-pointed, and confirm it is fixed.

Before the id-stability fix, the check for "DO NOT open a scene with
exposition" pointed at R-scene-construction-01 -- which, after the
extractor was fixed to catch two more rules, was the CROSS-SCENE OPENING
rule instead. The reference was not broken; the id existed. It just
pointed at the wrong rule, silently.
"""
import json
from pathlib import Path

PACK = Path('/Users/brettgershon/.openclaw/workspace/projects/syntaxis/packs/creative-prose')
cfg = json.loads((PACK / 'validation.json').read_text())
rules = {r['id']: r['text'] for r in json.loads((PACK / 'rules.json').read_text())['rules']}

print('  the scene-construction checks, and what they now name:')
print()
for c in cfg['checks']:
    rid = c.get('ruleId', '')
    if 'scene-construction' not in rid:
        continue
    print(f"    {rid}")
    print(f"      check: {c.get('rule', '')}")
    print(f"      rule : {rules.get(rid, '?')}")
    print()

print('  the cross-scene rules (not checkable in a one-scene measurement):')
for rid, text in rules.items():
    if 'consecutive scenes' in text:
        rec = next(r for r in json.loads((PACK / 'rules.json').read_text())['rules']
                   if r['id'] == rid)
        print(f"    {rid}")
        print(f"      {text}")
        print(f"      reason: {rec.get('notCheckable', '(none)')}")
