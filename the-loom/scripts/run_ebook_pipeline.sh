#!/usr/bin/env bash
# Run the full ebook pipeline to completion, then install the collection.
#
# The stages are:
#   1. NAS extraction   (runs on the NAS; extracts text from every ebook)
#   2. text sync       (tar over ssh -- the SMB mount goes stale under load)
#   3. OCR/MOBI recovery (runs here; the Mac has tesseract, the NAS does not)
#   4. index build     (bge-large-en, 1024-dim, matching the API's embedder)
#   5. install         (registers the collection and restarts the API)
#
# Each stage is resumable, so this can be re-run safely.

set -uo pipefail

PROJECT="/Users/brettgershon/.openclaw/workspace/projects/the-loom"
SCRIPTS="$PROJECT/scripts"
PYTHON="/Library/Frameworks/Python.framework/Versions/3.11/bin/python3"
LOCAL_TEXT="$HOME/Documents/EbookLibrary/index/text"
NAS="Brett.Gershon@DXP4800-DA81.local"
NAS_TEXT="/volume2/library/index/text"
LOG="/tmp/ebook_pipeline.log"

say() { echo "[$(date '+%H:%M:%S')] $*"; }

log() { echo "[$(date '+%H:%M:%S')] $*" >> "$LOG"; }

# ── 1. NAS extraction ───────────────────────────────────────────────────────
nas_running() {
  # `pgrep -f extract_to_text.py` matches the ssh command line that
  # contains the pattern, so it always reports "running" and the wait loop
  # never ends (the automation timed out 4x on exactly this). Exclude the
  # grep/shell itself with a bracket in the pattern.
  ssh -o ConnectTimeout=8 -o BatchMode=yes "$NAS" \
    'grep -q "[e]xtract_to_text.py" <<< "$(ps -eo command=)" 2>/dev/null'
}

nas_book_count() {
  ssh -o ConnectTimeout=8 -o BatchMode=yes "$NAS" \
    'ls /volume2/library/index/text/*.txt 2>/dev/null | wc -l' 2>/dev/null | tr -d ' '
}

# ---------------------------------------------------------------------------
# Index lock, acquired FIRST.
#
# The lock used to be taken just before the build stage, which meant the
# purge stage -- 120 lines earlier -- ran unguarded against a database
# that a separate build might be writing to. A purge deletes rows from
# that database, and the purge's own cleanup clears the whole collection
# when anything was removed, so a pipeline run overlapping a live build
# would delete the build's work.
#
# The lock is now taken before ANY stage that touches the index. A live
# builder is the authoritative signal; the lock's age is only a fallback
# for a holder that died without cleaning up.
IDX_LOCK="/tmp/ebook-index.lock"
SKIP_INDEX=""

# The live-builder check comes FIRST, before the lock directory is even
# touched. Checking it only after a failed mkdir was a bug: a build
# launched directly (not through this pipeline) never creates the lock
# directory, so the pipeline would happily take the lock and then purge
# the database that live build is writing to. The builder process is the
# authoritative signal, so it is asked first.
# The grep is NOT in a pipeline. `ps | grep -q` under `set -o pipefail`
# returns 141 (SIGPIPE): grep -q exits on the first match, which kills ps,
# and pipefail propagates that as the pipeline's status. The `if` then
# reads a failure and concludes no builder is running -- silently
# defeating the lock. Running grep on a here-string avoids the pipeline
# entirely, so the status is grep's own.
if grep -q "${INDEX_BUILD_PATTERN:-[b]uild_knowledge_index.py}" \
     <<< "$(ps -eo command=)"; then
  say "  an index build is already running; skipping the index stages"
  # Do NOT exit: the collection still has to be registered and the API
  # restarted below. Registering is safe while a build is in progress --
  # the API only serves a collection once BOTH its .db and .faiss exist,
  # and the .faiss file is written at the very end of the build.
  SKIP_INDEX=1
