"""Measure the creative-prose specialist's live output.

This is the first time the pack has been measured THROUGH A SPECIALIST
rather than against a bare model.

Two things to measure:
  1. the mechanical checks -- do they catch anything?
  2. the rules NO check covers -- read by eye, because that is exactly
     the blind spot the audit identified, and this is the first real
     output to look at it with

The point of (2): if the specialist's own output violates a rule that no
check covers, the blind spot is not theoretical.
"""
import json
import re
import sqlite3
import subprocess
from pathlib import Path

SYN = Path('/Users/brettgershon/.openclaw/workspace/projects/syntaxis')
PACK = SYN / 'packs' / 'creative-prose'
DB = '/Users/brettgershon/.openclaw/agents/creative-prose-specialist/agent/openclaw-agent.sqlite'

con = sqlite3.connect(f'file:{DB}?mode=ro', uri=True)
cur = con.cursor()
rows = list(cur.execute("select message_id, role, text from session_transcript_fts order by timestamp"))
assistant = [t for mid, role, t in rows if role == 'assistant']
prose = assistant[-1].strip()

# The prose is the message that is not a tool call.
for t in assistant:
    if not t.strip().startswith('{"name"'):
        prose = t.strip()
        break

out_dir = SYN / 'reports' / 'specialist-outputs'
out_dir.mkdir(parents=True, exist_ok=True)
(out_dir / 'scene-return-2026-11-03.txt').write_text(prose + '\n')

words = len(prose.split())
sents = [x for x in re.split(r'(?<=[.!?])\s+', prose) if x.strip()]
print(f'  words: {words} (asked for ~300)   sentences: {len(sents)}')
print()

# --- 1. the mechanical checks ---
tmp = Path('/tmp/_specialist_scene.txt')
tmp.write_text(prose)
proc = subprocess.run(
    ['node', str(SYN / 'scripts' / 'ab_check_runner.js'),
     '--pack', str(PACK), '--input', str(tmp), '--json'],
    capture_output=True, text=True, timeout=180)
viols = json.loads(proc.stdout).get('violations', [])
print(f'  MECHANICAL VIOLATIONS: {len(viols)}')
for v in viols:
    print(f"    {v.get('ruleId', '?'):<46} {v.get('evidence', '')[:40]}")
print()

# --- 2. the rules no check covers, read by eye ---
EYE = {
    'names an emotion (no check covers this shape)': [
        r'\b(?:felt|feels)\s+(?:a\s+)?(?:sense|feeling)\s+of\b',
        r'\b(?:heart|chest|stomach)\s+(?:felt|go(?:es)?)\b',
        r'\bheart (?:clenched|ached|raced|hammered)\b',
        r'\bmind raced\b',
        r'\b(?:felt|feeling) (?:sad|happy|angry|afraid|nervous|uneasy|lonely)\b',
    ],
    'decorative metaphor (the rule about a metaphor as decoration)': [
        r'\b(?:abyss|trapped in time|seemed to stretch|refused to be silenced|'
        r'stirred echoes|looming|whispered (?:a )?promise)\b',
    ],
    'ornate prose (clarity over decoration)': [
        r'\b(?:abyss|ephemeral|luminous|serene|resplendent|palpable)\b',
    ],
    'explains the meaning (subtext told, not shown)': [
        r'\b(?:what it meant|the meaning of|it stirred|unspoken weight|'
        r'knew that something was different|something had shifted)\b',
    ],
    'ends on a moral (the story is not a sermon)': [
        r'\band (?:so|that is) (?:why|the moral)\b',
        r'\bthat (?:was|is) how (?:she|he|they)\w*\b',
    ],
    'opens with exposition (start in motion)': [
        r'^(?:Years later|The next morning|It was|That (?:day|night|evening|morning))',
    ],
}

print('  RULES NO CHECK COVERS -- read by eye:')
print()
found_any = False
for rule, patterns in EYE.items():
    hits = []
    for sent in sents:
        for p in patterns:
            if re.search(p, sent, re.I):
                hits.append(sent.strip())
                break
    if hits:
        found_any = True
        print(f'    {rule}')
        for h in hits:
            print(f'        "{h[:104]}"')
    else:
        print(f'    {rule}: (none)')
    print()

if not found_any:
    print('  No violation of an unchecked rule was found by eye.')
print()

# --- 3. the task's explicit requirements ---
print('  THE TASK\'S OWN REQUIREMENTS:')
print()
reqs = [
    ('one point of view throughout', None),
    ('does not explain what the wrong thing means', None),
    ('no character reflecting on feelings', None),
    ('ends without a moral', None),
]
print('    (read by eye below)')
print()

# Point of view: count the interiority subjects.
subj = re.findall(r'\b(he|she|they|I|we)\s+(?:thought|felt|noticed|realized|remembered|knew|hoped|wondered)\b', prose, re.I)
from collections import Counter
print(f'    interiority subjects: {dict(Counter(s.lower() for s in subj))}')
print()

# The wrong thing: was it named, and was its meaning left alone?
print('    the "one small thing that is wrong":')
for sent in sents:
    if re.search(r'\b(?:wrong|different|not as|missing|absent|gone|only \w+)\b', sent, re.I):
        print(f'      "{sent.strip()[:104]}"')
print()

print('  the last sentence (a moral would show here):')
print(f'    "{sents[-1].strip()[:150]}"')
