"""Sanity checks for the lenient JSON parse the router fix will use.

The helper returns None on failure rather than raising, so the checks
are about what it ACCEPTS. It must accept exactly what the strict
parser accepts, plus the case the strict parser misses (raw control
characters inside strings) -- and nothing else.

In particular it must NOT accept a JSON array or a bare scalar, because
the router's parseSingleCall expects an object with a "name".
"""


import json
import re
import sqlite3


def lenient_json(s):
    out = []
    in_str = False
    esc = False
    for ch in s:
        if in_str:
            if esc:
                out.append(ch)
                esc = False
                continue
            if ch == '\\':
                out.append(ch)
                esc = True
                continue
            if ch == '"':
                out.append(ch)
                in_str = False
                continue
            if ord(ch) < 0x20:
                out.append('\\u%04x' % ord(ch))
                continue
            out.append(ch)
            continue
        if ch == '"':
            in_str = True
        out.append(ch)
    return json.loads(''.join(out))


def lenient_call(s):
    try:
        o = lenient_json(s.strip())
        if not isinstance(o, dict):
            return None
        n = o.get('name') or (o.get('function') or {}).get('name')
        if not isinstance(n, str) or not n:
            return None
        return n, (o.get('arguments') or o.get('parameters') or {})
    except Exception:
        return None


CASES = [
    ('valid JSON', '{"name":"write","arguments":{"path":"/tmp/x","content":"a\\nb"}}', True),
    ('non-JSON', 'not json at all', False),
    ('truncated JSON', '{"name":"write","arguments":{"c":"unterminated', False),
    ('empty string', '', False),
    ('JSON array', '[1,2,3]', False),
    ('bare scalar', '42', False),
    ('no name field', '{"arguments":{"path":"/tmp/x"}}', False),
    ('RAW NEWLINE in a string', '{"name":"write","arguments":{"path":"/tmp/x","content":"line1\nline2"}}', True),
    ('RAW TAB in a string', '{"name":"write","arguments":{"content":"a\tb"}}', True),
]

print('  the lenient parse accepts:')
bad = 0
for label, text, should_accept in CASES:
    got = lenient_call(text)
    accepted = got is not None
    ok = accepted == should_accept
    if not ok:
        bad += 1
    print(f'    [{"ok  " if ok else "FAIL"}] {label:<26} {"accepts" if accepted else "rejects"}')

print()
print(f'  failures: {bad}')

# And the round trip: the recovered content must be byte-identical to
# what the model wrote.
DB = '/Users/brettgershon/.openclaw/agents/creative-prose-specialist/agent/openclaw-agent.sqlite'
con = sqlite3.connect(f'file:{DB}?mode=ro', uri=True)
cur = con.cursor()
rows = list(cur.execute("select message_id, role, text from session_transcript_fts order by timestamp"))
assistant = [t for mid, role, t in rows if role == 'assistant'][0]

got = lenient_call(assistant.strip())
print()
if got:
    name, args = got
    content = args.get('content', '')
    # The raw content in the stored text, between the quotes.
    m = re.search(r'"content":\s*"(.*)"\s*\}\s*\}\s*$', assistant.strip(), re.S)
    raw = m.group(1) if m else None
    print(f'  round trip: tool={name}  path={args.get("path")}')
    print(f'    recovered content: {len(content)} chars, {len(content.split())} words')
    if raw is not None:
        # Strip the escapes the model wrote literally.
        expected = raw.replace('\\n', '\n').replace('\\t', '\t').replace('\\"', '"')
        print(f'    matches the model\'s raw content: {content == expected}')
        if content != expected:
            # Find the first difference.
            for i, (a, b) in enumerate(zip(content, expected)):
                if a != b:
                    print(f'      first difference at {i}: recovered={a!r} expected={b!r}')
                    break
            print(f'      lengths: {len(content)} vs {len(expected)}')
print()
print(f'  total failures: {bad}')
