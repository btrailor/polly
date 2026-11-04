"""Confirm the EXACT hole in the router's text-tool-call reformat,
and that the fix recovers the call.

THE HOLE

polly-router/src/server.ts rewrites a tool call the model emitted AS
TEXT into structured tool_calls, because qwen-coder-32b (and other
local models) do that. It tries four formats, and every one of them
ends in `parseSingleCall`, which does `JSON.parse`.

JSON forbids raw control characters inside string literals. The
specialist's tool arguments carry the PROSE it was writing --
multi-paragraph, so 14 raw newlines. JSON.parse throws at char 485,
every format returns null, and the rewrite is SILENTLY SKIPPED.

The model DID ask for the write. The router found it. And then it could
not decode it, so nothing ran and the turn ended with no deliverable.

THE FIX

Parse leniently: escape control characters that appear inside string
literals, then hand valid JSON to the real parser. The newlines are
meaningful content, so they are escaped rather than dropped.
"""
import json
import re
import sqlite3

DB = '/Users/brettgershon/.openclaw/agents/creative-prose-specialist/agent/openclaw-agent.sqlite'

con = sqlite3.connect(f'file:{DB}?mode=ro', uri=True)
cur = con.cursor()
rows = list(cur.execute("select message_id, role, text from session_transcript_fts order by timestamp"))
assistant = [t for mid, role, t in rows if role == 'assistant'][0]
trimmed = assistant.strip()


def parse_single_call(s):
    """The router's parseSingleCall, verbatim in behaviour."""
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


def lenient_json(s):
    """Parse JSON, tolerating raw control characters inside strings."""
    out = []
    in_string = False
    escaped = False
    for ch in s:
        if in_string:
            if escaped:
                out.append(ch)
                escaped = False
                continue
            if ch == '\\':
                out.append(ch)
                escaped = True
                continue
            if ch == '"':
                out.append(ch)
                in_string = False
                continue
            if ord(ch) < 0x20:
                out.append('\\u%04x' % ord(ch))
                continue
            out.append(ch)
            continue
        if ch == '"':
            in_string = True
        out.append(ch)
    return json.loads(''.join(out))


def lenient_parse_single_call(s):
    try:
        obj = lenient_json(s.strip())
        name = obj.get('name') or (obj.get('function') or {}).get('name')
        if not isinstance(name, str) or not name:
            return None
        args = (obj.get('arguments') or obj.get('parameters')
                or (obj.get('function') or {}).get('arguments') or {})
        return name, args
    except Exception:
        return None


print('  THE ROUTER, AS IT STANDS:')
single = parse_single_call(trimmed)
print(f'    format 1 (standard JSON):        {single is not None}')
if not single:
    bare = re.match(r'^(\w+)\s+(\{[\sArts]*\})$', trimmed) or re.match(r'^(\w+)\s+(\{[\s\S]*\})$', trimmed)
    print(f'    format 2 (bare "tool {{...}}"):  {bool(bare)}')
    if not single:
        m = re.search(r'\{\s*"name"\s*:\s*"(\w+)"[\s\S]*\}(?=[^\}]*$)', trimmed)
        print(f'    format 3 (prose + JSON at end): {bool(m)}   <- the REGEX matches')
        if m:
            single = parse_single_call(m.group(0))
            print(f'      -> parseSingleCall on that substring: '
                  f'{"PARSED" if single else "None -- the SAME strict JSON.parse fails"}')
print(f'    RESULT: {"tool call recovered" if single else "SILENTLY SKIPPED -- nothing executes"}')
print()

print('  WITH THE FIX:')
fixed = lenient_parse_single_call(trimmed)
if fixed:
    name, args = fixed
    print(f'    tool name:  {name}')
    if isinstance(args, str):
        print(f'    arguments: a STRING ({len(args)} chars) -- would need a second parse')
    else:
        content = args.get('content', '')
        print(f'    argument keys: {list(args.keys())}')
        print(f'    path:   {args.get("path")}')
        print(f'    content: {len(content)} chars, {len(content.split())} words, '
              f'{content.count(chr(10) * 2) + 1} paragraphs')
        print()
        print('    => the write would have run, and the prose would be intact.')
else:
    print('    STILL FAILS')
print()

print('  SANITY: the fix must not change anything that already parses')
good = '{"name": "write", "arguments": {"path": "/tmp/x", "content": "a\\nb"}}'
n, a = lenient_parse_single_call(good)
print(f'    valid JSON still parses: {n} -> {a}')
try:
    lenient_parse_single_call('not json at all')
    print('    non-JSON: PARSED (unexpected)')
except Exception:
    print('    non-JSON: still rejected (good)')
try:
    lenient_parse_single_call('{"name": "write", "arguments": {"c": "unterminated')
    print('    truncated JSON: PARSED (unexpected)')
except Exception:
    print('    truncated JSON: still rejected (good)')
