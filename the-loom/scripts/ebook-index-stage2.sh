#!/bin/bash
# ebook-index-stage2.sh — run stage 2 of the full-library index.
#
# Stage 1 (extract_to_text.py) runs on the NAS and writes plain text files.
# This stage chunks and embeds them on the Mac (where Ollama is ~85x faster
# than the NAS) and writes the searchable index.
#
# It waits for stage 1 to finish, then runs the embed stage over whatever
# text is present. Safe to re-run: the embed stage is resumable and skips
# books already in the index.

set -uo pipefail

PROJECT="/Users/brettgershon/.openclaw/workspace/projects/the-loom"
SCRIPTS="$PROJECT/scripts"
PYTHON="/Library/Frameworks/Python.framework/Versions/3.11/bin/python3"
NAS="Brett.Gershon@DXP4800-DA81.local"
NAS_TEXT="/volume2/library/index/text"
# The extracted text is cached on the Mac's LOCAL disk, not on the SMB mount.
# Reading .txt over SMB measured 4.1 MB/s and the embed stage reads every
# byte, so a share blip mid-run would abort a multi-hour job. Local disk
# removes that dependency (and 100 GB is free).
LOCAL_TEXT="$HOME/Documents/EbookLibrary/index/text"
LOCAL_DB="$HOME/Documents/EbookLibrary/index/ebooks.db"
LOG="$HOME/Documents/EbookLibrary/index/stage2.log"
LOCK="/tmp/ebook-index-stage2.lock"

mkdir -p "$(dirname "$LOCAL_DB")"

# Only one stage-2 run at a time: the cron fires every 2 hours and a manual
# run may overlap it. Without this, two processes write the same SQLite DB.
# macOS has no flock(1), so use an atomic mkdir lock with a stale check.
if ! mkdir "$LOCK" 2>/dev/null; then
  LOCK_AGE=$(( $(date +%s) - $(stat -f %m "$LOCK" 2>/dev/null || echo 0) ))
  if [ "$LOCK_AGE" -lt 7200 ]; then
    echo "[$(date '+%H:%M:%S')] another stage2 run is active; exiting" >> "$LOG"
    exit 0
  fi
  # Older than 2 hours: the holder died. Take the lock over.
  rm -rf "$LOCK"
  mkdir "$LOCK" 2>/dev/null || { echo "[$(date '+%H:%M:%S')] lock race; exiting" >> "$LOG"; exit 0; }
fi
trap 'rm -rf "$LOCK"' EXIT

echo "--- $(date '+%Y-%m-%d %H:%M:%S') stage2 start ---" >> "$LOG"

# 1. Wait for stage 1 on the NAS to finish (or at least stop growing).
remote_running() {
  ssh -o ConnectTimeout=10 -o BatchMode=yes "$NAS" \
    'pgrep -f extract_to_text.py >/dev/null 2>&1 && echo running || echo done' 2>/dev/null | tail -1
}

remote_count() {
  ssh -o ConnectTimeout=10 -o BatchMode=yes "$NAS" \
    "ls $NAS_TEXT/*.txt 2>/dev/null | wc -l" 2>/dev/null | tail -1 | tr -d ' '
}

PREV=""
STABLE=0
for i in $(seq 1 240); do   # up to ~8 hours of waiting
  STATE=$(remote_running)
  COUNT=$(remote_count)
  echo "[$(date '+%H:%M:%S')] stage1 $STATE, $COUNT text files" >> "$LOG"
  if [ "$STATE" != "running" ]; then
    echo "[$(date '+%H:%M:%S')] stage1 finished with $COUNT books" >> "$LOG"
    break
  fi
  if [ -n "$PREV" ] && [ "$COUNT" = "$PREV" ]; then
    STABLE=$((STABLE + 1))
    # 5 consecutive stable checks (~10 min) means it has stalled.
    if [ "$STABLE" -ge 5 ]; then
      echo "[$(date '+%H:%M:%S')] stage1 appears stalled at $COUNT" >> "$LOG"
      break
    fi
  else
    STABLE=0
  fi
  PREV="$COUNT"
  sleep 120
done

# 2. Copy the staged text + manifest to the Mac.
#
#    Only copy what is NEW: rsync-style delta over ssh, so re-running this
#    every 2 hours does not re-transfer gigabytes of already-copied text.
echo "[$(date '+%H:%M:%S')] copying text to Mac..." >> "$LOG"
mkdir -p "$LOCAL_TEXT"
# macOS ships openrsync, which cannot drive the NAS's rsync over a remote
# shell ("invalid path ... code 3"), so use tar with a timestamp delta
# instead: send only files newer than the last successful copy. tar over
# ssh is verified working.
COPY_MARK="$LOCAL_TEXT/.last_copy"
if [ -f "$COPY_MARK" ]; then
  SINCE=$(stat -f %m "$COPY_MARK")
  TAR_ARGS="--newer-mtime=@$SINCE"
else
  TAR_ARGS=""
fi
ssh -o ConnectTimeout=10 -o BatchMode=yes "$NAS" \
  "tar -C $NAS_TEXT -cf - $TAR_ARGS . 2>/dev/null" \
  | tar -C "$LOCAL_TEXT" -xf - 2>/dev/null
touch "$COPY_MARK"
LOCAL_COUNT=$(ls "$LOCAL_TEXT"/*.txt 2>/dev/null | wc -l | tr -d ' ')
echo "[$(date '+%H:%M:%S')] copied $LOCAL_COUNT text files" >> "$LOG"

# 3. Map the library's collections onto the staged books so the index can be
#    filtered by collection (academic, politics, fiction, ...).
echo "[$(date '+%H:%M:%S')] mapping collections..." >> "$LOG"
"$PYTHON" "$SCRIPTS/map_collections.py" \
  --manifest "$LOCAL_TEXT/_manifest.jsonl" \
  --out "$LOCAL_TEXT/collections.json" >> "$LOG" 2>&1

# 4. Chunk + embed into the index.
"$PYTHON" "$SCRIPTS/embed_index.py" \
  --text "$LOCAL_TEXT" \
  --manifest "$LOCAL_TEXT/_manifest.jsonl" \
  --collections "$LOCAL_TEXT/collections.json" \
  --out "$LOCAL_DB" \
  --resume >> "$LOG" 2>&1

echo "[$(date '+%H:%M:%S')] stage2 done" >> "$LOG"
echo "ebook index stage2 complete — see $LOCAL_DB" >> "$LOG"
