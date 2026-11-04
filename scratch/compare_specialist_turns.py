"""Did the self-check hook fire, and did it change the output?

The third assistant message (3146 chars) came after the plugin was
enabled. Two things to establish:

  1. Does the new output pass the checks the old one failed?
  2. Is there evidence in the transcript that a REVISION happened -- a
     revision-instruction message between the two assistant messages?

The plugin returns `{ action: "revise", reason }`, which makes the
harness run the model again with the reason attached. So a revision
should show as an extra message in the transcript, and the final prose
should differ from the first draft.

Also: the outputs differ, but the model is seeded from the same input,
so a different output alone does NOT prove a revision happened. The
transcript shape is the evidence.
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
rows = list(cur.execute(
    'select message_id, role, text from session_transcript_fts order by timestamp'))

print('  THE TRANSCRIPT SHAPE:')
print()
for mid, role, t in rows:
    body = (t or '')
    kind = 'tool-call blob' if body.strip().startswith('{"name"') else 'prose'
    print(f'    {role:<9} {len(body):>5} chars  {kind}')
print()

assistants = [t for _, role, t in rows if role == 'assistant']
print(f'  assistant messages: {len(assistants)}')
print()

# Does each output pass the checks?
for i, prose in enumerate(assistants, 1):
    if prose.strip().startswith('{"name"'):
        print(f'  output {i}: a tool-call blob, skipped')
        continue
    tmp = Path(f'/tmp/_turn{i}.txt')
    tmp.write_text(prose)
    out = subprocess.run(
        ['node', str(SYN / 'scripts' / 'ab_check_runner.js'),
         '--pack', str(PACK), '--input', str(tmp), '--json'],
        capture_output=True, text=True, timeout=180)
    v = json.loads(out.stdout).get('violations', [])
    words = len(prose.split())
    print(f'  output {i}: {words} words, {len(v)} violation(s)')
    for x in v:
        print(f"      {x.get('ruleId', '?'):<44} {x.get('evidence', '')[:36]}")
print()

# The specific sentences that failed in output 2.
print('  THE SENTENCES THAT FAILED BEFORE:')
for sent in re.split(r'(?<=[.!?])\s+', assistants[1]):
    if re.search(r'a subtle disruption|a sign that|remained on her mind', sent, re.I):
        print(f'    "{sent.strip()[:104]}"')
print()
print('  AND THEIR COUNTERPARTS IN THE LATEST OUTPUT:')
for sent in re.split(r'(?<=[.!?])\s+', assistants[-1]):
    if re.search(r'shard|mark|notch|detail|disruption|sign', sent, re.I):
        print(f'    "{sent.strip()[:104]}"')
print()

print('  => a revision would show as an extra message in the transcript')
print('     and a final output that passes the checks the first one failed.')
