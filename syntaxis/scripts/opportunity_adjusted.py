"""Opportunity-adjusted violation rates.

THE MEASUREMENT PROBLEM, one level deeper than length.

The 13-prompt full-context run read: raw violations 6 vs 6 (tied),
per 100 sentences 1.42 vs 1.61, per 100 words 0.11 vs 0.11. Tied.

But the arms are not producing the same KIND of output. Measured:

  arm       words  sentences  w/sent  dialogue tags  speech verbs  quotes
  with-pack  5236       424    12.3             34           40      131
  bare      5244       372    14.1             10           11       58

The with-pack arm writes **3.1x more dialogue tags** and **2.2x more
dialogue** (131 quoted exchanges against 58). That is not a defect --
the pack is a prose CRAFT pack that teaches dialogue craft, and the
prompts ask for scenes with dialogue. So the pack arm is doing more of
the thing the dialogue-tag rules govern.

Tags per speech verb: with-pack 0.85, bare 0.91. The arms tag at
essentially the SAME rate.

So the right question is not "how many violations" but "what fraction of
the opportunities to violate each rule did each arm miss". A rule that
governs dialogue has dialogue opportunities; a rule that governs
sentence openings has sentence openings.

For each rule, this computes:
  - the OPPORTUNITY count for that rule (what the rule is about)
  - the violations
  - the rate per opportunity

That is the measure that is comparable between arms whose output
composition differs.

This is the same class of error as the length confound, one level
deeper: length was the opportunity for ANY rule; output COMPOSITION is
the opportunity for a SPECIFIC rule.

TWO THINGS THIS GOT WRONG FIRST, both fixed here:

1. The denominator counted opportunities only for rules that had a
   violation SOMEWHERE in the run. A rule with many opportunities and no
   violations was left out of the denominator entirely, which inflated
   both arms' rates and did so unevenly. Now every rule with an
   opportunity measure contributes its opportunities for every output.

2. The rules were keyed by ID, and IDs changed (positional -> derived
   from the rule text). A script that hardcoded an ID broke silently.
   The measures are now keyed by a FRAGMENT OF THE RULE'S TEXT and
   resolved against the sidecar, so an ID change cannot break it.
"""
import json
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

SYN = Path('/Users/brettgershon/.openclaw/workspace/projects/syntaxis')
PACK = SYN / 'packs' / 'creative-prose'
RUNNER = SYN / 'scripts' / 'ab_check_runner.js'

cfg = json.loads((PACK / 'validation.json').read_text())
rules = {r['id']: r['text'] for r in json.loads((PACK / 'rules.json').read_text())['rules']}
RULE_TEXT = rules

# The opportunity measure for each checked rule. Keyed by a fragment of
# the rule's TEXT, not by its id.
OPPORTUNITY = {
    # dialogue-tag rules: opportunity = dialogue tags
    'use adverbs to carry emotional weight': ('dialogue tags', re.compile(
        r'\b(said|replied|asked|answered|shouted|whispered|murmured|added|continued)\b', re.I)),
    'use fancy attributions': ('dialogue tags', re.compile(
        r'\b(said|replied|asked|answered|shouted|whispered|murmured|added|continued)\b', re.I)),
    # stock comparisons: opportunity = figurative comparisons
    'reach for a stock comparison': ('comparative phrases', re.compile(
        r'\b(like|as)\s+(a|an|the)\b', re.I)),
    # adjective stacks: opportunity = comma-separated adjective runs
    'stack adjectives': ('comma-separated lists', re.compile(r'\w+,\s*\w+', re.I)),
    # thought tags: opportunity = sentences
    'use thought tags': ('sentences', None),
    # naming emotions: opportunity = sentences
    'name emotions': ('sentences', None),
    # stating the theme: opportunity = sentences
    'state the theme': ('sentences', None),
    # dialect: opportunity = sentences
    'write dialect phonetically': ('sentences', None),
    # exposition opening: opportunity = scenes (prompts)
    'open a scene with exposition': ('scenes', None),
}


def opportunity_for(rule_text):
    """The opportunity measure for a rule, resolved by its text."""
    low = rule_text.lower()
    for fragment, spec in OPPORTUNITY.items():
        if fragment in low:
            return spec
    return None


