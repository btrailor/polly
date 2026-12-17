#!/usr/bin/env bash
# install_knowledge_collection.sh — build the full-library collection and
# register it with the Knowledge API.
#
# The Knowledge API discovers a collection by finding `<name>.db` AND
# `<name>.faiss` in `~/.openclaw/skills/knowledge/`, and resolves result
# paths against the vault root registered for that name in collections.json.
#
# Stage 1 (extract_to_text.py) runs on the NAS; stage 2
# (build_knowledge_index.py) runs on the Mac with bge-large-en, the same
# model the API embeds queries with.
#
# Usage:
#   ./install_knowledge_collection.sh            # build + install
#   ./install_knowledge_collection.sh --status   # report only

set -uo pipefail

PROJECT="/Users/brettgershon/.openclaw/workspace/projects/the-loom"
SCRIPTS="$PROJECT/scripts"
PYTHON="/Library/Frameworks/Python.framework/Versions/3.11/bin/python3"
KNOWLEDGE="$HOME/.openclaw/skills/knowledge"
COLLECTION="library_all"
LOCAL_TEXT="$HOME/Documents/EbookLibrary/index/text"
NAS="Brett.Gershon@DXP4800-DA81.local"
NAS_TEXT="/volume2/library/index/text"

STATUS_ONLY=0
[[ "${1:-}" == "--status" ]] && STATUS_ONLY=1

say() { printf '%s\n' "$*"; }

# ── status ───────────────────────────────────────────────────────────────────
if [[ $STATUS_ONLY -eq 1 ]]; then
  say "  collection db : $KNOWLEDGE/$COLLECTION.db"
  [[ -f "$KNOWLEDGE/$COLLECTION.db" ]] && say "    present" || say "    missing"
  say "  collection faiss: $KNOWLEDGE/$COLLECTION.faiss"
  [[ -f "$KNOWLEDGE/$COLLECTION.faiss" ]] && say "    present" || say "    missing"
  say "  text dir     : $LOCAL_TEXT ($(ls "$LOCAL_TEXT"/*.txt 2>/dev/null | wc -l | tr -d ' ') files)"
  exit 0
fi

# ── 0. refresh the text + manifest from the NAS ─────────────────────────────
say "▸ Syncing extracted text from the NAS"
mkdir -p "$LOCAL_TEXT"
COPY_MARK="$LOCAL_TEXT/.last_copy"
if [[ -f "$COPY_MARK" ]]; then
  SINCE=$(stat -f %m "$COPY_MARK")
  TAR_ARGS="--newer-mtime=@$SINCE"
else
  TAR_ARGS=""
fi
ssh -o ConnectTimeout=10 -o BatchMode=yes "$NAS" \
  "tar -C $NAS_TEXT -cf - $TAR_ARGS . 2>/dev/null" | tar -C "$LOCAL_TEXT" -xf - 2>/dev/null
# The manifest is authoritative and is always sent in full.
ssh -o ConnectTimeout=10 -o BatchMode=yes "$NAS" \
  "cat $NAS_TEXT/_manifest.jsonl" > "$LOCAL_TEXT/_manifest.jsonl" 2>/dev/null
touch "$COPY_MARK"
TXT=$(ls "$LOCAL_TEXT"/*.txt 2>/dev/null | wc -l | tr -d ' ')
MAN=$(wc -l < "$LOCAL_TEXT/_manifest.jsonl" 2>/dev/null | tr -d ' ')
say "  $TXT text files, $MAN manifest records"

# ── 1. build the collection ─────────────────────────────────────────────────
say ""
say "▸ Building the collection (bge-large-en; this takes hours for the full library)"
# Hold the Mac awake: a long build that crosses a sleep cycle would be
# suspended mid-run.
CAFF=""; command -v caffeinate >/dev/null 2>&1 && CAFF="caffeinate -dimsu"
# The embedding model is cached locally; HF Hub is unreachable behind a
# proxy that returns 407, so force offline mode.
export HF_HUB_OFFLINE=1
export TRANSFORMERS_OFFLINE=1
$CAFF "$PYTHON" "$SCRIPTS/build_knowledge_index.py" \
  --text "$LOCAL_TEXT" \
  --manifest "$LOCAL_TEXT/_manifest.jsonl" \
  --collections "$LOCAL_TEXT/collections.json" \
  --out "$KNOWLEDGE/$COLLECTION" \
  --resume

# ── 2. register the vault root so result paths resolve ──────────────────────
say ""
say "▸ Registering the collection root in collections.json"
"$PYTHON" - "$KNOWLEDGE" "$COLLECTION" "$LOCAL_TEXT" <<'PY'
import json, sys
from pathlib import Path
knowledge, collection, root = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
manifest = knowledge / "collections.json"
data = json.loads(manifest.read_text(encoding="utf-8")) if manifest.exists() else {"collections": {}}
data.setdefault("collections", {})[collection] = [root]
notes = data.setdefault("notes", {})
notes[collection] = f"{root} (extracted text; rel_path = <book_id>.txt)"
manifest.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
print(f"  {collection} root -> {root}")
PY

# ── 3. restart the API so it picks up the new collection ─────────────────────
say ""
say "▸ Restarting the Knowledge API"
launchctl kickstart -k "gui/$(id -u)/com.polly.knowledge-skill" 2>/dev/null
sleep 20
curl -s -m 15 http://127.0.0.1:4201/health 2>/dev/null | "$PYTHON" -c "
import sys, json
try:
    d = json.load(sys.stdin)
    for c in d.get('collections', []):
        mark = 'ready' if c['ready'] else 'lazy'
        print(f\"    {c['collection']:20} {mark}\")
except Exception as e:
    print('    (API not responding yet)')
"

say ""
say "Done. The collection is served at http://127.0.0.1:4201/search"
say "  {\"collection\": \"$COLLECTION\", \"query\": \"...\"}"
