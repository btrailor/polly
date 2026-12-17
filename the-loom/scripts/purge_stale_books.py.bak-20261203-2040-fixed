"""Remove books whose text changed after they were indexed.

The re-extraction pass rewrites text files. If a book was already
indexed, its stored chunks and vectors are from the OLD text, so the
collection would be wrong for that book. There is no way to fix one
book in place, because the FAISS index rows would no longer line up
with the database. So the stale books are removed from the database
entirely and the checkpoint is discarded; the next build re-embeds them
from the current text.

Usage: purge_stale_books.py <text dir> <index db>
"""

import json
import re
import sqlite3
import sys
from pathlib import Path

text_dir = Path(sys.argv[1])
db_path = Path(sys.argv[2])

# The re-extract LOGS are a historical record, not current state. They
# accumulate across runs and are never cleared, so a book that was
# re-extracted once (weeks ago) keeps appearing in the "changed" set on
# every subsequent run even though its text has not changed since it was
# indexed. That made the purge delete freshly-indexed books on every pass:
# the pipeline then saw library_all.db.purged, cleared the WHOLE collection,
# and forced a full 19.5-hour rebuild that the 2-hour cron could never
# finish. The job timed out 10 times in a row and was auto-disabled.
#
# The authoritative signal is the database's own notes.mtime column: it
# records the source mtime at the moment the book was embedded. A book is
# stale only if the file on disk has a DIFFERENT mtime now. A book that was
# re-extracted with identical content still gets a new mtime, so mtime
# alone over-reports; the word count is checked too, so a rewrite that did
# not change the text is not treated as stale.
def _word_count(path: Path) -> int:
    try:
        return len(path.read_text(encoding="utf-8", errors="replace").split())
    except OSError:
        return -1

# Which source files did the re-extraction actually change?
# The logs are kept only as a diagnostic hint; the decision below is made
# from the database and the files themselves.
changed = set()
for log in ('/tmp/reextract.log', '/tmp/reextract2.log', '/tmp/reextract3.log'):
    p = Path(log)
    if not p.exists():
        continue
    for line in p.read_text(encoding='utf-8', errors='replace').splitlines():
        if 're-extracted' not in line:
            continue
        m = re.search(r're-extracted (.+?) \((\d+) -> ([\d,]+) words\)', line)
        if not m:
            continue
        if int(m.group(2)) != int(m.group(3).replace(',', '')):
            changed.add(m.group(1))
print(f'  source files whose text changed (historical log hint): {len(changed)}')

# The checkpoint's mtimes are the authoritative signal: they record the
# source mtime at the moment each book was embedded, so a book whose text
# has been rewritten since then is detectable directly. The re-extract
# logs are only a secondary source (they miss books restored by hand).
checkpoint = db_path.with_suffix(db_path.suffix + ".faiss.partial.json")
stale_by_mtime = set()
if checkpoint.exists():
    try:
        meta = json.loads(checkpoint.read_text(encoding="utf-8"))
        for bid, mt in (meta.get("mtimes") or {}).items():
            src = text_dir / f"{bid}.txt"
            try:
                if abs(src.stat().st_mtime - float(mt)) > 0.001:
                    stale_by_mtime.add(bid)
            except OSError:
                pass
    except (OSError, ValueError):
        pass
print(f'  covered books whose text changed since indexing: {len(stale_by_mtime)}')

# Manifest records for those books.
mf = {}
for line in (text_dir / '_manifest.jsonl').read_text(encoding='utf-8').splitlines():
    line = line.strip()
    if not line:
        continue
    try:
        r = json.loads(line)
    except ValueError:
        continue
    mf[r.get('book_id')] = r

# The authoritative staleness signal: the database's own notes.mtime
# column, which records the source mtime at the moment the book was
# embedded. A book is stale only when the file on disk now has a DIFFERENT
# mtime AND a different word count than what was indexed. The word-count
# check matters because the re-extraction pass rewrites files atomically
# even when the extracted text is byte-identical, which bumps the mtime
# without changing the content.
#
# This replaces the historical-log signal, which reported the same 27
# books on every run forever and drove a full-collection rebuild that the
# cron could never finish.
conn = sqlite3.connect(str(db_path))
conn.execute('PRAGMA foreign_keys=ON')
db_rows = conn.execute(
    'SELECT id, rel_path, mtime, chunk_count FROM notes').fetchall()
