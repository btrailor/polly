"""Can "DO NOT explain the subtext" be checked mechanically?

THE FINDING

The specialist's live output violated a rule the pack already states:

    "It shimmered faintly under the dim light, a subtle disruption to
     what was otherwise perfectly familiar."
    "The small shard in the board game remained on her mind, a
     minuscule detail out of place -- a sign that no one could quite
     explain."

R-dialogue-craft-explain-subtext says: "DO NOT explain the subtext. If
the reader needs it explained, the dialogue isn't doing its job."

So the rule exists. The output broke it. And no check covers it.

This asks the question the audit has been circling: is this rule
mechanically checkable, or is it structural?

The shape of the violation is: an abstraction that NAMES the function of
a concrete detail. "a subtle disruption to what was otherwise perfectly
familiar" -- the detail is not shown, its effect is labelled. "a sign
that no one could quite explain" -- the detail is asserted to be
meaningful.

That IS a recognisable shape. The candidate pattern looks for:
  - an abstraction noun (sign, symbol, omen, meaning, disruption,
    significance, implication) that is predicated of a concrete thing
  - the "to what was otherwise" construction, which names a contrast
    rather than showing it

Both are the LANGUAGE of explaining. The rule says "do not explain",
and explaining is a matter of language.

The test is whether the pattern fires on the violation and stays quiet
on correct prose.
"""
import re
import sqlite3
from pathlib import Path

DB = '/Users/brettgershon/.openclaw/agents/creative-prose-specialist/agent/openclaw-agent.sqlite'
OUT = Path('/Users/brettgershon/.openclaw/workspace/projects/syntaxis/reports/specialist-outputs'
           '/scene-return-2026-11-03.txt')

# The abstractions that LABEL a detail instead of showing it.
ABSTRACT = (r'sign|symbol|omen|message|meaning|significance|implication|'
            r'disruption|metaphor|lesson|point|theme|irony')

# Two shapes:
#  1. an abstraction predicated of a thing: "a sign that", "a symbol of"
#  2. the "to what was otherwise" contrast, which names the difference
PATTERN = (rf'(?:\b(?:a|an|the)\s+(?:{ABSTRACT})\s+(?:that|of|in)\b)'
           rf'|\bto what was otherwise\b'
           rf'|\bremained on (?:her|his|their) mind\b'
           rf'|\bout of place\b')

MUST_CATCH = [
    "It shimmered faintly under the dim light, a subtle disruption to what was otherwise perfectly familiar.",
    "The small shard in the board game remained on her mind, a minuscule detail out of place.",
    "It was a sign that something had changed.",
    "The clock was a symbol of her mother's patience.",
]

MUST_NOT_CATCH = [
    "The sign by the door still read CLOSED.",
    "The old clock ticked on the mantel.",
    "She set the cup down too hard.",
    "The mailbox was dented at one corner.",
    "He ran his thumb along the edge of the receipt.",
    "Her jaw tightened as she looked at the photo.",
]


def fires(text):
    return bool(re.search(PATTERN, text, re.I))


print('  candidate pattern:')
print(f'    {PATTERN}')
print()

print('  must catch:')
bad = 0
for s in MUST_CATCH:
    hit = fires(s)
    if not hit:
        bad += 1
    print(f'    [{"ok  " if hit else "FAIL"}] {s[:72]}')
print()

print('  must NOT catch:')
for s in MUST_NOT_CATCH:
    hit = fires(s)
    if hit:
        bad += 1
    print(f'    [{"ok  " if not hit else "FAIL"}] {"FIRES" if hit else "quiet":<6} {s[:64]}')
print()

# --- the real output ---
prose = OUT.read_text().strip()
sents = [x.strip() for x in re.split(r'(?<=[.!?])\s+', prose) if x.strip()]
hits = [s for s in sents if fires(s)]
print(f'  the specialist\'s output: {len(hits)} sentence(s) flagged')
for h in hits:
    print(f'    "{h[:104]}"')
print()

# --- the A/B baseline: does it fire on the 26 outputs? ---
REPORT = SYNREPORT = Path('/Users/brettgershon/.openclaw/workspace/projects/syntaxis/reports'
                          '/creative-prose-ab-validation-2026-11-03-fullctx.md')
text = REPORT.read_text()
secs = re.split(r'^## Prompt \d+: ', text, flags=re.M)[1:]
baseline = 0
newly = []
for sec in secs:
    m = re.search(r'### Run A \(with pack\)(.*?)### Run B \(bare\)', sec, re.S)
    if not m:
        continue
    label = sec.split('\n', 1)[0].strip()
    for side, body in (('A', m.group(1)), ('B', sec[m.end():])):
        t = grab(body) if False else (re.search(r'```\n(.*?)\n```', body, re.S).group(1)
                                      if re.search(r'```\n(.*?)\n```', body, re.S) else '')
        if not t.strip():
            continue
        for sent in re.split(r'(?<=[.!?])\s+', t):
            if fires(sent):
                baseline += 1
                newly.append((side, label, sent.strip()))
print(f'  the 26-output A/B baseline: {baseline} sentence(s) would flag')
for side, label, sent in newly[:8]:
    print(f'    {side} {label[:30]:<32} "{sent[:80]}"')
if baseline > 8:
    print(f'    ... and {baseline - 8} more')
print()
print(f'  failures: {bad}')
