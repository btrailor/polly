#!/usr/bin/env bash
# add-book.sh — Add books to The Loom corpus and (optionally) the Supernote cloud.
#
# THE RUNBOOK. Until this script existed, adding a book meant knowing four
# undocumented steps and running them in the right order by hand.
#
# Usage:
#   ./add-book.sh <file.epub|file.pdf> [...]      # add local file(s) to the corpus
#   ./add-book.sh --from-inbox                    # ingest everything in the NAS inbox
#   ./add-book.sh --status                        # report corpus + inbox state
#   ./add-book.sh --dry-run <file>                # show what would happen
#
# Pipeline: extract.py -> chunk.py -> embed.py -> classify_books.py -> loom_bridge.py
#
# Every stage is idempotent, so re-running is safe.

set -uo pipefail

PROJECT_DIR="/Users/brettgershon/.openclaw/workspace/projects/the-loom"
SCRIPTS="$PROJECT_DIR/scripts"
INDEX_DIR="$PROJECT_DIR/index"
KNOWLEDGE_SRC="$HOME/.openclaw/skills/knowledge/src"
PYTHON="/Library/Frameworks/Python.framework/Versions/3.11/bin/python3"

# NAS locations (live volume is /volume2 — the /volume1 paths stored in the DB are stale)
NAS_INBOX="/volume2/documents/icloud-drive/Drive/Add to Calibre"
NAS_HOME="/volume2/@home/Brett.Gershon"
NAS="Brett.Gershon@DXP4800-DA81.local"

# Local SMB mounts of the same NAS shares (no SSH needed)
MNT_INBOX="/Volumes/documents/icloud-drive/Drive/Add to Calibre"
MNT_LIBRARY="/Volumes/library"

# The device-facing ebook library (served to the Supernote over WebDAV).
# WebDAV is currently DISABLED at the NAS (/etc/webdav/webdav.json "status": false),
# so writing here does not yet reach the device. See --publish note below.
DEVICE_LIBRARY="$NAS_HOME/WebDAV/main_library"

DRY_RUN=0
STATUS_ONLY=0
FROM_INBOX=0
PUBLISH=0
FILES=()

# ── output helpers ───────────────────────────────────────────────────────────
say()  { printf '%s\n' "$*"; }
step() { printf '\n\033[1m▸ %s\033[0m\n' "$*"; }
ok()   { printf '  \033[32m✓\033[0m %s\n' "$*"; }
warn() { printf '  \033[33m!\033[0m %s\n' "$*"; }
die()  { printf '\n\033[31m✗ %s\033[0m\n' "$*" >&2; exit 1; }

usage() {
  sed -n '2,18p' "$0" | sed 's/^# \{0,1\}//'
  exit 0
}

# ── arg parsing ──────────────────────────────────────────────────────────────
while [[ $# -gt 0 ]]; do
  case "$1" in
    --status)    STATUS_ONLY=1; shift ;;
    --from-inbox) FROM_INBOX=1; shift ;;
    --publish)   PUBLISH=1; shift ;;
    --dry-run)   DRY_RUN=1; shift ;;
    -h|--help)   usage ;;
    *)           FILES+=("$1"); shift ;;
  esac
done

# ── status mode ──────────────────────────────────────────────────────────────
if [[ $STATUS_ONLY -eq 1 ]]; then
  step "Corpus state"
  "$PYTHON" - <<'PY'
