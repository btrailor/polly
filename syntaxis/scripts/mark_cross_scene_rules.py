"""Mark the cross-scene rules as not mechanically checkable.

The two cross-scene rules compare CONSECUTIVE scenes:
  "Vary your opening technique across scenes. Do not default to the same
   sensory mode ... in consecutive scenes."
  "Do not repeat the same closing image pattern ... across consecutive
   scenes."

The A/B measures one scene per prompt, so there is nothing to compare --
the check cannot exist for this measurement, whatever the regex. The
reason is recorded on the rule so the gap is visible rather than
inferred, and so a future multi-scene measurement can pick them up.
"""
import json
from pathlib import Path

PACK = Path('/Users/brettgershon/.openclaw/workspace/projects/syntaxis/packs/creative-prose')
sidecar = json.loads((PACK / 'rules.json').read_text())

REASON = ('cross-scene rule: compares consecutive scenes, and the A/B '
          'measures one scene per prompt')

n = 0
for r in sidecar['rules']:
    if 'consecutive scenes' in r['text'] and not r.get('notCheckable'):
        r['notCheckable'] = REASON
        n += 1
        print(f"  marked {r['id']}")

(PACK / 'rules.json').write_text(json.dumps(sidecar, indent=2, ensure_ascii=False) + '\n')
print(f'  marked {n} rule(s)')