in_db = {r[1][:-4]: r[0] for r in db_rows if r[1].endswith('.txt')}
stale_in_db = set()
for note_id, rel_path, db_mtime, chunk_count in db_rows:
    if not rel_path.endswith('.txt'):
        continue
    src = text_dir / f"{rel_path[:-4]}.txt"
    try:
        now_mtime = src.stat().st_mtime
    except OSError:
        continue
    if db_mtime is None:
        continue
    if abs(now_mtime - float(db_mtime)) <= 0.001:
        continue
    # The mtime moved. Only treat it as stale if the text really differs.
    # The chunks table stores each chunk's TEXT, so the indexed content can
    # be compared against the file directly. chunk_count is the number of
    # chunks, not the number of words, so it cannot be compared to a word
    # count; the stored chunk text can.
    indexed_words = 0
    for (ctext,) in conn.execute(
            'SELECT text FROM chunks WHERE note_id=?', (note_id,)):
        indexed_words += len((ctext or '').split())
    current_words = _word_count(src)
    if current_words < 0:
        continue
    if indexed_words == 0:
        # Nothing was indexed for this book, so there is nothing stale.
        continue
    # A materially different word count means the text changed. A rewrite
    # that produced the same text keeps the same count and is not stale.
    if abs(current_words - indexed_words) > max(50, indexed_words * 0.02):
        stale_in_db.add(rel_path[:-4])
print(f'  of those, already indexed (mtime + content check): {len(stale_in_db)}')

removed = 0
for bid in sorted(stale_in_db):
    note_id = in_db[bid]
    n_chunks = conn.execute(
        'SELECT count(*) FROM chunks WHERE note_id=?', (note_id,)).fetchone()[0]
    conn.execute('DELETE FROM chunks WHERE note_id=?', (note_id,))
    conn.execute('DELETE FROM notes WHERE id=?', (note_id,))
    removed += 1
    print(f'    removed {bid[:52]} ({n_chunks} stale chunks)')

conn.commit()

# The faiss_ids are deliberately NOT renumbered.
#
# FAISS numbers vectors implicitly by add order: row N is the Nth vector
# added. The database's faiss_id column must therefore match the order the
# index is built in, and the index is rebuilt from scratch on every run.
# Renumbering the database here would put it out of step with the order
# the next build adds vectors in, producing duplicate faiss_ids.
#
# The build's final consistency check (index.ntotal against the chunk
# count, and faiss_id contiguity) is what guarantees the two agree.

total = conn.execute('SELECT count(*) FROM notes').fetchone()[0]
chunks = conn.execute('SELECT count(*) FROM chunks').fetchone()[0]
print(f'  database now: {total} notes, {chunks} chunks')
conn.close()

# Write a marker when anything was removed. The pipeline reads it to
# decide whether the collection has to be rebuilt from scratch: a purge
# leaves holes in the faiss_id numbering, and FAISS numbers its vectors
# implicitly by add order, so a resumed build cannot reconcile them.
marker = db_path.with_suffix(db_path.suffix + ".purged")
if removed:
    marker.write_text(str(removed), encoding="utf-8")
    print(f'  {removed} removed')
elif marker.exists():
    marker.unlink()

# The checkpoint must go too: its FAISS index still holds the old
# vectors for these books.
# The checkpoint is discarded entirely: FAISS has no delete for an HNSW
# index, so a stale book's old vectors would stay in the index at
# positions the database no longer references, and the final consistency
# check (index.ntotal vs the chunk count) would fail.
for suffix in ('.faiss.partial', '.faiss.partial.json'):
    p = db_path.with_suffix(db_path.suffix + suffix)
    if p.exists():
        p.unlink()
        print(f'  discarded {p.name}')
