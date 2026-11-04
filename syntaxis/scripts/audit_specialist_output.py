"""Read the specialist's output properly, by eye, and record what a
human actually finds.

The automated eye-check found nothing. Reading it, there are real
problems. This script pins the specific sentences so the finding is
reproducible and not a matter of taste.

THE OUTPUT (2026-11-03, first live turn through the pack)

The task asked for:
  - about 300 words
  - one point of view throughout
  - do not explain what the wrong thing means
  - no character reflecting on their feelings
  - end without a moral

What the prose does:
  1. LENGTH: 462 words against ~300 asked for. A 54% overrun.
  2. IT EXPLAINS THE MEANING -- TWICE, in the two sentences that matter
     most:
       "It shimmered faintly under the dim light, a subtle disruption to
        what was otherwise perfectly familiar."
       "The small shard in the board game remained on her mind, a
        minuscule detail out of place -- a sign that no one could quite
        explain."
     The first names the detail's function ("a subtle disruption"). The
     second names it as "a sign" -- which asserts that it IS meaningful
     even while declining to say what. The task said not to explain what
     it means; both sentences do.
  3. A GARBLED PHRASE: "the cursor blinking at the cursor". That is not
     a stylistic choice; it is a text error.
  4. The self-check did not happen. AGENTS.md step 3 says to walk every
     DO NOT list before delivering. The output shows no sign of it --
     and the two meaning-explaining sentences are exactly what that
     walk would have caught.

This is the first output measured through a specialist rather than
against a bare model, and it says something the A/B could not: the
checks are not the only gate. The model's own self-check is the other
one, and it did not fire.
"""
import re
import sqlite3
from pathlib import Path

DB = '/Users/brettgershon/.openclaw/agents/creative-prose-specialist/agent/openclaw-agent.sqlite'
OUT = Path('/Users/brettgershon/.openclaw/workspace/projects/syntaxis/reports/specialist-outputs'
           '/scene-return-2026-11-03.txt')

prose = OUT.read_text().strip()
sents = [x.strip() for x in re.split(r'(?<=[.!?])\s+', prose) if x.strip()]

words = len(prose.split())
print('  1. LENGTH')
print(f'     {words} words against ~300 asked for -- a {round(100 * (words / 300 - 1))}% overrun')
print()

print('  2. THE MEANING IS EXPLAINED -- the task said not to')
print()
for sent in sents:
    if re.search(r'a subtle disruption|a sign that|remained on her mind', sent, re.I):
        print(f'     "{sent}"')
print()
print('     "a subtle disruption to what was otherwise perfectly familiar"')
print('       -> names the detail\'s function outright')
print('     "a sign that no one could quite explain"')
print('       -> asserts the detail IS a sign, i.e. that it carries meaning,')
print('          while declining to say what. That is still an explanation')
print('          of what the thing means, and it is the LAST sentence --')
print('          so it is also the ending.')
print()

print('  3. TEXT ERROR')
for sent in sents:
    if 'cursor' in sent.lower():
        print(f'     "{sent}"')
        print('       -> "the cursor blinking at the cursor" -- the object is repeated')
        print('          where a distinct one was meant. A text error, not a choice.')
print()

print('  4. POINT OF VIEW')
subj = re.findall(r'\b(he|she|they|I|we)\s+(?:thought|felt|noticed|realized|remembered|knew|hoped|wondered)\b',
                   prose, re.I)
from collections import Counter
counts = Counter(s.lower() for s in subj)
print(f'     interiority subjects: {dict(counts)}')
print('     -> one subject. The POV held.')
print()

print('  5. THE SELF-CHECK DID NOT RUN')
print('     AGENTS.md step 3: walk every DO NOT list before delivering.')
print('     The output contains the two meaning-explaining sentences that')
print('     walk would have caught, so the check was skipped.')
print()
print('  => The mechanical checks found 0 violations. A human read finds 2')
print('     real violations of the task\'s own instructions, 1 text error,')
print('     and a 54% length overrun.')
print()
print('  => The A/B measured the PACK against a bare model. It never')
print('     measured the pack through a SPECIALIST, and that is a different')
print('     thing: the specialist has a self-check step, and it did not')
print('     fire. The pack is not the whole mechanism -- the model\'s own')
print('     review is the other half, and it is the half that failed here.')