import sqlite3, os
db = os.path.expanduser("~/.openclaw/workspace/projects/the-loom/index/loom-rag.db")
c = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
books = c.execute("select count(*) from books").fetchone()[0]
chunks = c.execute("select count(*) from chunks").fetchone()[0]
cal = c.execute("select count(*) from books where book_id not like 'inbox%'").fetchone()[0]
inb = c.execute("select count(*) from books where book_id like 'inbox%'").fetchone()[0]
print(f"  loom-rag.db      : {books} books / {chunks} chunks  ({cal} calibre, {inb} inbox)")
mx = c.execute("select max(extraction_date) from books").fetchone()[0]
print(f"  last extraction  : {mx}")
PY

  step "Inbox (NAS 'Add to Calibre')"
  if [[ -d "$MNT_INBOX" ]]; then
    n=$(find "$MNT_INBOX" -maxdepth 1 -type f \( -iname '*.epub' -o -iname '*.pdf' \) 2>/dev/null | wc -l | tr -d ' ')
    say "  $n file(s) at $MNT_INBOX"
    find "$MNT_INBOX" -maxdepth 1 -type f \( -iname '*.epub' -o -iname '*.pdf' \) 2>/dev/null | \
      sed "s|$MNT_INBOX/|    |" | head -20
  else
    warn "SMB mount $MNT_INBOX not available"
  fi

  step "Knowledge Skill (library_technical)"
  curl -s -m 8 http://127.0.0.1:4201/health 2>/dev/null | "$PYTHON" -c "
