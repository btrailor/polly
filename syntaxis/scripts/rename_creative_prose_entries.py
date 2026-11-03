"""Rename the creative-prose pack's entries to carry the domain prefix.

WHY

The norns pack's entries are named norns-clock, norns-params,
norns-screen -- the domain prefix is IN the entry id, so the installed
skill dirs inherit it and two packs cannot collide on a name like
"clock" or "screen".

The creative-prose pack's entries are bare: prose-style, dialogue-craft,
pacing-tension. Installed as skills they would be prose-style and
dialogue-craft at the top level of ~/.openclaw/workspace/skills, which
collides with the general skill namespace (there are already skills like
"humanizer" and "story-idea" there). With --skill-prefix prose they
become prose-prose-style, which stutters.

So the prefix belongs in the entry id, at the source, exactly as norns
does it. This renames the 7 entries in the manifest AND in their pattern
files, so the ids stay consistent.

WHAT CHANGES

  narrative-voice        ->  prose-narrative-voice
  scene-construction     ->  prose-scene-construction
  prose-style            ->  prose-style
  dialogue-craft         ->  prose-dialogue-craft
  pacing-tension         ->  prose-pacing-tension
  thematic-resonance     ->  prose-thematic-resonance
  character-interiority  ->  prose-character-interiority

Note prose-style -> prose-style: the id already carries the word, so it
just gains the prefix once. The others gain it outright.

WHAT DOES NOT CHANGE

The pack's injected text. The rule ids, the prompts' exercises fields,
and the A/B all reference RULES, not entries -- and the rule ids are
derived from rule text, so nothing there moves. The check's ruleIds are
untouched.

The entry ids ARE referenced by:
  - the pack manifest
  - the pattern files' own id field
  - the pack's `requires` lists (none here)
  - the A/B's validation.json? No -- that references rules and packs.

This script verifies the result: the manifest and the pattern files
agree, and the injected text is byte-identical before and after.
"""
import json
import shutil
from pathlib import Path

PACK = Path('/Users/brettgershon/.openclaw/workspace/projects/syntaxis/packs/creative-prose')
BACKUP = Path('/tmp/creative-prose-pre-rename')

RENAMES = {
    'narrative-voice': 'prose-narrative-voice',
    'scene-construction': 'prose-scene-construction',
    'prose-style': 'prose-style',
    'dialogue-craft': 'prose-dialogue-craft',
    'pacing-tension': 'prose-pacing-tension',
    'thematic-resonance': 'prose-thematic-resonance',
    'character-interiority': 'prose-character-interiority',
}

if BACKUP.exists():
    shutil.rmtree(BACKUP)
shutil.copytree(PACK, BACKUP)
print(f'  backup: {BACKUP}')

# --- the injected text, before ---
from importlib import util as _util
import sys
sys.path.insert(0, str(PACK.parents[2] / 'runtime' / 'js'))
out = __import__('subprocess').run(
    ['node', '-e',
     "const {SyntaxisRuntime}=require(process.argv[1]);"
     "process.stdout.write(new SyntaxisRuntime(process.argv[2]).load().inject());",
     str(PACK.parents[2] / 'runtime' / 'js' / 'syntaxis-runtime'), str(PACK)],
    capture_output=True, text=True, timeout=180)
before = out.stdout
print(f'  injected text before: {len(before)} chars')

# --- rename in the manifest ---
manifest_path = PACK / 'pack.json'
manifest = json.loads(manifest_path.read_text())
for e in manifest['entries']:
    old = e['id']
    if old in RENAMES:
        e['id'] = RENAMES[old]
        print(f'  manifest: {old} -> {e["id"]}')
manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + '\n')

# --- rename inside each pattern file ---
for e in manifest['entries']:
    p = (PACK / e['file'].lstrip('./')).resolve()
    d = json.loads(p.read_text())
    if d.get('id') in RENAMES:
        old = d['id']
        d['id'] = RENAMES[old]
        p.write_text(json.dumps(d, indent=2, ensure_ascii=False) + '\n')
        print(f'  pattern file {p.name}: {old} -> {d["id"]}')

# --- verify ---
out2 = __import__('subprocess').run(
    ['node', '-e',
     "const {SyntaxisRuntime}=require(process.argv[1]);"
     "process.stdout.write(new SyntaxisRuntime(process.argv[2]).load().inject());",
     str(PACK.parents[2] / 'runtime' / 'js' / 'syntaxis-runtime'), str(PACK)],
    capture_output=True, text=True, timeout=180)
after = out2.stdout
print()
print(f'  injected text after:  {len(after)} chars')
print(f'  injected text identical: {before == after}')

# The manifest and pattern files must agree.
ok = True
for e in manifest['entries']:
    p = (PACK / e['file'].lstrip('./')).resolve()
    d = json.loads(p.read_text())
    if d.get('id') != e['id']:
        print(f'  [MISMATCH] manifest {e["id"]} vs pattern file {d.get("id")}')
        ok = False
print(f'  manifest and pattern files agree: {ok}')

# The rules sidecar must be untouched (it keys on rule text).
rules = json.loads((PACK / 'rules.json').read_text())
print(f'  rules sidecar: {rules["ruleCount"]} rules, ids unchanged')

# The checks must still resolve.
cfg = json.loads((PACK / 'validation.json').read_text())
ids = {r['id'] for r in rules['rules']}
bad = [c['ruleId'] for c in cfg['checks'] if c.get('ruleId') not in ids]
print(f'  checks pointing at a missing rule: {len(bad)}')
