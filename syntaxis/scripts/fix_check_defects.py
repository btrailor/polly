"""Fix the two defects the rule-id mapping exposed.

DEFECT 1 — phantom check.
  check 11 verifies "DO NOT reach for a stock comparison or phrase where
  a concrete detail would do." That rule does not exist in the pack.
  Measured impact: with the phantom in place, the BEFORE run reads
  "pack wins 1.6x". With it removed, the BEFORE run reads "pack LOSES
  0.5x". The phantom was masking the original regression -- it marked
  the bare arm down for a rule the pack never states, and the pack got
  no benefit from it.

  Fix: the rule is real and worth having; the PACK was missing it, not
  the check. Add the rule to prose-style.json (where the other
  concrete-detail guidance lives), so the check verifies something the
  model was actually told.

DEFECT 2 — double counting.
  checks 3 and 10 both target R-prose-style-02. check 3 is a PATTERN
  (flags every occurrence); check 10 is a MAX-COUNT with limit 1
  (flags when there is more than one). Two adverb tags therefore trip
  check 3 twice AND check 10 once -- 3 violations for one problem.

  Measured impact: BEFORE A goes 2.29 -> 1.53 per 100 sentences when
  the duplicate is removed.

  Fix: keep the PATTERN (it catches every instance) and drop the
  MAX-COUNT (it restates the same rule at a threshold). One rule, one
  check.

Both fixes change what the A/B measures, so the verdict must be
recomputed afterwards -- which is the point of making the gap visible.
"""
import json
import re
from pathlib import Path

PACK = Path('/Users/brettgershon/.openclaw/workspace/projects/syntaxis/packs/creative-prose')

# --- DEFECT 1: add the missing rule to prose-style.json ---
prose = PACK / 'patterns' / 'prose-style.json'
d = json.loads(prose.read_text())
body = d['body']

RULE = ("DO NOT reach for a stock comparison or phrase where a concrete "
        "detail would do.")

if RULE not in body:
    # Place it next to the other concrete-detail guidance, immediately
    # after the "DO NOT describe everything" rule.
    anchor = re.search(r'^(- DO NOT describe everything\.[^\n]*(?:\n(?![-#])[^\n]+)*)', body, re.M)
    assert anchor, 'could not find the anchor rule'
    insert_at = anchor.end()
    body = body[:insert_at] + '\n- ' + RULE + '\n' + body[insert_at:]
    d['body'] = body
    prose.write_text(json.dumps(d, indent=2, ensure_ascii=False) + '\n')
    print('  added the missing rule to prose-style.json')
else:
    print('  rule already present')

# --- DEFECT 2: drop the duplicate max-count check ---
val = PACK / 'validation.json'
cfg = json.loads(val.read_text())
before = len(cfg['checks'])
cfg['checks'] = [c for c in cfg['checks']
                 if not (c.get('ruleId') == 'R-prose-style-02' and c.get('kind') == 'max-count')]
removed = before - len(cfg['checks'])
val.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + '\n')
print(f'  removed {removed} duplicate check(s); {len(cfg["checks"])} checks remain')
