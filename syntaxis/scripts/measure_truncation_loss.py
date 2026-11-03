"""What did the truncation cost?

At num_ctx=8192 the prompt was counted as exactly 8192 tokens; the full
pack needs 9220. So 1028 tokens of the pack's OPENING were dropped --
and ollama truncates from the FRONT, which is where the pack's first
pattern file sits.

Which file, and which rules, were lost? The pack injects its entries in
order. If the front is cut, the first pattern file's guidance is gone
entirely -- and with it, whatever DO NOT rules it carries.
"""
import json
import subprocess
from pathlib import Path

SYN = Path('/Users/brettgershon/.openclaw/workspace/projects/syntaxis')
PACK = SYN / 'packs' / 'creative-prose'

out = subprocess.run(
    ['node', '-e',
     "const {SyntaxisRuntime}=require(process.argv[1]);"
     "process.stdout.write(new SyntaxisRuntime(process.argv[2]).load().inject());",
     str(SYN / 'runtime' / 'js' / 'syntaxis-runtime'), str(PACK)],
    capture_output=True, text=True, timeout=120)
injected = out.stdout

TOTAL_TOKENS = 9220
CTX_OLD = 8192
LOST_TOKENS = TOTAL_TOKENS - CTX_OLD
LOST_CHARS = LOST_TOKENS * 4  # ~4 chars/token

print(f'  full pack: {len(injected)} chars, {TOTAL_TOKENS} tokens')
print(f'  old context: {CTX_OLD} tokens')
print(f'  LOST: {LOST_TOKENS} tokens ≈ {LOST_CHARS} chars from the FRONT')
print()

# Find the character offset that corresponds to the cut.
cut_char = len(injected) - LOST_CHARS
truncated = injected[:cut_char]

print(f'  the cut lands at char ~{cut_char} of {len(injected)}')
print()

# Which entry does the cut fall in?
entries = json.loads((PACK / 'pack.json').read_text())['entries']
# Reconstruct the injection order by searching for each entry's body.
names = []
for e in entries:
    body = e.get('body', '')
    if not body:
        continue
    idx = injected.find(body[:80])
    names.append((idx, e.get('name') or e.get('id'), len(body)))

print('  pack entry order (by position in the injected text):')
for idx, name, blen in sorted(names):
    inside = idx < cut_char
    print(f'    {"KEPT   " if inside else "DROPPED"} {name:<28} starts at char {idx}')
print()

# Which DO NOT rules were lost?
rules = json.loads((PACK / 'rules.json').read_text())['rules']
lost, kept = [], []
for r in rules:
    (kept if r['text'][:60] in injected[:cut_char] else lost).append(r)

print(f'  DO NOT rules fully kept:   {len(kept)}')
print(f'  DO NOT rules fully DROPPED: {len(lost)}')
print()
if lost:
    print('  rules that were NOT in the context the model saw:')
    for r in lost:
        print(f'    {r["id"]:<32} {r["text"][:66]}')
print()
print(f'  the model was reading a pack missing {len(lost)} of its {len(rules)} rules.')
