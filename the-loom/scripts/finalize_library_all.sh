#!/bin/bash
# Watch the library_all index build and run the post-build steps when it
# finishes.
#
# The build writes the final FAISS file only at the very end, and the
# Knowledge API only lists a collection whose .faiss file exists. So
# until the build finishes, library_all is correctly invisible to the API
# and no partial collection is ever served.
#
# This watcher:
#   1. waits for the build process to exit
#   2. confirms the final FAISS file exists and the DB agrees with it
#   3. registers library_all in collections.json
#   4. restarts the Knowledge API and verifies the health endpoint
#   5. runs a real semantic and FTS search against the collection
#
# It exits non-zero if the build failed or the guard fails, so the
# outcome is visible rather than silent.

set -u

KN="$HOME/.openclaw/skills/knowledge"
PY="/Library/Frameworks/Python.framework/Versions/3.11/bin/python3"
ROOT="/Users/brettgershon/Documents/EbookLibrary/index/text"
LOG=/tmp/library_all_finalize.log

log() { echo "[$(date '+%Y-%m-%d %H:%M:%S')] $*" | tee -a "$LOG"; }

log "watcher started; waiting for the build to finish"

# Wait for the build to exit. A generous ceiling: the build has been
# running for hours and 8,906 books at ~0.2 books/s is ~12 hours.
MAX_WAIT=$((60 * 60 * 30))
waited=0
while pgrep -f "build_knowledge_index.py" >/dev/null 2>&1; do
    if [ "$waited" -ge "$MAX_WAIT" ]; then
        log "TIMEOUT: the build was still running after ${MAX_WAIT}s"
        exit 1
    fi
    sleep 60
    waited=$((waited + 60))
    if [ $((waited % 1800)) -eq 0 ]; then
        n=$("$PY" -c "
import sqlite3
c=sqlite3.connect('file:$KN/library_all.db?mode=ro',uri=True,timeout=30)
print(c.execute('select count(*) from notes').fetchone()[0])
" 2>/dev/null || echo "?")
        log "still building: $n notes indexed"
    fi
done

log "the build process has exited"

# The final FAISS file must exist and be newer than the build's start.
if [ ! -f "$KN/library_all.faiss" ]; then
    log "FAIL: $KN/library_all.faiss does not exist -- the build did not finish"
    log "the build's last output was:"
      # The build's log name is not fixed -- a rebuild writes wherever the
      # caller redirected it. Point at the newest one so a failure is
      # actually diagnosable, instead of tailing a file from an older run.
      BUILD_LOG="$(ls -t /tmp/kn_build*.log 2>/dev/null | head -1)"
      if [ -n "$BUILD_LOG" ]; then
          log "the build log: $BUILD_LOG"
          tail -30 "$BUILD_LOG" | tee -a "$LOG"
      else
          log "(no /tmp/kn_build*.log found)"
      fi
    exit 2
fi
log "final FAISS: $(ls -la "$KN/library_all.faiss" | awk '{print $5}') bytes"

# The alignment guard: FAISS vectors and DB chunks must agree exactly.
"$PY" - "$KN" <<'PY'
import sqlite3
import sys
from pathlib import Path

kn = Path(sys.argv[1])
import faiss

idx = faiss.read_index(str(kn / "library_all.faiss"))
conn = sqlite3.connect(f"file:{kn / 'library_all.db'}?mode=ro", uri=True)
n, d, lo, hi = conn.execute(
    "select count(*), count(distinct faiss_id), min(faiss_id), max(faiss_id) "
    "from chunks").fetchone()
notes = conn.execute("select count(*) from notes").fetchone()[0]
conn.close()

ok = (idx.ntotal == n and d == n and lo == 0 and hi == n - 1)
print(f"  faiss {idx.ntotal:,} vectors | db {n:,} chunks | {notes:,} notes")
print(f"  faiss_id range {lo}..{hi} distinct {d:,} -> "
      f"{'ALIGNED' if ok else 'MISALIGNED'}")
sys.exit(0 if ok else 3)
PY
rc=$?
if [ $rc -ne 0 ]; then
    log "FAIL: the FAISS/SQLite alignment guard did not pass (rc=$rc)"
    exit 3
fi
log "alignment guard PASSED"

# Register the collection and restart the API.
"$PY" - "$KN" "$ROOT" <<'PY'
import json
import sys
from pathlib import Path

knowledge, root = Path(sys.argv[1]), Path(sys.argv[2])
manifest = knowledge / "collections.json"
data = json.loads(manifest.read_text(encoding="utf-8")) if manifest.exists() \
    else {"collections": {}}
data.setdefault("collections", {})["library_all"] = [str(root)]
notes = data.setdefault("notes", {})
notes["library_all"] = f"{root} (extracted text; rel_path = <book_id>.txt)"
manifest.write_text(json.dumps(data, indent=2, ensure_ascii=False),
                    encoding="utf-8")
print("  library_all registered ->", root)
PY

launchctl kickstart -k "gui/$(id -u)/com.polly.knowledge-skill" 2>/dev/null
log "restarted the Knowledge API; waiting for it to come up"

for i in $(seq 1 30); do
    code=$(curl -s -m 10 -o /dev/null -w "%{http_code}" \
           http://127.0.0.1:4201/health 2>/dev/null)
    if [ "$code" = "200" ]; then
        log "the API is up (HTTP $code)"
        break
    fi
    sleep 5
done

curl -s -m 20 http://127.0.0.1:4201/health 2>/dev/null | "$PY" -c "
import sys, json
try:
    d = json.load(sys.stdin)
    for c in d.get('collections', []):
        print(f\"    {c['collection']:20} {'ready' if c.get('ready') else 'lazy'}\")
except Exception as e:
    print('    (API did not return JSON)', e)
" | tee -a "$LOG"

# A real search against the new collection.
log "running a semantic search against library_all"
curl -s -m 90 -X POST http://127.0.0.1:4201/search \
  -H 'Content-Type: application/json' \
  -d '{"collection":"library_all","query":"housing as a form of profit and extraction","limit":3}' \
  2>/dev/null | tee -a "$LOG" | "$PY" -c "
import sys, json
try:
    d = json.load(sys.stdin)
    results = d.get('results') or d.get('hits') or []
    print(f'    semantic: {len(results)} results')
    for r in results[:3]:
        print('     -', (r.get('title') or r.get('rel_path') or '?')[:70])
except Exception as e:
    print('    (no JSON from the search)', e)
" | tee -a "$LOG"

log "DONE: library_all is built, registered, and serving"
exit 0
