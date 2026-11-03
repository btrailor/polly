"""Carry `ruleId` into every violation the check runner reports.

The runner emits `{rule, evidence}`. The rule text is a sentence; the
ruleId is the stable key. Without the id, a violation cannot be
attributed to a rule -- and attribution is what tells you whether a
measurement can even SEE what it is measuring.

Concretely: the 13-prompt run's 12 violations could not be assigned to
rules, so it was impossible to see that 24 of the rules the new prompts
target have no mechanical check at all. The measurement was blind to
exactly what the new prompts were built for, and the report could not
say so.

Adding the id to every violation object makes that visible. It is a
pure addition -- the existing `rule` field is unchanged, so nothing that
reads the old shape breaks.
"""
import re
from pathlib import Path

p = Path('/Users/brettgershon/.openclaw/workspace/projects/syntaxis/scripts/ab_check_runner.js')
s = p.read_text()

# Every violation object is built as {rule: ..., evidence: ...}. Add
# ruleId alongside.
before = s

# 1. The multi-line form: out.push({ rule: X, evidence: Y });
s = re.sub(
    r'(\n(\s+)rule: ([^\n]+?),\n\s+evidence: )',
    lambda m: (m.group(1).replace('evidence: ', 'ruleId: check.ruleId || null, evidence: ')),
    s,
)

p.write_text(s)

added = s.count('ruleId: check.ruleId')
print(f'  added ruleId to {added} violation object(s)')
if added == 0:
    print('  NOTHING CHANGED -- the pattern did not match; the file is unchanged')
    raise SystemExit(1)