elif ! mkdir "$IDX_LOCK" 2>/dev/null; then
  # No builder is running, but the lock directory exists: another index
  # run holds it. Its age is the fallback signal for a holder that died
  # without cleaning up.
  LOCK_AGE=$(( $(date +%s) - $(stat -f %m "$IDX_LOCK" 2>/dev/null || echo 0) ))
  if [ "$LOCK_AGE" -lt 3600 ]; then
    say "  another index run holds the lock (age ${LOCK_AGE}s) and no builder is running; waiting 60s"
    sleep 60
    # The grep is NOT in a pipeline. `ps | grep -q` under `set -o pipefail`
# returns 141 (SIGPIPE): grep -q exits on the first match, which kills ps,
# and pipefail propagates that as the pipeline's status. The `if` then
# reads a failure and concludes no builder is running -- silently
# defeating the lock. Running grep on a here-string avoids the pipeline
# entirely, so the status is grep's own.
if grep -q "${INDEX_BUILD_PATTERN:-[b]uild_knowledge_index.py}" \
     <<< "$(ps -eo command=)"; then
      say "  an index build started; skipping the index stages"
      SKIP_INDEX=1
    fi
  fi
  if [ -z "$SKIP_INDEX" ]; then
    # Older than an hour: the holder died. Take the lock over.
    rmdir "$IDX_LOCK" 2>/dev/null
    mkdir "$IDX_LOCK" 2>/dev/null || { say "  lock race; skipping the index stages"; SKIP_INDEX=1; }
  fi
fi
# Only release the lock if this run actually took it.
release_lock() {
  if [ -z "${SKIP_INDEX:-}" ] && [ -d "$IDX_LOCK" ]; then
    rmdir "$IDX_LOCK" 2>/dev/null
  fi
}
trap release_lock EXIT

say "▸ Checking NAS extraction"
if nas_running; then
  say "  extraction is already running on the NAS; waiting"
  while nas_running; do sleep 30; done
else
  # The NAS extractor is idempotent -- --resume skips every book it has
  # already extracted -- but re-running it still costs minutes on every
  # pass, and the cron fires every two hours. If the corpus is already
  # complete, skip it entirely.
  NAS_BOOKS=$(nas_book_count)
  if [ "${NAS_BOOKS:-0}" -ge 8000 ]; then
    say "  the NAS corpus is already complete ($NAS_BOOKS books); skipping extraction"
  else
    say "  starting extraction on the NAS"
    ssh -o ConnectTimeout=10 -o BatchMode=yes "$NAS" \
      "cd /volume2/library && nohup python3 extract_to_text.py --resume \
         > /volume2/library/index/extract9.log 2>&1 < /dev/null &" 2>/dev/null
    while nas_running; do sleep 30; done
  fi
fi
say "  NAS extraction done"

# ── 2. sync the extracted text down ────────────────────────────────────────
say "▸ Syncing extracted text (tar over ssh, not the SMB mount)"
# Exclude the manifest from the tar: the NAS manifest only knows about the
# books the NAS extractor handled, so copying it over the local one would
# drop the record for every OCR-recovered book. It is fetched separately
# and merged below.
#
# The tar is also extracted into a staging directory, not over the text
# cache. The NAS holds the ORIGINAL extraction of every book, including
# the ones the OCR and re-extraction passes recovered locally -- extracting
# straight over the cache silently reverted those recoveries, because the
# NAS copy is the thin one. Only files that are missing or worse locally
# are taken from the staging directory.
STAGE_TEXT="/tmp/ebook-text-stage"
rm -rf "$STAGE_TEXT"
mkdir -p "$STAGE_TEXT"
# The FULL set is transferred, deliberately. An incremental sync keyed on
# mtime was tried and rejected: on the NAS filesystem, `tar
# --newer-mtime`, `find -newermt` and `find -mmin` each report different
# file sets for the same cutoff (553, 8403 and 3 respectively), so an
# incremental sync would silently MISS files -- and a missed file means
# a book that never reaches the index, with no error anywhere.
#
# The full transfer is the safe choice. It costs a few minutes.
ssh -o ConnectTimeout=10 -o BatchMode=yes "$NAS" \
  "tar -C $NAS_TEXT -cf - --exclude=_manifest.jsonl . 2>/dev/null" \
  | tar -C "$STAGE_TEXT" -xf - 2>/dev/null
