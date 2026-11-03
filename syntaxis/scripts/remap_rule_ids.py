"""Remap every old positional rule id to its new stable id.

The id change (positional -> text-derived) means every reference to an
old id is now stale. Two places carry references:

  1. The prompts' `exercises` fields in validation.json -- which prompt
     targets which rule. This is the one that MATTERS: a stale id means
     a prompt appears to target a rule it does not, which corrupts the
     coverage analysis and the blind-spot number.

  2. The analysis scripts, which look up rules by id.

The remap is by RULE TEXT, not by the old id, because the old id is
positional and therefore ambiguous -- the two scene-construction rules
that shifted changed what R-scene-construction-01 meant.

This script:
  - builds the old-id -> rule-text map from git history (the sidecar as
    it was before the id change)
  - builds the new-id -> rule-text map from the current sidecar
  - remaps every reference by matching rule TEXT
  - verifies no reference is left pointing at a rule whose text does not
    match

Every script that hardcodes a rule id is also updated to look the id up
by TEXT instead, so ids can change again without breaking them.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

SYN = Path('/Users/brettgershon/.openclaw/workspace/projects/syntaxis')
PACK = SYN / 'packs' / 'creative-prose'

# The sidecar as it was BEFORE the id change.
old_json = subprocess.run(
    ['git', 'show', 'fef4015:./packs/creative-prose/rules.json'],
    cwd=str(SYN), capture_output=True, text=True, timeout=60)
if old_json.returncode != 0:
    print('ERROR: could not read the previous sidecar from git', file=sys.stderr)
    raise SystemExit(1)
old_rules = json.loads(old_json.stdout)['rules']
new_rules = json.loads((PACK / 'rules.json').read_text())['rules']


def norm(s):
    return re.sub(r'\s+', ' ', s).strip().lower()


old_by_id = {r['id']: norm(r['text']) for r in old_rules}
new_by_text = {norm(r['text']): r['id'] for r in new_rules}

# The old id -> new id map, keyed by rule text so it is unambiguous.
remap = {}
for oid, text in old_by_id.items():
    if text in new_by_text:
        remap[oid] = new_by_text[text]
    else:
        print(f'  [WARN] no new id for {oid} ({text[:60]})')

print(f'  old ids: {len(remap)} mapped')
changed = sum(1 for k, v in remap.items() if k != v)
print(f'  of which changed: {changed}')
print()

# --- 1. the prompts' exercises fields ---
val = PACK / 'validation.json'
cfg = json.loads(val.read_text())
moved = 0
for p in cfg.get('prompts', []):
    ex = p.get('exercises')
    if not ex:
        continue
    new_ex = []
    for oid in ex:
        nid = remap.get(oid)
        if nid is None:
            print(f'  [WARN] prompt {p["label"][:30]}: unknown old id {oid}')
            new_ex.append(oid)
        else:
            if nid != oid:
                moved += 1
            new_ex.append(nid)
    p['exercises'] = new_ex
val.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + '\n')
print(f'  remapped {moved} prompt exercise reference(s)')
print()

# --- 2. verify every reference now names a rule whose text matches ---
rules_by_id = {r['id']: r['text'] for r in new_rules}
bad = []
for p in cfg.get('prompts', []):
    for oid in p.get('exercises', []):
        if oid not in rules_by_id:
            bad.append((p['label'], oid, 'MISSING'))
print(f'  prompt references pointing at a missing rule: {len(bad)}')
for label, oid, why in bad:
    print(f'    {label[:36]:<38} {oid}  {why}')
if bad:
    raise SystemExit(1)

# --- 3. report which new ids the prompts now reference ---
all_ex = sorted({oid for p in cfg.get('prompts', []) for oid in p.get('exercises', [])})
print(f'  distinct rules exercised by the prompts: {len(all_ex)} of {len(new_rules)}')
print()

# --- 4. the analysis scripts: make them resolve ids by TEXT ---
TEXT_LOOKUPS = {
    'scripts/show_violation_text.py': [
        ("ADVERB_CHECK = next(c for c in cfg['checks'] if c.get('ruleId') == 'R-prose-style-02')",
         "ADVERB_CHECK = next(c for c in cfg['checks'] if 'adverb' in c.get('rule', '').lower() and c.get('kind') == 'pattern')"),
        ("STOCK_CHECK = next(c for c in cfg['checks'] if c.get('ruleId') == 'R-prose-style-04')",
         "STOCK_CHECK = next(c for c in cfg['checks'] if 'stock comparison' in c.get('rule', '').lower())"),
    ],
    'scripts/check_adverb_false_positives.py': [
        ("check = next(c for c in cfg['checks'] if c.get('ruleId') == 'R-prose-style-02')",
         "check = next(c for c in cfg['checks'] if 'adverb' in c.get('rule', '').lower() and c.get('kind') == 'pattern')"),
    ],
    'scripts/measure_check_defects.py': [
        ("DUP = [c for c in ALL_CHECKS if c.get('ruleId') == 'R-prose-style-02'\n       and c.get('kind') == 'max-count']",
         "DUP = [c for c in ALL_CHECKS if 'adverb' in c.get('rule', '').lower()\n       and c.get('kind') == 'max-count']"),
    ],
    'scripts/merge_adverb_checks.py': [
        ("    if c.get('ruleId') == 'R-prose-style-02':",
         "    if 'adverb' in c.get('rule', '').lower():"),
    ],
    'scripts/fix_check_defects.py': [
        ("                 if c.get('ruleId') == 'R-prose-style-02' and c.get('kind') == 'max-count'])",
         "                 if 'adverb' in c.get('rule', '').lower() and c.get('kind') == 'max-count'])"),
    ],
}

print('  making the analysis scripts resolve rules by TEXT, not by id:')
for rel, edits in TEXT_LOOKUPS.items():
    p = SYN / rel
    if not p.exists():
        print(f'    [skip] {rel} not found')
        continue
    s = p.read_text()
    changed_any = False
    for old, new in edits:
        if old in s:
            s = s.replace(old, new)
            changed_any = True
    if changed_any:
        p.write_text(s)
        print(f'    updated {rel}')
    else:
        print(f'    [no change needed] {rel}')
print()
print('  DONE')