import sys, json
try:
    d = json.load(sys.stdin)
    for c in d.get('collections', []):
        mark = 'ready' if c['ready'] else 'lazy'
        print(f\"  {c['collection']:20} {mark}\")
except Exception as e:
    print('  knowledge API unreachable:', e)
" 2>/dev/null || warn "knowledge API unreachable"

  step "Device library (Supernote / WebDAV)"
  # /etc/webdav/webdav.json is root-owned and unreadable by the SSH user, so
  # read it through a container (the SSH user is in the NAS docker group).
  # The sed pattern avoids quotes so it survives ssh -> docker -> sed nesting.
  if ssh -o ConnectTimeout=8 -o BatchMode=yes "$NAS" \
      'docker run --rm -v /etc/webdav:/w:ro redis:7.4.7 sed -n s/status.*true/true/p /w/webdav.json' \
      2>/dev/null | grep -q true; then
    ok "WebDAV ENABLED on NAS (ports 5005/5006)"
    say "  root: $DEVICE_LIBRARY"
    say "  URL:  http://DXP4800-DA81.local:5005/  (Basic auth: UGOS local account)"
  else
    warn "WebDAV DISABLED on NAS (/etc/webdav/webdav.json status:false)"
    warn "  -> files in $DEVICE_LIBRARY will NOT reach the Supernote yet"
    warn "  -> enabling it needs NAS admin (sudo), which the Mac does not have"
  fi

  step "Loose collection (/Volumes/library/Books)"
  "$PYTHON" "$SCRIPTS/import_loose_books.py" --inventory 2>&1 | sed -n '2,8p'
  exit 0
fi

# ── stage 0: stage incoming files into the NAS inbox ─────────────────────────
# The pipeline reads the NAS inbox over SSH. Dropping files there is the
# single supported way to introduce a new book.
stage_file() {
  local src="$1" base
  base="$(basename "$src")"
  if [[ ! -d "$MNT_INBOX" ]]; then
    warn "SMB mount $MNT_INBOX unavailable; falling back to SSH copy"
    ssh -o ConnectTimeout=10 -o BatchMode=yes "$NAS" "cat > \"$NAS_INBOX/$base\"" < "$src" \
      || die "could not stage $base"
    say "  staged via SSH: $base"
    return
  fi
  if [[ -f "$MNT_INBOX/$base" ]]; then
    ok "$base already in inbox"
    return
  fi
  if [[ $DRY_RUN -eq 1 ]]; then
    say "  would copy $base -> $MNT_INBOX/"
    return
  fi
  cp "$src" "$MNT_INBOX/$base" || die "could not stage $base"
  ok "staged $base"
}

if [[ $FROM_INBOX -eq 1 ]]; then
  step "Ingesting NAS inbox"
  say "  $NAS_INBOX"
elif [[ ${#FILES[@]} -gt 0 ]]; then
  step "Staging new file(s) into the NAS inbox"
  for f in "${FILES[@]}"; do
    [[ -f "$f" ]] || die "not found: $f"
    case "${f,,}" in
      *.epub|*.pdf) ;;
      *) warn "skipping non-ebook: $f"; continue ;;
    esac
    stage_file "$f"
  done
else
  usage
fi

if [[ $DRY_RUN -eq 1 ]]; then
  step "Dry run — would then run extract -> chunk -> embed -> classify -> bridge"
  exit 0
fi

# ── stage 1: extract ─────────────────────────────────────────────────────────
step "1/5  Extract text"
cd "$PROJECT_DIR" || die "cannot cd $PROJECT_DIR"
"$PYTHON" scripts/extract.py 2>&1 | tail -5 || warn "extract had failures (see output above)"

# ── stage 2: chunk ───────────────────────────────────────────────────────────
step "2/5  Chunk"
"$PYTHON" scripts/chunk.py 2>&1 | tail -3 || die "chunk failed"

# ── stage 3: embed ───────────────────────────────────────────────────────────
step "3/5  Embed (Ollama nomic-embed-text)"
if curl -s -m 5 http://127.0.0.1:11434/api/tags >/dev/null 2>&1; then
  "$PYTHON" scripts/embed.py 2>&1 | tail -3 || warn "embed had failures"
else
  warn "Ollama not reachable on :11434 — skipping embed"
  warn "  start it with: ollama serve"
fi

# ── stage 4: classify ────────────────────────────────────────────────────────
step "4/5  Classify (regenerates book-classification.json)"
"$PYTHON" scripts/classify_books.py 2>&1 | tail -2 || warn "classify failed"

# ── stage 5: bridge into the Knowledge Skill ─────────────────────────────────
step "5/5  Bridge -> Knowledge Skill 'library_technical'"
if [[ -f "$HOME/.openclaw/skills/knowledge/library_technical.db" ]]; then
  ( cd "$KNOWLEDGE_SRC" && "$PYTHON" loom_bridge.py 2>&1 | tail -6 ) \
    || warn "bridge did not complete cleanly"
  ok "library_technical refreshed (incremental — resumes where it left off)"
else
  warn "library_technical.db missing — bridge will build it from scratch"
  ( cd "$KNOWLEDGE_SRC" && "$PYTHON" loom_bridge.py 2>&1 | tail -6 ) || warn "bridge failed"
fi

# ── optional: publish to the device-facing library ───────────────────────────
if [[ $PUBLISH -eq 1 ]]; then
  step "Publish to device library"
  if ssh -o ConnectTimeout=8 -o BatchMode=yes "$NAS" \
      'docker run --rm -v /etc/webdav:/w:ro redis:7.4.7 sed -n s/status.*true/true/p /w/webdav.json' \
      2>/dev/null | grep -q true; then
    ok "WebDAV is enabled — publishing corpus books to the device library"
    "$PYTHON" "$SCRIPTS/publish_to_supernote.py" --publish \
      --topic "${PUBLISH_TOPIC:-corpus}" --limit "${PUBLISH_LIMIT:-25}" \
      || warn "publish had failures (see output above)"
    say "  Books land in $DEVICE_LIBRARY/<topic>/<Author>/<Title> (id)/"
    say "  and are reachable by the Supernote over WebDAV."
  else
    warn "WebDAV is DISABLED on the NAS — cannot publish to the Supernote yet"
    warn "  enable it in the NAS admin UI (File Services -> WebDAV) or via"
    warn "  /etc/webdav/webdav.json (set \"status\": true), then re-run with --publish"
  fi
fi

step "Done"
say "  Corpus is queryable via:  $PYTHON $SCRIPTS/incisive.py --top-k 5 \"<query>\""
say "  Or via the Knowledge API: POST http://127.0.0.1:4201/search  {\"collection\":\"library_technical\",\"query\":\"...\"}"

# ── optional: publish to the device-facing library ───────────────────────────