"$PYTHON" - "$STAGE_TEXT" "$LOCAL_TEXT" <<'PY'
import os
import shutil
import sys

stage, local = sys.argv[1], sys.argv[2]
copied = skipped = 0
for name in os.listdir(stage):
    if not name.endswith(".txt"):
        continue
    s = os.path.join(stage, name)
    d = os.path.join(local, name)
    if not os.path.exists(d):
        shutil.copy2(s, d)
        copied += 1
        continue
    # Only replace the local file if the NAS one is BETTER. The NAS holds
    # the original extraction, which for the books the OCR and re-extraction
    # passes recovered is the thin version -- copying it over would
    # silently undo the recovery.
    if os.path.getsize(s) > os.path.getsize(d):
        shutil.copy2(s, d)
        copied += 1
    else:
        skipped += 1
print(f"  text sync: {copied} copied, {skipped} kept (local copy was better or equal)")
PY
rm -rf "$STAGE_TEXT"
# The manifest is copied LAST, and only over the NAS-sourced entries. The
# local manifest may already hold OCR-recovered books that the NAS has
# never seen; copying the NAS manifest over it would drop those records.
# So merge instead of overwrite: keep every local record, and add the NAS
# ones that are missing.
ssh -o ConnectTimeout=10 -o BatchMode=yes "$NAS" \
  "cat $NAS_TEXT/_manifest.jsonl" > "$LOCAL_TEXT/_manifest.nas.jsonl" 2>/dev/null
"$PYTHON" - "$LOCAL_TEXT" <<'PY'
import json, sys
from pathlib import Path
text_dir = Path(sys.argv[1])
manifest = text_dir / "_manifest.jsonl"
nas = text_dir / "_manifest.nas.jsonl"
records, seen = [], set()
if manifest.exists():
    for line in manifest.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            rec = json.loads(line)
        except ValueError:
            continue
        bid = rec.get("book_id")
        if bid and bid not in seen:
            seen.add(bid)
            records.append(rec)
added = 0
if nas.exists():
    for line in nas.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            rec = json.loads(line)
        except ValueError:
            continue
        bid = rec.get("book_id")
        if bid and bid not in seen:
            seen.add(bid)
            records.append(rec)
            added += 1
with manifest.open("w", encoding="utf-8") as fh:
    for rec in records:
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
nas.unlink(missing_ok=True)
print(f"  manifest merged: {len(records)} records ({added} new from the NAS)")
PY
say "  synced $(ls "$LOCAL_TEXT"/*.txt 2>/dev/null | wc -l | tr -d ' ') text files"

# ── 3. recover the books that need OCR / MOBI handling ─────────────────────
say "▸ Recovering books that need OCR or MOBI handling"
# The grep is on a here-string, not in a pipeline: `ps | grep -q`
# returns 141 (SIGPIPE) under `set -o pipefail`, which reads as
# "not running" and would let a second OCR pass start.
if grep -q "[o]cr_failed_books.py" <<< "$(ps -eo command=)"; then
  say "  an OCR pass is already running; skipping this stage"
else
# caffeinate for the same reason: the OCR pass can run for hours.
if command -v caffeinate >/dev/null 2>&1; then
  caffeinate -dimsu env HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 \
    "$PYTHON" -B "$SCRIPTS/ocr_failed_books.py" \
    --manifest "$LOCAL_TEXT/_manifest.jsonl" \
    --text "$LOCAL_TEXT" \
    --workers 8 --ocr-jobs 2
else
  HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 "$PYTHON" -B "$SCRIPTS/ocr_failed_books.py" \
    --manifest "$LOCAL_TEXT/_manifest.jsonl" \
    --text "$LOCAL_TEXT" \
    --workers 8 --ocr-jobs 2
fi
fi
say "  OCR/MOBI recovery done"

