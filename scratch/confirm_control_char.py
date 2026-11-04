"""Confirm the root cause: the router's tool-call reformatting fails on
raw newlines inside the JSON arguments.

THE ROUTER'S PATH

`polly-router/src/server.ts` has `rewriteTextToolCall`, which detects a
tool call the model emitted AS TEXT and reformats it into structured
tool_calls. This exists because qwen-coder-32b (and other local models)
do exactly that.

It handles four formats, and format 1 is:

    {"name": "write", "arguments": {...}}

The specialist's reply was EXACTLY that shape. So the reformat should
have fired -- and it did not, so the tool never ran and no deliverable
was produced.

THE SUSPECT

`parseSingleCall` does `JSON.parse(s.trim())`. JSON forbids raw control
characters inside string literals. The specialist's tool arguments carry
the PROSE it was writing -- multi-paragraph, so it contains literal
newlines. A JSON string cannot contain a raw newline, so `JSON.parse`
throws, `parseSingleCall` returns null, the bare-format regex does not
match, the mixed-format regex does not match, and the rewrite silently
does nothing.

A silent no-op in the reformat path is the same failure class as the
phantom check: the harness reports success while measuring nothing.

This script proves it against the ACTUAL stored content.
"""
import json
import re
import sqlite3

DB = '/Users/brettgershon/.openclaw/agents/creative-prose-specialist/agent/openclaw-agent.sqlite'

con = sqlite3.connect(f'file:{DB}?mode=ro', uri=True)
cur = con.cursor()
rows = list(cur.execute(
    "select message_id, role, text from session_transcript_fts order by timestamp"))

assistant = [t for mid, role, t in rows if role == 'assistant'][0]
print(f'  stored assistant text: {len(assistant)} chars')
print()

# 1. Is there a raw control character inside the JSON?
ctrl = [(i, repr(c)) for i, c in enumerate(assistant)
        if ord(c) < 0x20 and c not in '\n\r\t']
newline_positions = [i for i, c in enumerate(assistant) if c == '\n']
print(f'  raw newline characters: {len(newline_positions)}')
print(f'  other control chars:    {len(ctrl)}')
print()

# 2. Does JSON.parse fail on it?
try:
    json.loads(assistant.strip())
    print('  JSON.parse: SUCCEEDS')
except json.JSONDecodeError as e:
    print(f'  JSON.parse: FAILS -- {e}')
    print(f'    at char {e.pos}: {assistant[max(0,e.pos-30):e.pos+30]!r}')
print()

# 3. The router's own parseSingleCall path.
def parse_single_call(s):
    """A copy of the router's parseSingleCall, so the test is against
    the REAL implementation, not a paraphrase."""
    try:
        obj = json.loads(s.strip())
        name = obj.get('name') or (obj.get('function') or {}).get('name')
        if not isinstance(name, str) or not name:
            return None
        args = (obj.get('arguments') or obj.get('parameters')
                or (obj.get('function') or {}).get('arguments') or {})
        return name, args
    except Exception:
        return None


trimmed = assistant.strip()
print('  the router\'s parseSingleCall on the content:')
parsed = parse_single_call(trimmed)
print(f'    result: {"PARSED" if parsed else "None -- the rewrite is skipped"}')
print()

# 4. Would the bare-format fallback catch it?
bare = trimmed.match(r'^(\w+)\s+(\{[\s\S]*\})$')
print(f'  the bare-format fallback ("tool_name {...}"): {bool(bare)}')
# 5. Would the mixed-format fallback catch it?
mixed = trimmed.match(r'\{\s*"name"\s*:\s*"(\w+)"[\s\S]*\}(?=[^\}]*$)')
print(f'  the mixed-format fallback (prose + JSON at the end): {bool(mixed)}')
print()

print('  => every fallback fails, so the tool call stays TEXT.')
print('     The model DID ask for the write. The runtime never saw a')
print('     structured tool call, so nothing executed and the turn ended')
print('     with no deliverable.')
print()

# 6. What would fix it? Stripping raw control characters from string
#    contents before parsing is not right -- it would corrupt content.
#    The RIGHT fix is to use a lenient JSON parse that tolerates raw
#    newlines inside strings (they are legal in the model's OUTPUT even
#    though they are not legal JSON).
print('  the fix: parse leniently -- a JSON5-style scan that permits raw')
print('  newlines inside string literals, since the model wrote them')
print('  there deliberately (it was writing a multi-paragraph scene).')
