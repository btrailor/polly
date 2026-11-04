"""Read the specialist's stored messages from the FTS index.

sessions_history was truncated (contentTruncated: true), so whether the
specialist EVER delivered prose in a reply is still open. The FTS index
holds the transcript text and is the authoritative record.

The question matters: if the last message is a TEXT block containing a
JSON string that LOOKS like a tool call, then the model emitted a tool
call AS PROSE -- the runtime never saw a tool call, so nothing executed,
and the turn ended with no deliverable.

That is a different failure from "the model wrote the file and it went
somewhere else".
"""
import json
import sqlite3

DB = '/Users/brettgershon/.openclaw/agents/creative-prose-specialist/agent/openclaw-agent.sqlite'

con = sqlite3.connect(f'file:{DB}?mode=ro', uri=True)
cur = con.cursor()

rows = list(cur.execute(
    "select message_id, role, timestamp, text from session_transcript_fts order by timestamp"))

print(f'  stored messages: {len(rows)}')
print()
for mid, role, ts, text in rows:
    body = text or ''
    print(f'  --- {mid} [{role}] ---')
    print(f'    length: {len(body)} chars')
    # What does it start with?
    print(f'    starts: {body[:200]!r}')
    # Does it look like a tool call emitted as text?
    stripped = body.strip()
    looks_like_tool_call = stripped.startswith('{"name"') or stripped.startswith('{"tool')
    print(f'    looks like a tool call emitted as text: {looks_like_tool_call}')
    if looks_like_tool_call:
        try:
            obj = json.loads(stripped)
            print(f'    parsed tool name: {obj.get("name")}')
            args = obj.get('arguments', {})
            print(f'    target path: {args.get("path")}')
            content = args.get('content', '')
            print(f'    content words: {len(content.split())}')
            print(f'    content chars: {len(content)}')
        except Exception as e:
            print(f'    (not valid JSON: {e})')
    print()