# ── 3a. re-extract the books whose text is too thin to be useful ─────────
# The NAS extractor had two EPUB bugs (unescaped hrefs, and URI-encoded
# hrefs) that left some books as a single cover page -- 60 bytes instead
# of hundreds of thousands. The files exist and are readable, just badly
# extracted. This stage re-extracts them with the fixed extractor.
say "▸ Re-extracting books whose text is too thin"
# The grep is on a here-string, not in a pipeline: `ps | grep -q`
# returns 141 (SIGPIPE) under `set -o pipefail`, which reads as
# "not running" and would let a second re-extraction pass start.
if grep -q "[r]eextract_thin_books.py" <<< "$(ps -eo command=)"; then
  say "  a re-extraction pass is already running; skipping this stage"
else
  if command -v caffeinate >/dev/null 2>&1; then
    caffeinate -dimsu env HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 \
      "$PYTHON" -B "$SCRIPTS/reextract_thin_books.py" \
      --text "$LOCAL_TEXT" \
      --manifest "$LOCAL_TEXT/_manifest.jsonl" \
      --workers 4
  else
    HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 "$PYTHON" -B "$SCRIPTS/reextract_thin_books.py" \
      --text "$LOCAL_TEXT" \
      --manifest "$LOCAL_TEXT/_manifest.jsonl" \
      --workers 4
  fi
fi
say "  re-extraction done"

# The re-extraction pass rewrites text files, so any book already in the
# index now has stale chunks and vectors. A stale book cannot be fixed in
# place -- the FAISS rows would no longer line up with the database -- so
# it is purged and the checkpoint discarded, and the next build re-embeds
# it from the current text.
# The purge deletes rows from the index database, and its cleanup clears
# the collection outright when anything was removed. Running it against a
# database a live build is writing to would destroy that build's work, so
# it is gated on the same lock as the build itself.
if [ -n "$SKIP_INDEX" ]; then
  say "▸ Skipping the purge (another index build is running)"
elif [ -f "$HOME/.openclaw/skills/knowledge/library_all.db" ]; then
  say "▸ Purging books whose text changed since they were indexed"
  "$PYTHON" "$SCRIPTS/purge_stale_books.py" \
    "$LOCAL_TEXT" "$HOME/.openclaw/skills/knowledge/library_all.db"
  # The purge leaves HOLES in the database's faiss_id numbering, and FAISS
  # numbers its vectors implicitly by add order. A resumed build assigns
  # faiss_id 0, 1, 2... while the surviving rows keep their old values,
  # so the two collide and the collection fails its consistency check.
  #
  # So when anything was purged, the collection is rebuilt from scratch:
  # the whole index is cleared and every book is re-embedded in one pass,
  # which leaves the database and the index in step by construction.
  if [ -f "$HOME/.openclaw/skills/knowledge/library_all.db.purged" ]; then
    say "  books were purged; rebuilding the collection from scratch"
    "$PYTHON" - "$HOME/.openclaw/skills/knowledge/library_all.db" <<'PY'
import sqlite3
import sys

conn = sqlite3.connect(sys.argv[1])
conn.execute("PRAGMA foreign_keys=ON")
conn.execute("DELETE FROM chunks")
conn.execute("DELETE FROM notes")
conn.execute("DELETE FROM sqlite_sequence WHERE name IN ('notes', 'chunks')")
conn.commit()
conn.close()
print("  collection cleared")
PY
    rm -f "$HOME/.openclaw/skills/knowledge/library_all.faiss" \
          "$HOME/.openclaw/skills/knowledge/library_all.faiss.partial" \
          "$HOME/.openclaw/skills/knowledge/library_all.faiss.partial.json" \
          "$HOME/.openclaw/skills/knowledge/library_all.db.purged"
  fi
fi

# ── 3b. remap the library's collections onto the staged books ─────────────
# This must run AFTER the OCR pass, because that pass appends newly
# recovered books to the manifest. Without this the index would label
# those books with the default domain instead of their real collection
# (academic, politics, fiction, ...), and collection filters would miss
# them.
# The OCR and re-extract passes write text without updating the manifest's
# word counts, so refresh them or the manifest silently understates the
# corpus (it was off by 201 million words).
"$PYTHON" "$SCRIPTS/refresh_word_counts.py" "$LOCAL_TEXT"

