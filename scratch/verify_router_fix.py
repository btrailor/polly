"""Verify the router fix end-to-end, against the DEPLOYED build.

The failure was: a model emits a tool call as TEXT, with raw newlines
inside the tool arguments. The router found the call and then could not
decode it, so the rewrite was silently skipped and the tool never ran.

This checks the DEPLOYED build -- dist/server.js, which is what launchd
actually runs -- not a copy in a test file. If the fix were only in src
and never built, this fails.

The deployed parser is extracted and run through node, on the REAL
content the specialist produced.
"""
import json
import re
import sqlite3
import subprocess
import tempfile
from pathlib import Path

DB = '/Users/brettgershon/.openclaw/agents/creative-prose-specialist/agent/openclaw-agent.sqlite'
DIST = '/Users/brettgershon/.openclaw/workspace/polly-router/dist/server.js'

con = sqlite3.connect(f'file:{DB}?mode=ro', uri=True)
cur = con.cursor()
rows = list(cur.execute("select message_id, role, text from session_transcript_fts order by timestamp"))
assistant = [t for mid, role, t in rows if role == 'assistant'][0]

print(f'  the specialist\'s tool call, as text: {len(assistant)} chars')
print(f'    raw newlines: {assistant.count(chr(10))}')
print()

dist = Path(DIST).read_text()
has_lenient = 'lenientJsonParse' in dist
print('  the DEPLOYED build (dist/server.js -- what launchd runs):')
print(f'    contains lenientJsonParse: {has_lenient}')
if not has_lenient:
    print('  => THE DEPLOYED BUILD DOES NOT HAVE THE FIX. Rebuild and restart.')
    raise SystemExit(1)

m = re.search(r'function lenientJsonParse\(s\)\s*\{.*?\n\}', dist, re.S)
if not m:
    print('  => could not extract lenientJsonParse from the deployed build.')
    raise SystemExit(1)

# Run the deployed function through node, on the real content.
js = f'''
{m.group(0)}

const content = {json.dumps(assistant)};
let parsed = null;
let err = null;
try {{
  parsed = lenientJsonParse(content.trim());
}} catch (e) {{
  err = e.message;
}}
if (err) {{
  console.log(JSON.stringify({{ error: err }}));
}} else {{
  const args = parsed.arguments || {{}};
  console.log(JSON.stringify({{
    name: parsed.name,
    path: args.path,
    contentChars: (args.content || '').length,
    contentWords: (args.content || '').split(/\\s+/).filter(Boolean).length,
    paragraphs: (args.content || '').split('\\n\\n').length,
    firstWords: (args.content || '').slice(0, 60),
  }}));
}}
'''

with tempfile.NamedTemporaryFile('w', suffix='.js', delete=False) as f:
    f.write(js)
    tmp = f.name

proc = subprocess.run(['node', tmp], capture_output=True, text=True, timeout=120)
Path(tmp).unlink(missing_ok=True)

if proc.returncode != 0:
    print(f'  node failed: {proc.stderr[:300]}')
    raise SystemExit(1)

out = json.loads(proc.stdout.strip().split('\n')[-1])

print()
if 'error' in out:
    print(f'  => the DEPLOYED parser FAILED on the real content: {out["error"]}')
    raise SystemExit(1)

print('  the DEPLOYED parser on the real content:')
print(f'    tool name:  {out["name"]}')
print(f'    path:       {out["path"]}')
print(f'    content:    {out["contentChars"]} chars, {out["contentWords"]} words, '
      f'{out["paragraphs"]} paragraphs')
print(f'    first words: {out["firstWords"]!r}')
print()

# Contrast with the strict parser.
try:
    json.loads(assistant.strip())
    print('  JSON.parse (strict): SUCCEEDS -- the strict parser would have been fine')
except Exception as e:
    print(f'  JSON.parse (strict): FAILS -- {e}')
    print('    -> this IS the bug: the router could not decode the call it had found.')
print()

if out['name'] == 'write' and out['contentWords'] > 300:
    print('  => THE FIX IS LIVE AND WORKS. The tool call the model asked for')
    print('     now survives the rewrite, so the runtime executes it.')
else:
    print('  => the fix did not recover the call as expected.')
    raise SystemExit(1)
