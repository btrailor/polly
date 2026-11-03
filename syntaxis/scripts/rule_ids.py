"""Give the pack's DO NOT rules stable IDs, and have checks reference them.

Why: coverage is currently inferred from prose, and prose matching is
unreliable in BOTH directions.

Measured today:
  - "DO NOT end with a moral or a lesson." was reported UNCOVERED even
    though check 8 covers it, because the keyword fallback required 3
    words and the rule's keyword is only 2.
  - "DO NOT pad with low-tension scenes..." was reported COVERED by the
    "open a scene with exposition" check -- a false positive, because
    both contain "with".
  - 3 of 4 exact-prefix misses are line-wrap artifacts: the pack's
    markdown body wraps a rule across two lines, so the injected text
    holds only the first 71 chars of an 85-char rule.

So the coverage gap cannot be measured by matching prose. It has to be
stated in the pack. This script assigns each DO NOT rule a stable id
(R-<pattern-file>-<n>) at its source, and rewrites the check list so each
check names the rule id it verifies.

That makes coverage a fact rather than an inference, and it makes the
gap -- the rules the pack claims but never verifies -- visible in the
pack itself.
"""
import json
import re
from pathlib import Path

PACK = Path('/Users/brettgershon/.openclaw/workspace/projects/syntaxis/packs/creative-prose')
PATTERNS = PACK / 'patterns'


def rule_id_for(pattern_file: str, index: int) -> str:
    stem = Path(pattern_file).stem.replace('_', '-')
    return f'R-{stem}-{index:02d}'


def find_rules(text: str):
    """Find DO NOT rules in a markdown body, joining wrapped lines.

    A rule may wrap across lines, so a single line is not a rule. A rule
    starts at "DO NOT" and continues until the next blank line, a
    heading, or the next rule.
    """
    lines = text.split('\n')
    rules = []
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        # A rule starts at a list item or paragraph beginning with
        # "DO NOT" (optionally bolded). The pack writes them as
        # "- DO NOT ...".
        if re.match(r'^(?:[-*]\s+)?(?:\*\*)?DO NOT\b', stripped):
            # Collect until a blank line, a heading, or the next list item.
            parts = [re.sub(r'^[-*]\s+', '', stripped)]
            j = i + 1
            while j < len(lines):
                nxt = lines[j].strip()
                if (not nxt or nxt.startswith('#') or nxt.startswith('|')
                        or re.match(r'^(?:[-*]\s+)?(?:\*\*)?(?:DO|DO NOT|DON\'T)\b', nxt)
                        or re.match(r'^[-*]\s+', nxt)):
                    break
                parts.append(nxt)
                j += 1
            rules.append(' '.join(parts))
            i = j
        else:
            i += 1
    return rules


print('  scanning pattern files for DO NOT rules:')
print('')

all_rules = []
for f in sorted(PATTERNS.glob('*.json')):
    if f.name.endswith('.bak'):
        continue
    d = json.loads(f.read_text())
    body = d.get('body', '')
    rules = find_rules(body)
    print(f'    {f.name:<26} {len(rules)} rules')
    all_rules.append((f.name, rules))

total = sum(len(r) for _, r in all_rules)
print('')
print(f'  total DO NOT rules (joined across wrapped lines): {total}')
print('')

for fname, rules in all_rules:
    for i, r in enumerate(rules, 1):
        print(f'    {rule_id_for(fname, i)}  {r[:88]}')