say "▸ Mapping collections onto the staged books"
"$PYTHON" "$SCRIPTS/map_collections.py" \
  --manifest "$LOCAL_TEXT/_manifest.jsonl" \
  --out "$LOCAL_TEXT/collections.json"
say "  collections mapped"

# ── 3c. reconcile the manifest with what is actually on disk ───────────────
# The OCR pass appends to the manifest as it goes. If that append is lost
# (an interrupted run, a concurrent writer), the text file stays on disk
# with no manifest record, and the index builder never sees the book.
# Records whose file is missing are dropped for the same reason.
say "▸ Reconciling the manifest with the text cache"
"$PYTHON" - "$LOCAL_TEXT" <<'PY'
import json, os, sys
from pathlib import Path
text_dir = Path(sys.argv[1])
manifest = text_dir / "_manifest.jsonl"
if not manifest.exists():
    sys.exit(0)
rows = []
for line in manifest.read_text(encoding="utf-8").splitlines():
    line = line.strip()
    if not line:
        continue
    try:
        rows.append(json.loads(line))
    except ValueError:
        continue
files = {p.stem for p in text_dir.glob("*.txt")}
kept, seen = [], set()
for r in rows:
    bid = r.get("book_id")
    if not bid or bid in seen or bid not in files:
        continue
    seen.add(bid)
    kept.append(r)
added = 0
for bid in sorted(files - seen):
    p = text_dir / f"{bid}.txt"
    try:
        words = len(p.read_text(encoding="utf-8", errors="replace").split())
    except OSError:
        continue
    kept.append({
        "book_id": bid, "title": bid[:400], "author": "Unknown",
        "format": "txt", "path": "", "words": words,
        "extraction_method": "ocr", "extraction_date": "2026-12-01",
    })
    added += 1
# The reconciled records carry a real word count, but records that were
# already in the manifest may have a stale one, so refresh them all.
for r in kept:
    bid = r.get("book_id")
    if not bid:
        continue
    p = text_dir / f"{bid}.txt"
    if not p.exists():
        continue
    try:
        actual = len(p.read_text(encoding="utf-8", errors="replace").split())
    except OSError:
        continue
    r["words"] = actual
if added or len(kept) != len(rows):
    # Write atomically. The build reads the manifest at startup, and a
    # plain truncating write would let it read a half-written file.
    tmp = manifest.with_name(manifest.name + ".tmp")
    with tmp.open("w", encoding="utf-8") as fh:
        for r in kept:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    os.replace(tmp, manifest)
print(f"  manifest reconciled: {len(kept)} records ({added} recovered, "
      f"{len(rows) - len(kept)} stale dropped)")
PY

# ── 4. build the Knowledge API collection ──────────────────────────────────
say "▸ Building the library_all collection (this takes a while)"
# Only one index build at a time. The cron fires every two hours and a full
# build of the library takes many hours, so without this the second run
# would start against a database the first is still writing. macOS has no
# flock(1), so use an atomic mkdir lock with a stale check.
# --resume keeps the books already in the collection and only indexes the
# new ones, so a two-hourly run costs minutes rather than hours. The
# builder re-embeds the skipped books' vectors so the FAISS file stays
# aligned with the database, and it fails loudly if it does not.
# caffeinate: a build that crosses a sleep cycle would be suspended.
BUILD_LOG="/tmp/kn_buildQ.log"
BUILD_ARGS=(
  --text "$LOCAL_TEXT"
  --manifest "$LOCAL_TEXT/_manifest.jsonl"
  --collections "$LOCAL_TEXT/collections.json"
  --out "$HOME/.openclaw/skills/knowledge/library_all"
)
# --resume reuses the existing rows. It is only safe when nothing was
# purged above (a purge leaves holes in the faiss_id numbering that a
# resumed build cannot reconcile).
if [ -f "$HOME/.openclaw/skills/knowledge/library_all.db" ] \
   && [ ! -f "$HOME/.openclaw/skills/knowledge/library_all.db.purged" ]; then
  BUILD_ARGS+=(--resume)
