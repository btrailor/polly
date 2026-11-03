"""Merge the adverb checks instead of deleting one.

The two checks on R-prose-style-02 were not duplicates in COVERAGE,
only in INTENT:

  check 3  PATTERN    verbs: said|shouted|whispered|murmured|replied|asked
  check 10 MAX-COUNT  verbs: said|replied|asked|answered|shouted|
                              whispered|murmured|added|continued

The max-count covered three verbs the pattern did not (answered, added,
continued), so deleting it outright would have lost detections. But
keeping both double-counts: two adverb tags tripped the pattern twice
AND the max-count once -- 3 violations for one problem, in the pack's
terms.

Measured impact of the double count: the BEFORE run's with-pack arm
read 2.29 violations per 100 sentences instead of 1.53.

The fix is to keep ONE check with the UNION of both verb lists. One
rule, one check, no lost coverage, no double counting. The severity
signal the max-count carried (2+ occurrences) is not lost -- it is
visible in the count itself.
"""
import json
from pathlib import Path

PACK = Path('/Users/brettgershon/.openclaw/workspace/projects/syntaxis/packs/creative-prose')
val = PACK / 'validation.json'
cfg = json.loads(val.read_text())

PATTERN_VERBS = r'\b(said|shouted|whispered|murmured|replied|asked)\b'
MAXCOUNT_VERBS = r'\b(said|replied|asked|answered|shouted|whispered|murmured|added|continued)\b'

# The union, in a stable order. The tail (\s+\w+ly) is what makes it
# an ADVERB check rather than a "speech verb exists" check, so it must
# be preserved from both source patterns.
UNION_VERBS = r'\b(said|replied|asked|answered|shouted|whispered|murmured|added|continued)\s+\w+ly\b'

changed = False
for c in cfg['checks']:
    if 'adverb' in c.get('rule', '').lower():
        if c.get('kind') == 'max-count':
            c['_removed'] = 'merged into the pattern check: same rule, union of verb lists'
            changed = True
        elif c.get('kind') == 'pattern':
            if c.get('pattern') != UNION_VERBS:
                print(f"  pattern was: {c.get('pattern')}")
                print(f"  pattern now: {UNION_VERBS}")
                c['pattern'] = UNION_VERBS
                c['evidence'] = 'emotional adverb attached to a dialogue tag'
                c['note'] = ('verb list is the union of the former pattern and max-count '
                             'lists, so one check covers the rule without double counting')
                changed = True

# Drop the marked-for-removal check.
kept = [c for c in cfg['checks'] if not c.get('_removed')]
for c in kept:
    c.pop('_removed', None)
cfg['checks'] = kept
val.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + '\n')

print(f'  checks now: {len(cfg["checks"])}')
for c in cfg['checks']:
    if 'adverb' in c.get('rule', '').lower():
        print(f"  {c['ruleId']}: kind={c['kind']}  pattern={c.get('pattern')}")