# Resolve each rule id to its measure, up front.
RULE_MEASURE = {}
for rid, text in rules.items():
    spec = opportunity_for(text)
    if spec is not None:
        RULE_MEASURE[rid] = spec


def grab(text):
    m = re.search(r'```\n(.*?)\n```', text, re.S)
    return m.group(1) if m else ''


def run(text, tag):
    tmp = Path(f'/tmp/_opadj_{tag}.txt')
    tmp.write_text(text)
    proc = subprocess.run(
        ['node', str(RUNNER), '--pack', str(PACK), '--input', str(tmp), '--json'],
        capture_output=True, text=True, timeout=120)
    try:
        return json.loads(proc.stdout).get('violations', [])
    except Exception:
        return []


report = Path(sys.argv[1])
text = report.read_text()
sections = re.split(r'^## Prompt \d+: ', text, flags=re.M)[1:]

viol = defaultdict(lambda: {'A': 0, 'B': 0})
opp = defaultdict(lambda: {'A': 0, 'B': 0})
outputs_seen = 0

for sec in sections:
    m = re.search(r'### Run A \(with pack\)(.*?)### Run B \(bare\)', sec, re.S)
    if not m:
        continue
    for side, body in (('A', m.group(1)), ('B', sec[m.end():])):
        t = grab(body)
        if not t.strip():
            continue
        outputs_seen += 1
        sentences = len([x for x in re.split(r'(?<=[.!?])\s+', t) if x.strip()])

        # Violations in this output.
        for v in run(t, side):
            rid = v.get('ruleId')
            if rid:
                viol[rid][side] += 1

        # Opportunities for EVERY rule with a measure -- not only the
        # rules that happened to be violated somewhere.
        for rid, (unit, rx) in RULE_MEASURE.items():
            if rx is None:
                opp[rid][side] += sentences
            else:
                opp[rid][side] += len(rx.findall(t))

print('  OPPORTUNITY-ADJUSTED violation rates')
print()
print(f"  {'rule':<52} {'opp unit':<22} {'A rate':>8} {'B rate':>8}  reading")
print('  ' + '-' * 108)
for rid in sorted(RULE_MEASURE, key=lambda r: -(viol[r]['A'] + viol[r]['B'])):
    if viol[rid]['A'] + viol[rid]['B'] == 0:
        continue
    unit = RULE_MEASURE[rid][0]
    ra = 100 * viol[rid]['A'] / max(1, opp[rid]['A'])
    rb = 100 * viol[rid]['B'] / max(1, opp[rid]['B'])
    if ra < rb:
        reading = f'pack better ({rb/max(ra,0.01):.1f}x)'
    elif ra == rb:
        reading = 'tie'
    else:
        reading = f'PACK WORSE ({ra/max(rb,0.01):.1f}x)'
    print(f"  {rid:<52} {unit:<22} {ra:>7.1f}% {rb:>7.1f}%  {reading}")
    print(f"      {rules.get(rid, '')[:92]}")

print()
print('  rules with a measure but no violation in either arm (the denominator still counts them):')
quiet = [rid for rid in RULE_MEASURE if viol[rid]['A'] + viol[rid]['B'] == 0]
for rid in quiet:
    print(f"    {rid:<52} opportunities A={opp[rid]['A']} B={opp[rid]['B']}")
print()

print('  and the aggregate, opportunity-adjusted across all measured rules:')
tv = {'A': sum(viol[r]['A'] for r in RULE_MEASURE), 'B': sum(viol[r]['B'] for r in RULE_MEASURE)}
to = {'A': sum(opp[r]['A'] for r in RULE_MEASURE), 'B': sum(opp[r]['B'] for r in RULE_MEASURE)}
print(f"    with-pack: {tv['A']} violations / {to['A']} opportunities = {100*tv['A']/max(1,to['A']):.2f}%")
print(f"    bare:      {tv['B']} violations / {to['B']} opportunities = {100*tv['B']/max(1,to['B']):.2f}%")
print(f"    outputs measured: {outputs_seen}")