fi
# caffeinate: a build that crosses a sleep cycle would be suspended.
# `caffeinate -dimsu <cmd>` (running the command under it) is the reliable
# form; `caffeinate -w <pid>` exits early when its target does.
#
# The build runs DETACHED. A full build of the library takes ~19.5 hours
# (8,906 books at ~0.13 books/s) but the cron command timeout is only 2
# hours, so running it inline meant every run was killed part-way and
# restarted from the beginning: the collection never finished, and the job
# timed out on every pass until it was auto-disabled. Detached, the build
# runs to completion and the NEXT cron run resumes from its checkpoint.
#
# A detached build writes the final .faiss only when it completes, so a
# partially built collection is never served: the Knowledge API serves a
# collection only when both its .db and its .faiss exist.
if [ -n "${SKIP_INDEX:-}" ]; then
  say "  build skipped (one is already running)"
elif [ -f "$HOME/.openclaw/skills/knowledge/library_all.faiss" ] \
     && [ ! -f "$HOME/.openclaw/skills/knowledge/library_all.db.purged" ]; then
  say "  the collection is already built; nothing to do"
else
  say "  starting the index build detached (it takes hours; the next run resumes it)"
  # The build is launched through the daemon double-fork launcher, not a
  # plain `nohup ... &`. The exec session that runs this pipeline kills
  # anything it launched in under 60 seconds, and a backgrounded shell job
  # died with it (observed: the build stopped at book 450 with no error).
  # The launcher forks twice and calls setsid, so the build gets its own
  # session and survives.
  if command -v caffeinate >/dev/null 2>&1; then
    "$PYTHON" "$SCRIPTS/daemon_launch.py" \
      caffeinate -dimsu env HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 \
      "$PYTHON" -B "$SCRIPTS/build_knowledge_index.py" "${BUILD_ARGS[@]}"
  else
    "$PYTHON" "$SCRIPTS/daemon_launch.py" \
      env HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 \
      "$PYTHON" -B "$SCRIPTS/build_knowledge_index.py" "${BUILD_ARGS[@]}"
  fi
  sleep 15
  BUILD_PID=$(cat /tmp/kn_build.pid 2>/dev/null || echo "?")
  if [ "$BUILD_PID" != "?" ] && kill -0 "$BUILD_PID" 2>/dev/null; then
    say "  the build is running detached (pid $BUILD_PID); log: $BUILD_LOG"
  else
    say "  WARNING: the build did not stay up; check $BUILD_LOG"
  fi
fi

# ── 5. register the collection and restart the API ─────────────────────────
say "▸ Registering library_all and restarting the Knowledge API"
"$PYTHON" - "$HOME/.openclaw/skills/knowledge" "$LOCAL_TEXT" <<'PY'
import json, sys
from pathlib import Path
knowledge, root = Path(sys.argv[1]), sys.argv[2]
manifest = knowledge / "collections.json"
data = json.loads(manifest.read_text(encoding="utf-8")) if manifest.exists() else {"collections": {}}
data.setdefault("collections", {})["library_all"] = [root]
notes = data.setdefault("notes", {})
notes["library_all"] = f"{root} (extracted text; rel_path = <book_id>.txt)"
manifest.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
print("  library_all root ->", root)
PY

launchctl kickstart -k "gui/$(id -u)/com.polly.knowledge-skill" 2>/dev/null
sleep 20
curl -s -m 15 http://127.0.0.1:4201/health 2>/dev/null | "$PYTHON" -c "
import sys, json
try:
    d = json.load(sys.stdin)
    for c in d.get('collections', []):
        mark = 'ready' if c['ready'] else 'lazy'
        print(f\"    {c['collection']:20} {mark}\")
except Exception:
    print('    (API not responding yet)')
"

say "Done. Search it with:"
say "  curl -X POST http://127.0.0.1:4201/search -H 'Content-Type: application/json' \\"
say "    -d '{\"collection\": \"library_all\", \"query\": \"...\"}'"
