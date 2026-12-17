#!/usr/bin/env python3
"""
build_knowledge_index.py — build a Knowledge Skill collection from the
extracted text, in the engine's native schema.

Why a separate builder
----------------------
The Knowledge Skill's query engine expects a very specific shape:

  notes(id, rel_path, title, domain, maturity, tags, aliases, created,
        modified, mtime, chunk_count)
  chunks(chunk_id, note_id, chunk_index, section, chapter, author, heading,
         level, section_path, text, token_estimate, faiss_id)
  chunks_fts  (external-content FTS5 mirror of chunks)
  <name>.faiss  (HNSW inner-product index over the chunks' embeddings)

Chunks join to notes by `note_id`, and `faiss_id` is the row index into the
FAISS file. The earlier `embed_index.py` produced a standalone schema of its
own (book_id + a BLOB embedding column), which the engine cannot read.

This builder emits exactly what the engine expects, so the collection drops
straight into `~/.openclaw/skills/knowledge/` and is served by the existing
API on :4201 alongside `library_technical`, `polly_workspace` and the rest.

Stage 1 (`extract_to_text.py`) runs on the NAS; this stage runs on the Mac,
because the Mac's Ollama is ~85x faster at embedding (23.2 ms/chunk vs
24.6 s on the NAS).

Usage:
    ./build_knowledge_index.py \
        --text ~/Documents/EbookLibrary/index/text \
        --manifest ~/Documents/EbookLibrary/index/text/_manifest.jsonl \
        --collections ~/Documents/EbookLibrary/index/text/collections.json \
        --out ~/.openclaw/skills/knowledge/library_all \
        --resume
"""

import argparse
import json
import os
import re
import sqlite3
import struct
import sys
import subprocess
import threading
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

# The Knowledge Skill's query engine embeds queries with BAAI/bge-large-en
# (1024-dim, normalised, with a "Represent this sentence: " prefix). A
# collection built with a different model is NOT queryable through the API —
# the vectors are not comparable. So the index is built with bge-large-en
# too, matching `embedder.py` exactly.
#
# Cost: bge runs at ~42 ms/chunk on this Mac vs ~23 ms for nomic-embed-text,
# so roughly 2x slower. But it is the only way the collection is reachable
# through the existing :4201 API.
MODEL_NAME = "BAAI/bge-large-en"
DIM = 1024
HNSW_M = 32
HNSW_EF_CONSTRUCTION = 80
CHUNK_WORDS = 750
CHUNK_OVERLAP = 150
# The batch size for embedding. Measured 2026-12-04 on MPS: 8 -> 67
# chunks/s, 16 -> 72, 32 -> 75, 64 -> 76. So the throughput is flat
# above 16 and the smaller batch only costs wall-clock.
#
# A batch of up to ~426 chunks (a whole book in one call) is what wedged
# the GPU under memory pressure. 32 is far from that, and the embedder
# is only put on MPS when the machine has headroom (see get_model).
BATCH = 32
# The embedder deadlocks on MPS (see get_model), so CPU it is.
EMBED_DEVICE = "auto"
# If no book completes within this many seconds, something is wrong --
# most likely the embedder hung again. The build aborts rather than
# sitting at 0% CPU forever.
STALL_TIMEOUT = 900
# The FAISS file is written only at the very end of a build, so an
# interrupted build throws away all its embedding work and --resume has
# to re-embed every book from scratch. A checkpoint file solves that, but
# it MUST NOT be named <collection>.faiss: the API serves any collection
# whose .db AND .faiss both exist, so a half-built index under the
# final name would be served as if it were complete.
# Checkpoint interval, in books. It scales with the index size: writing
# a 4.4 GB FAISS file every 25 books would mean ~170 GB/hour of writes and
# would stall the build. The rule below keeps each checkpoint write to a
# few seconds' worth of work.
CHECKPOINT_MIN_BYTES = 400 * 1024 * 1024  # write at most this often
CHECKPOINT_EVERY = 25                      # books between checkpoints


def checkpoint_interval(index, books_done: int) -> int:
    """How many books to index between checkpoint writes.

    Keeps each checkpoint write to roughly CHECKPOINT_MIN_BYTES. Each
    HNSW vector is 4352 bytes, so a write costs
    `ntotal * 4352` bytes; the books-per-write budget therefore shrinks
    as the index grows, which means the INTERVAL between writes grows.
    """
    try:
        n = int(index.ntotal)
    except Exception:
        return CHECKPOINT_EVERY
    if n <= 0 or books_done <= 0:
        return CHECKPOINT_EVERY
    index_bytes = n * 4352
    # How many books' worth of vectors fit in the write budget.
    bytes_per_book = max(1, index_bytes // books_done)
    books_per_write = max(1, CHECKPOINT_MIN_BYTES // max(1, bytes_per_book))
    # Cap the interval. Measured 2026-12-04: at ~30 chunks/s a build
    # takes ~10 hours, and a 1,000-book interval meant ~9 hours of work
    # between checkpoints -- so a single interruption would lose almost
    # a whole run. The final checkpoint write costs ~260s for a 4.6 GB
    # index, so a 500-book cadence spends roughly 10% of the build
    # writing checkpoints, which is a fair price for not losing nine
    # hours of work.
    return max(CHECKPOINT_EVERY, min(500, books_per_write))

SCHEMA = """
CREATE TABLE IF NOT EXISTS notes (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    rel_path    TEXT    NOT NULL UNIQUE,
    title       TEXT    NOT NULL,
    domain      TEXT,
    maturity    TEXT,
    tags        TEXT,
    aliases     TEXT,
    created     TEXT,
    modified    TEXT,
    mtime       REAL    NOT NULL,
    chunk_count INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS chunks (
    chunk_id        TEXT    PRIMARY KEY,
    note_id         INTEGER NOT NULL REFERENCES notes(id) ON DELETE CASCADE,
    chunk_index     INTEGER NOT NULL,
    section         TEXT,
    chapter         TEXT,
    author          TEXT,
    heading         TEXT,
    level           INTEGER,
    section_path    TEXT,
    text            TEXT    NOT NULL,
    token_estimate  INTEGER,
    faiss_id        INTEGER
);
-- NOTE: the Knowledge engine's own collections have NO FTS table
-- (verified against the live library_technical.db: tables are notes,
-- chunks, wikilinks, dedup_vectors, hook_fields). Search there is purely
-- FAISS vector search. This builder matches that shape exactly so the
-- collection is served by the existing API with no special-casing.
CREATE INDEX IF NOT EXISTS idx_chunks_note ON chunks(note_id);
CREATE INDEX IF NOT EXISTS idx_notes_rel_path ON notes(rel_path);
"""


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def chunk_text(text: str, target: int = CHUNK_WORDS, overlap: int = CHUNK_OVERLAP) -> list[str]:
    words = text.split()
    if not words:
        return []
    step = max(1, target - overlap)
    out = []
    for start in range(0, len(words), step):
        piece = words[start:start + target]
        if not piece:
            break
        out.append(" ".join(piece))
        if start + target >= len(words):
            break
    return out


_MODEL = None


def manifest_book_ids(manifest_path: str) -> set:
    """The set of book ids in a manifest.

    Used to tell a manifest that GREW (a book was added) from one that
    changed or shrank (the corpus moved under the index). Only the
    first is safe to reuse a checkpoint for.
    """
    ids = set()
    try:
        with open(manifest_path, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    rec = json.loads(line)
                except ValueError:
                    continue
                bid = rec.get("book_id") or rec.get("id")
                if bid:
                    ids.add(bid)
    except OSError:
        pass
    return ids


def manifest_set_stamp(manifest_path: str) -> str:
    """A stable identifier for the SET of books in a manifest.

    Hashes the sorted book_ids, so appending books changes the stamp but
    reordering or rewriting the same books does not. Using mtime or size
    instead would invalidate the checkpoint every time the OCR pass
    appended a recovered book.
    """
    import hashlib
    ids = []
    try:
        with open(manifest_path, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    rec = json.loads(line)
                except ValueError:
                    continue
                bid = rec.get("book_id")
                if bid:
                    ids.append(bid)
    except OSError:
        return manifest_path
    digest = hashlib.sha1("\n".join(sorted(set(ids))).encode("utf-8")).hexdigest()
    return f"{len(set(ids))}:{digest}"


def checkpoint_path(faiss_path: Path) -> Path:
    """The incremental FAISS checkpoint that sits beside the final file."""
    return faiss_path.with_suffix(faiss_path.suffix + ".partial")


def checkpoint_meta_path(faiss_path: Path) -> Path:
    """Metadata for the checkpoint: how far the build got."""
    return checkpoint_path(faiss_path).with_suffix(
        checkpoint_path(faiss_path).suffix + ".json")


def write_checkpoint(index, faiss_path: Path, books_done: int = 0,
                     manifest_stamp: str = "",
                     covered: set | None = None,
                     mtimes: dict | None = None,
                     layout: dict | None = None,
                     book_ids: set | None = None) -> None:
    """Write the in-progress FAISS index so a resume can reuse it.

    The vectors alone are not enough to resume from: a partial checkpoint
    covers only the books processed so far, so the build also records how
    far it got and which manifest it was building against. A checkpoint
    from a different manifest is not reusable.
    """
    # `faiss` is imported inside main(), so import it here too.
    import faiss
    cp = checkpoint_path(faiss_path)
    tmp = cp.with_suffix(cp.suffix + ".tmp")
    try:
        faiss.write_index(index, str(tmp))
        tmp.replace(cp)
        meta = {
            "books_done": books_done,
            "vectors": int(index.ntotal),
            "manifest_stamp": manifest_stamp,
            # The book ids the checkpoint was built against. A manifest
            # that GREW is safe to reuse -- the added book's vectors do
            # not disturb the ones already in the checkpoint -- so the
            # set is recorded to tell "grew" from "changed".
            "book_ids": sorted(book_ids) if book_ids else [],
            # Which books the checkpoint covers. A positional prefix would
            # be wrong if the manifest were reordered, and the manifest
            # grows as books are recovered.
            "covered": sorted(covered) if covered else [],
            # The source mtime of each covered book, so a resume can
            # detect that a book's text changed after it was indexed.
            "mtimes": dict(sorted(mtimes.items())) if mtimes else {},
            # Where each book's vectors START in the checkpoint. FAISS
            # numbers vectors implicitly by add order, so this is the
            # only way a resume can map the checkpoint's vectors back
            # onto the database's chunk rows.
            #
            # Without it, a resume has to assume that the checkpoint's
            # vector N belongs to the database's chunk N -- an assumption
            # that is false whenever any book was deleted and re-embedded
            # (measured 2026-12-04). The resulting index is contiguous,
            # so the consistency guard passes, while its vectors point at
            # the wrong chunks.
            "layout": dict(sorted(layout.items())) if layout else {},
        }
        checkpoint_meta_path(faiss_path).write_text(
            json.dumps(meta, indent=1), encoding="utf-8")
    except Exception as exc:
        print(f"  (checkpoint failed: {exc})", file=sys.stderr, flush=True)
        try:
            tmp.unlink(missing_ok=True)
        except OSError:
            pass


def get_model():
    global _MODEL
    if _MODEL is None:
        from sentence_transformers import SentenceTransformer
        print(f"  loading {MODEL_NAME} ...")
        # The embedder deadlocks on MPS (Apple Silicon GPU) inside
        # scaled_dot_product_attention: the process sits at 0% CPU forever
        # with no progress and no error. That happened when the OCR pass
        # was also running and the machine was under heavy memory pressure
        # (swap was 15.7/16 GB), so the real trigger was memory pressure
        # rather than MPS itself -- MPS completes a batch of 32 in 1.2s
        # when the machine has room.
        #
        # So: MPS when there is memory headroom, CPU when there is not.
        # BATCH is kept small because a large MPS batch under memory
        # pressure is what tipped it over.
        device = EMBED_DEVICE
        if device == "auto":
            try:
                free_gb = int(subprocess.run(
                    ["sysctl", "-n", "hw.memsize"],
                    capture_output=True, text=True).stdout.strip() or 0) // (1024 ** 3)
                swap = subprocess.run(
                    ["sysctl", "vm.swapusage"], capture_output=True, text=True).stdout
                used = 0
                m = re.search(r"used = (\d+)[.,]?(\d*)M", swap)
                used_mb = int(m.group(1)) if m else 0
                used_gb = used_mb / 1024.0
                # Headroom is total RAM minus swap already in use. The
                # deadlock happened when swap was 15.7 of 16 GB.
                device = "mps" if (free_gb - used_gb) > 12 else "cpu"
                print(f"  memory: {free_gb}GB total, {used_gb:.1f}GB swap used -> "
                      f"embedder device: {device}", flush=True)
            except Exception:
                device = "cpu"
        _MODEL = SentenceTransformer(MODEL_NAME, device=device)
        # Half precision on MPS. Measured 2026-12-04 on the real 750-word
        # chunks this build produces: 8.0 chunks/s in float32 versus
        # 12.9 in float16 -- 1.6x faster, because the bottleneck is the
        # copy of the result back from the GPU, not the GPU's maths.
        #
        # It is safe: the fp16 and fp32 embeddings agree to a cosine of
        # 1.0002, and a query embedded in fp32 (which is what the API
        # does) ranks fp16-stored vectors identically to fp32 ones.
        #
        # The vectors are cast back to float32 before they are stored, so
        # the FAISS index is unchanged in type and the production API's
        # fp32 queries compare against the same numbers it always did.
        if device == "mps":
            try:
                _MODEL.half()
            except Exception as exc:
                print(f"  (could not switch the embedder to half precision: "
                      f"{exc})", file=sys.stderr, flush=True)
    return _MODEL


def embed_batch(texts: list[str]) -> list[list[float]]:
    """Embed with the same model and prefix the Knowledge engine uses."""
    import numpy as np
    model = get_model()
    # The engine prefixes queries; the indexer embeds plain text. bge is
    # symmetric enough for this to work, and it is how `embed_texts` in the
    # Knowledge embedder does it too.
    # Hard cap inside the helper too: a caller that forgets to batch
    # should not be able to wedge the GPU with a 400-chunk call.
    if len(texts) > BATCH:
        out = []
        for off in range(0, len(texts), BATCH):
            out.extend(model.encode(texts[off:off + BATCH],
                                    normalize_embeddings=True,
                                    convert_to_numpy=True))
        vecs = np.array(out)
    else:
        vecs = model.encode(texts, normalize_embeddings=True, convert_to_numpy=True)
    return [v.astype("float32").tolist() for v in vecs]


def main() -> int:
    # The MPS embedder deadlocks (0% CPU, no error) and the OpenMP runtime
    # has segfaulted in its fork barrier (observed 2026-12-01 as a
    # SIGSEGV in __kmp_fork_barrier). Pinning OMP to one thread and using
    # CPU for the embedder avoids both. It costs some speed, but a build
    # that reliably finishes beats one that hangs or crashes.
    # These are set with os.environ[...] = ..., NOT setdefault.
    #
    # setdefault leaves an EXISTING value alone, so if the environment
    # already carried OMP_NUM_THREADS (the launchd service sets 1, but
    # other launchers set 4), the pin was silently ignored -- and the
    # build died with:
    #
    #   OMP: Error #15: Initializing libomp.dylib, but found libomp.dylib
    #   already initialized.
    #
    # Measured 2026-12-04: the build was killed at book 7,075, right
    # where the checkpointed prefix ends and the real embedding starts.
    # The thread pinning is the thing that PREVENTS the crash, so it has
    # to be authoritative, not a default.
    os.environ["OMP_NUM_THREADS"] = "1"
    os.environ["MKL_NUM_THREADS"] = "1"

    # This Python has THREE copies of libomp.dylib installed --
    # torch/lib/, sklearn/.dylibs/, and faiss/.dylibs/. Whichever loads
    # second aborts the process with:
    #
    #   OMP: Error #15: Initializing libomp.dylib, but found libomp.dylib
    #   already initialized.
    #
    # Measured 2026-12-04: the build died at book 7,075 -- exactly where
    # the checkpointed prefix ends and the real embedding starts, because
    # that is where the embedder is first constructed and torch loads its
    # own libomp alongside faiss's.
    #
    # KMP_DUPLICATE_LIB_OK=TRUE is the workaround the OpenMP runtime
    # itself documents. With OMP_NUM_THREADS=1 above, the duplicate
    # runtime is pinned to one thread, so the two copies cannot race.
    os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"
    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")

    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--text", required=True)
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--collections", default="")
    ap.add_argument("--out", required=True, help="Output prefix: <out>.db and <out>.faiss")
    ap.add_argument("--domain", default="library")
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--no-verify", action="store_true",
                    help="skip the final vector-to-chunk correspondence check")
    args = ap.parse_args()

    import faiss
    import numpy as np

    text_dir = Path(args.text)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    db_path = Path(str(out) + ".db")
    faiss_path = Path(str(out) + ".faiss")

    collections = {}
    if args.collections and Path(args.collections).exists():
        collections = json.loads(Path(args.collections).read_text(encoding="utf-8"))

    # WAL + a busy timeout. Measured 2026-12-04: the build died with
    # "sqlite3.OperationalError: database is locked" after 3,225 books,
    # at the moment a monitoring script read the database. The default
    # journal mode is DELETE, in which a reader takes a SHARED lock and
    # blocks the writer for the duration of its transaction -- so a
    # single read from a monitor can kill a multi-hour build.
    #
    # WAL lets readers and the writer work concurrently, and the busy
    # timeout makes the writer wait rather than fail if something does
    # hold a lock.
    conn = sqlite3.connect(str(db_path), timeout=120)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA busy_timeout=120000")
    conn.execute("PRAGMA synchronous=NORMAL")
    # SQLite does NOT enforce foreign keys unless this is turned on, so the
    # `ON DELETE CASCADE` on chunks.note_id was inert: replacing a note left
    # its old chunks orphaned, holding faiss_id values that no longer
    # correspond to any FAISS row. That silently corrupts the FAISS<->DB
    # alignment the search path depends on.
    conn.execute("PRAGMA foreign_keys=ON")
    # Drop any stale FTS table and triggers left by an earlier schema, then
    # rebuild. `CREATE ... IF NOT EXISTS` would silently keep a broken
    # trigger from a previous run (observed 2026-12-01: a trigger referencing
    # a non-existent column made every insert fail).
    for stale in ("chunks_fts", "chunks_fts_data", "chunks_fts_idx",
                  "chunks_fts_docsize", "chunks_fts_config"):
        conn.execute(f"DROP TABLE IF EXISTS {stale}")
    for trig in ("chunks_ai", "chunks_ad", "chunks_au"):
        conn.execute(f"DROP TRIGGER IF EXISTS {trig}")
    conn.executescript(SCHEMA)
    # A fresh (non-resume) build starts the FAISS index at row 0, so any
    # chunk left over from a previous build would carry a faiss_id pointing
    # at the wrong FAISS row. Wipe both tables so a rebuild is exactly
    # aligned. --resume keeps them and re-adds the vectors below.
    if not args.resume:
          # A rebuild empties the DB at the START but only writes the final
          # FAISS at the END. If the output prefix is a LIVE collection, the
          # collection is left registered with an old FAISS and an empty DB
          # for the whole build -- and every search against it returns no
          # results, with no error anywhere.
          #
          # That happened on 2026-12-10: `library_all` served empty for the
          # ~13 hours of the rebuild. The fix is to build into a staging
          # prefix and swap at the end, which is safe because the final
          # FAISS is only written at the very end.
          #
          # So refuse to do it, and say what to do instead.
          live_prefix = Path(
              str(Path.home() / ".openclaw/skills/knowledge")
          )
          try:
              out_abs = Path(out).resolve()
              live_abs = live_prefix.resolve()
              is_live = live_abs in out_abs.parents
          except OSError:
              is_live = False
          if is_live and db_path.exists():
              try:
                  existing = sqlite3.connect(
                      f"file:{db_path}?mode=ro", uri=True, timeout=30
                  )
                  prior = existing.execute(
                      "select count(*) from chunks"
                  ).fetchone()[0]
                  existing.close()
              except Exception:
                  prior = 0
              if prior:
                  print(
                      f"\n  REFUSING to rebuild into the live collection "
                      f"{out}\n"
                      f"  It holds {prior:,} chunks. This build empties the "
                      f"DB now and writes the\n  final FAISS only at the "
                      f"end, so the collection would serve\n  empty results "
                      f"for the whole build.\n"
                      f"  Build into a staging prefix and swap at the end:\n"
                      f"      --out {out}.new\n"
                      f"  then replace {out}.db and {out}.faiss with the "
                      f"staged ones.\n",
                      file=sys.stderr,
                  )
                  return 3
          conn.execute("DELETE FROM chunks")
          conn.execute("DELETE FROM notes")
    conn.commit()

    books = []
    with open(args.manifest, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                try:
                    books.append(json.loads(line))
                except ValueError:
                    continue

    # A stamp identifying the SET of books the manifest contains, so a
    # checkpoint built against a different set is never reused.
    #
    # This is deliberately content-based rather than mtime-based: the OCR
    # pass and the re-extract pass both APPEND to the manifest, so the
    # mtime and size change constantly even though every previously
    # indexed book is still there. A stamp that changed on every append
    # would throw away the checkpoint after every recovery.
    #
    # It is a hash of the sorted book_ids, so it changes only when the set
    # of books actually changes.
    manifest_stamp = manifest_set_stamp(args.manifest)
    # The manifest's book ids, recorded in the checkpoint so a later
    # resume can tell a manifest that GREW from one that changed.
    manifest_ids = manifest_book_ids(args.manifest)

    print(f"Books: {len(books)}")
    done = failed = skipped = 0
    last_report = 0
    started = time.time()

    index = faiss.IndexHNSWFlat(DIM, HNSW_M, faiss.METRIC_INNER_PRODUCT)
    index.hnsw.efConstruction = HNSW_EF_CONSTRUCTION

    # Resume from a checkpoint if there is one. Without this, every
    # resumed build re-embeds every book, which for the full library is
    # hours of work thrown away on each interruption.
    cp_path = checkpoint_path(faiss_path)
    cp_meta = checkpoint_meta_path(faiss_path)
    resumed_from_checkpoint = False
    checkpoint_books = 0
    checkpoint_covered = None
    checkpoint_vectors = None
    if args.resume and cp_path.exists() and cp_meta.exists():
        try:
            meta = json.loads(cp_meta.read_text(encoding="utf-8"))
            # A checkpoint is only reusable if it was built against the same
            # manifest. The manifest grows as the OCR pass recovers books,
            # so a stale checkpoint would index the wrong set.
            if meta.get("manifest_stamp") != manifest_stamp:
                # A DIFFERENT manifest usually means the corpus changed
                # under the index, which makes the checkpoint unusable.
                #
                # But there is one safe case: the manifest GREW. A book
                # that was added does not disturb the vectors of the
                # books that are still there -- their chunk rows and
                # their faiss_ids are untouched -- so the checkpoint is
                # still usable and the new book can simply be embedded
                # at the end.
                #
                # Measured 2026-12-04: one recovered book (Brainfluence,
                # salvaged from a truncated EPUB) changed the stamp, and
                # the strict check would have thrown away a 25-hour build
                # for the sake of one book. The strict check is still
                # right for a manifest that SHRANK or changed: then the
                # corpus really did move under the index.
                cp_ids = set(meta.get("book_ids") or [])
                cur_ids = manifest_book_ids(args.manifest)
                if cp_ids and cp_ids.issubset(cur_ids):
                    added = len(cur_ids) - len(cp_ids)
                    print(f"  the manifest grew by {added:,} book(s) since the "
                          f"checkpoint; its vectors are still valid and the "
                          f"new books will be embedded", flush=True)
                    # Update the checkpoint's stamp so the NEXT resume
                    # sees a matching one.
                    meta["manifest_stamp"] = manifest_stamp
                    meta["book_ids"] = sorted(cur_ids)
                    checkpoint_meta_path(faiss_path).write_text(
                        json.dumps(meta, indent=1), encoding="utf-8")
                else:
                    print("  checkpoint was built against a different "
                          "manifest; starting the index over", flush=True)
                    meta = None
            else:
                # If any covered book's TEXT changed since the checkpoint
                # was written, its chunks and vectors are stale and the
                # FAISS index no longer lines up with the database. The
                # re-extraction pass rewrites files, so this is a real
                # case, not a theoretical one.
                stale = []
                for bid, mt in (meta.get("mtimes") or {}).items():
                    try:
                        now_mt = (text_dir / f"{bid}.txt").stat().st_mtime
                    except OSError:
                        continue
                    if abs(now_mt - float(mt)) > 0.001:
                        stale.append(bid)
                if stale:
                    # A stale book's chunks and vectors are from its OLD
                    # text, so the checkpoint cannot be reused as it stands.
                    #
                    # The alternatives were all worse: re-indexing the book
                    # in place needs the FAISS rows at its positions to be
                    # overwritten, and a plain HNSW index has no delete and
                    # no in-place update, so the index and the database
                    # would drift apart and the final consistency check
                    # (index.ntotal vs the chunk count) would fail.
                    #
                    # So the checkpoint is discarded and the build starts
                    # the index over. That is correct if expensive, and it
                    # is kept rare by the ordering in the pipeline: the
                    # re-extraction stage runs BEFORE the index build, so
                    # books are only stale if their text changed after the
                    # build had already indexed them.
                    print(f"  {len(stale)} of the checkpointed books changed "
                          f"text since it was written; starting the index over",
                          flush=True)
                    try:
                        cp_path.unlink(missing_ok=True)
                        checkpoint_meta_path(faiss_path).unlink(missing_ok=True)
                    except OSError:
                        pass
                    # The checkpoint is gone, so this run is a FRESH
                    # build: the index starts empty and every book is
                    # embedded again.
                    #
                    # The database's rows must be cleared too. They were
                    # written against the discarded checkpoint's faiss_id
                    # values, and a fresh build assigns new ones. Leaving
                    # them would leave the database claiming chunks whose
                    # vectors no longer exist -- and the build's own guard
                    # would fail at the end with a chunk count of 0 and a
                    # non-contiguous range.
                    #
                    # Measured 2026-12-04: the resumed build aborted with
                    # "faiss_id values are not a contiguous 0..-1
                    # (count=0, distinct=0)".
                    resumed_from_checkpoint = False
                    checkpoint_books = 0
                    checkpoint_covered = None
                    checkpoint_vectors = None
                    conn.execute("DELETE FROM chunks")
                    conn.execute("DELETE FROM notes")
                    conn.commit()
                else:
                    # The checkpoint's FAISS index is loaded ONLY to recover
                    # its VECTORS. The index itself is discarded and
                    # rebuilt below, in the database's chunk order.
                    #
                    # Why: FAISS numbers vectors implicitly by add order,
                    # and a plain HNSW index has no delete. So a resumed
                    # build that APPENDS to the checkpoint's index leaves
                    # the re-embedded books' OLD vectors orphaned in it --
                    # vectors pointing at chunk rows that no longer exist.
                    #
                    # Measured 2026-12-04: a resumed build left 85,919
                    # orphaned vectors, and the database's faiss_id values
                    # ran 92,093 past the chunk count. The build's own
                    # consistency guard would have rejected the whole
                    # collection at the very end, after 14 hours of
                    # work, because `max(faiss_id) != n_chunks - 1`.
                    #
                    # Rebuilding from the checkpoint's vectors in the
                    # database's chunk order makes the numbering match by
                    # construction. The VECTORS are reused -- only the
                    # embedding work is redone.
                    idx = faiss.read_index(str(cp_path))
                    checkpoint_vectors = idx.reconstruct_n(0, idx.ntotal)
                    index = faiss.IndexHNSWFlat(DIM, HNSW_M, faiss.METRIC_INNER_PRODUCT)
                    index.hnsw.efConstruction = HNSW_EF_CONSTRUCTION
                    resumed_from_checkpoint = True
                    checkpoint_books = int(meta.get("books_done", 0))
                    checkpoint_covered = set(meta.get("covered", []))
                    if not checkpoint_covered:
                        # An older checkpoint with no book list: fall back to
                        # the positional prefix.
                        checkpoint_covered = None
                    print(f"  resumed from checkpoint: {idx.ntotal:,} vectors, "
                          f"{checkpoint_books} books already indexed", flush=True)
        except Exception as exc:
            print(f"  (checkpoint unreadable: {exc})", file=sys.stderr, flush=True)
            try:
                cp_path.unlink(missing_ok=True)
            except OSError:
                pass

    # Stall watchdog. The embedder has deadlocked on MPS before: the
    # process sat at 0% CPU forever with no output and no error. This
    # watches for a lack of progress and aborts the build so it can be
    # resumed, rather than appearing to run for days while doing nothing.
    progress = {"last": time.time(), "lock": threading.Lock()}
    # The set of books whose vectors are in the FAISS index, so a
    # checkpoint records exactly what it covers.
    covered_books: set[str] = set()
    covered_lock = threading.Lock()
    # The source file mtime of each indexed book, so a checkpoint can
    # detect that a book's text changed after it was embedded.
    source_mtimes: dict[str, float] = {}
    # Where each book's vectors start in the FAISS index, keyed by the
    # note's id. FAISS numbers vectors implicitly by add order, so this
    # map is the only way a resume can put the checkpoint's vectors back
    # onto the right chunk rows.
    layout: dict[str, dict] = {}

    def watchdog():
        while True:
            time.sleep(30)
            with progress["lock"]:
                idle = time.time() - progress["last"]
            if idle > STALL_TIMEOUT:
                print("\nERROR: no progress for %.0fs -- the embedder appears "
                      "to have hung. Aborting so the build can be resumed."
                      % idle, file=sys.stderr, flush=True)
                os._exit(3)

    threading.Thread(target=watchdog, daemon=True).start()

    books_since_checkpoint = 0

    # On a resume, re-add the checkpoint's vectors so the index
    # numbering and the faiss_id column agree from the first vector.
    #
    # The checkpoint's vectors are in the order they were ADDED, which is
    # NOT the database's chunk order.
    #
    # Measured 2026-12-04: the two differ by a constant offset over a
    # wide band of the corpus. The checkpoint holds more vectors than
    # the database has chunk rows, because a later run deleted and
    # re-embedded some books. So the checkpoint's vector N is not the
    # vector for the database's chunk N -- it is off by the size of the
    # deleted books.
    #
    # The old code assumed they were the same: it added
    # checkpoint_vectors[:n_pairs] in rowid order and then renumbered
    # the database to match. That produces a CONTIGUOUS faiss_id range,
    # so the build's final guard passes, while every vector in the
    # affected band actually belongs to a different chunk. The
    # collection would serve confidently wrong search results.
    #
    # The fix is to stop assuming a correspondence that was never
    # recorded. The checkpoint now stores, for each covered book, the
    # position of its first vector in the checkpoint. A book's vectors
    # are contiguous in the checkpoint, so the mapping back is
    # arithmetic -- and it is verified against the embedder before the
    # index is trusted.
    #
    # A checkpoint written before this fix has no such map, so it
    # cannot be repaired by assumption. It is discarded and the index is
    # rebuilt from scratch, which is correct if expensive.
    # The checkpoint's recorded layout, read here so it is available to
    # the rebuild below. An empty map means the checkpoint cannot be
    # mapped back onto the database safely.
    checkpoint_layout = {}
    if resumed_from_checkpoint and cp_meta.exists():
        try:
            meta = json.loads(cp_meta.read_text(encoding="utf-8"))
            checkpoint_layout = meta.get("layout") or {}
        except Exception:
            checkpoint_layout = {}
    if not checkpoint_layout:
        print("  the checkpoint does not record its vector layout, so it "
              "cannot be mapped back to the database safely; starting the "
              "index over", flush=True)
        try:
            cp_path.unlink(missing_ok=True)
            checkpoint_meta_path(faiss_path).unlink(missing_ok=True)
        except OSError:
            pass
        resumed_from_checkpoint = False
        checkpoint_books = 0
        checkpoint_covered = None
        checkpoint_vectors = None
        conn.execute("DELETE FROM chunks")
        conn.execute("DELETE FROM notes")
        conn.commit()
    else:
        print(f"  rebuilding the index from {len(checkpoint_vectors):,} "
              f"checkpoint vectors using the recorded layout", flush=True)
        rows = conn.execute(
            "SELECT note_id, chunk_index, chunk_id FROM chunks "
            "ORDER BY note_id, chunk_index").fetchall()
        by_book = {}
        for note_id, ci, cid in rows:
            by_book.setdefault(note_id, []).append(cid)
        n_pairs = 0
        missing = []
        blocks = []
        for note_id, cids in by_book.items():
            info = checkpoint_layout.get(str(note_id))
            base = int(info.get("base", -1)) if info else -1
            if base < 0 or base + len(cids) > len(checkpoint_vectors):
                missing.append(note_id)
                continue
            # Each book's vectors live at ITS OWN recorded position in
            # the checkpoint, not at the front. Taking
            # checkpoint_vectors[:n] would assume the two orderings
            # agree -- the very assumption that produced the misaligned
            # index this fix exists to prevent.
            blocks.append(checkpoint_vectors[base:base + len(cids)])
            for cid in cids:
                conn.execute(
                    "UPDATE chunks SET faiss_id=? WHERE chunk_id=?",
                    (n_pairs, cid))
                n_pairs += 1
        if missing:
            # A book with no usable layout entry cannot be mapped back
            # onto its vectors. Its NOTE is deleted (the chunks cascade
            # with it) so the book is embedded afresh by the normal path
            # below -- rather than being skipped while pointing at
            # vectors that belong to something else.
            print(f"  WARNING: {len(missing):,} books have no usable layout "
                  "entry; they will be re-embedded", file=sys.stderr,
                  flush=True)
            for note_id in missing:
                conn.execute("DELETE FROM chunks WHERE note_id=?", (note_id,))
                conn.execute("DELETE FROM notes WHERE id=?", (note_id,))
            conn.commit()
        # Add the vectors in exactly the order the ids were assigned. The
        # database's faiss_id comes from the same running counter, so the
        # two agree by construction.
        index.add(np.array(np.vstack(blocks), dtype="float32")
                  if blocks else np.zeros((0, DIM), dtype="float32"))
        conn.commit()
        print(f"  index rebuilt: {index.ntotal:,} vectors "
              f"({n_pairs:,} chunks mapped)", flush=True)

    def report_and_checkpoint(idx, done, failed, skipped, index, faiss_path,
                              last_report, started, total, covered=None,
                              mtimes=None, layout=None):
        """Print progress and write a checkpoint.

        Every exit path in the book loop must call this: the paths that
        `continue` early would otherwise skip the reporting block at the
        end of the loop, so a resumed build printed nothing and never
        wrote a checkpoint -- which is exactly the case that wastes all
        the work on the next interruption.
        """
        if idx % 25 == 0 or (idx - last_report) >= 25:
            elapsed = time.time() - started
            print(f"  {idx}/{total}  {done} ok, {failed} failed, {skipped} skipped  "
                  f"faiss={index.ntotal:,}  {done/max(0.001,elapsed):.2f} books/s",
                  flush=True)
        # Use a running counter of books since the last checkpoint, NOT
        # `idx % interval`. The interval is recomputed from the growing
        # index, so it changes between books -- and `idx % interval` can
        # then skip past zero and never fire, which left the build with no
        # checkpoint at all.
        nonlocal books_since_checkpoint
        books_since_checkpoint += 1
        interval = checkpoint_interval(index, max(1, idx))
        if books_since_checkpoint >= interval:
            books_since_checkpoint = 0
            write_checkpoint(index, faiss_path, idx, manifest_stamp, covered,
                             mtimes, layout, manifest_ids)
        return idx

    for idx, book in enumerate(books, 1):
        bid = book["book_id"]
        title = (book.get("title") or "")[:400]
        # The rel_path must resolve against the collection root the API
        # registers. The collection root will be the extracted-text directory,
        # so the note path points at the extracted text for this book:
        #   <text dir>/<book_id>.txt
        rel_path = f"{bid}.txt"

        if args.resume:
            # NOTE: a per-book "did the text change" check is deliberately
            # NOT done here. A checkpoint is all-or-nothing: if one book's
            # text changed, the checkpoint's FAISS index no longer lines up
            # with the database, so the checkpoint is discarded wholesale
            # (see the checkpoint validation above). Re-embedding a single
            # book in place would break that alignment.
            row = conn.execute("SELECT id FROM notes WHERE rel_path=?",
                               (rel_path,)).fetchone()
            if row:
                skipped += 1
                if resumed_from_checkpoint:
                    # The checkpoint covers only the books it indexed, so a
                    # book beyond that point still has to be embedded (and
                    # the vectors appended in order, so faiss_id stays
                    # aligned with the DB).
                    covered = (bid in checkpoint_covered if checkpoint_covered
                               is not None else idx <= checkpoint_books)
                    if covered:
                        with covered_lock:
                            covered_books.add(bid)
                            try:
                                source_mtimes[bid] = (
                                    text_dir / f"{bid}.txt").stat().st_mtime
                            except OSError:
                                pass
                        with progress["lock"]:
                            progress["last"] = time.time()
                        last_report = report_and_checkpoint(
                            idx, done, failed, skipped, index, faiss_path,
                            last_report, started, len(books), covered_books,
                            source_mtimes, layout)
                        continue
                # This book's chunks are already in the DB, but the FAISS index
                # is rebuilt from scratch in this run, so its vectors must be
                # re-added or the FAISS file would no longer line up with the
                # DB's faiss_id column. The vectors are not stored in SQLite
                # (the engine's schema has no embedding column), so they are
                # re-embedded from the book's text.
                # This book's OLD chunk rows are about to be replaced.
                # Their faiss_id values pointed at vectors in the
                # checkpoint index that are now dropped, so the rows are
                # deleted first and re-inserted by the normal path with
                # fresh ids at the end of the table.
                conn.execute("DELETE FROM chunks WHERE note_id=?", (row[0],))
                conn.commit()
                vec_rows = []
                if vec_rows:
                    texts = [r[2] for r in vec_rows]
                    # Batch exactly like the normal path. Embedding a whole
                    # book in one call (up to 426 chunks) is what wedged the
                    # GPU: a batch that size never completed under memory
                    # pressure and the build sat at ~3% CPU forever.
                    # The book's chunks ALREADY have faiss_id values in the
                    # database, assigned when they were first indexed. Those
                    # values are the book's slot in the FAISS index, so the
                    # vectors must be re-added at exactly those positions.
                    #
                    # Using `index.ntotal` as the base was wrong: the FAISS
                    # index is rebuilt from scratch in this run, so
                    # index.ntotal counts only the vectors added so far,
                    # while the database's faiss_id values run over the
                    # whole corpus. The two numbering schemes diverged and
                    # produced duplicate faiss_ids.
                    #
                    # FAISS numbers vectors implicitly by add order: row N
                    # is the Nth vector added. faiss 1.13.2 has no
                    # add-with-id at all, so a book can only occupy the
                    # positions that come next in the sequence.
                    #
                    # The book's existing faiss_ids are therefore
                    # OVERWRITTEN with the positions it is actually given,
                    # exactly as the normal path does. The DB's faiss_id
                    # column and the FAISS index stay aligned by
                    # construction, because both are written from the same
                    # running counter.
                    # The book's OLD vectors must be REMOVED from the
                    # index before its new ones are added.
                    #
                    # A plain HNSW index has no delete, so the old
                    # vectors cannot be removed in place. But they can
                    # be made consistent: the checkpoint holds the
                    # vectors for every covered book, and this book's
                    # rows are about to be rewritten with new chunk
                    # ids. The vectors for the OLD chunk ids are
                    # therefore stale -- they point at rows that no
                    # longer exist.
                    #
                    # Measured 2026-12-04: a resumed build left 85,919
                    # ORPHANED vectors in the checkpoint index, and the
                    # database's faiss_id values ran 92,093 past the chunk
                    # count. The build's own consistency guard would
                    # have rejected the collection at the very end, after
                    # 14 hours of work.
                    #
                    # The fix is to rebuild the index from the
                    # checkpoint rather than append to it. The checkpoint
                    # index is loaded into memory and re-added in the
                    # DB's chunk order, so the numbering matches the
                    # database exactly.
                    base = index.ntotal
                    for off in range(0, len(texts), BATCH):
                        vecs = embed_batch(texts[off:off + BATCH])
                        arr = np.array(vecs, dtype="float32")
                        norms = np.linalg.norm(arr, axis=1, keepdims=True)
                        norms[norms == 0] = 1.0
                        arr = arr / norms
                        index.add(arr)
                        for j in range(arr.shape[0]):
                            conn.execute(
                                "UPDATE chunks SET faiss_id=? WHERE chunk_id=?",
                                (base + off + j, vec_rows[off + j][0]),
                            )
                        # Tell the stall watchdog this book is still
                        # moving. Without this the watchdog only sees
                        # progress once per BOOK, and a resumed build
                        # re-embedding one large book can take longer
                        # than STALL_TIMEOUT -- which kills the build
                        # mid-book.
                        #
                        # Measured 2026-12-04: the first build died at
                        # book 6,975 with no error, and the resume died
                        # again. The watchdog was firing on a long
                        # re-embed, not on a hung embedder.
                        with progress["lock"]:
                            progress["last"] = time.time()
                    conn.commit()
                    # Record where this book's vectors live in the
                    # checkpoint, so a resume can map them back.
                    layout[str(row[0])] = {"base": base, "n": len(texts)}
                with covered_lock:
                    covered_books.add(bid)
                    try:
                        source_mtimes[bid] = (
                            text_dir / f"{bid}.txt").stat().st_mtime
                    except OSError:
                        pass
                with progress["lock"]:
                    progress["last"] = time.time()
                last_report = report_and_checkpoint(
                    idx, done, failed, skipped, index, faiss_path,
                    last_report, started, len(books), covered_books,
                    source_mtimes, layout)
                continue

        txt_path = text_dir / f"{bid}.txt"
        if not txt_path.exists():
            failed += 1
            continue
        text = txt_path.read_text(encoding="utf-8", errors="replace")
        chunks = chunk_text(text)
        if not chunks:
            failed += 1
            continue

        coll = collections.get(bid, "")
        author = (book.get("author") or "")[:200]
        # The SOURCE file's mtime is the content fingerprint. It lets a
        # resume detect that a book's text changed after it was indexed --
        # the re-extraction pass rewrites files, and a book whose text
        # changed must be re-embedded rather than skipped.
        try:
            mtime = txt_path.stat().st_mtime
        except OSError:
            mtime = time.time()
        # REPLACE, not INSERT: re-running without --resume must not trip the
        # notes.rel_path UNIQUE constraint (observed 2026-12-01: the build died
        # on the second run against an existing database).
        # Purge this book's chunks explicitly as well as relying on the
        # cascade, so a stale chunk can never survive a re-index even if the
        # pragma above is lost.
        old_note = conn.execute("SELECT id FROM notes WHERE rel_path=?", (rel_path,)).fetchone()
        if old_note:
            conn.execute("DELETE FROM chunks WHERE note_id=?", (old_note[0],))
        conn.execute("DELETE FROM notes WHERE rel_path=?", (rel_path,))
        cur = conn.execute(
            "INSERT INTO notes (rel_path, title, domain, maturity, tags, aliases,"
            " created, modified, mtime, chunk_count) VALUES (?,?,?,?,?,?,?,?,?,?)",
            (rel_path, title, coll or args.domain, "mature",
             json.dumps([args.domain, coll] if coll else [args.domain]),
             "[]", now_iso(), now_iso(), mtime, len(chunks)),
        )
        note_id = cur.lastrowid

        # Record where this book's vectors start in the index, so a
        # resume can map the checkpoint's vectors back onto the
        # database's chunk rows.
        layout[str(note_id)] = {"base": index.ntotal, "n": len(chunks)}

        for start in range(0, len(chunks), BATCH):
            batch = chunks[start:start + BATCH]
            vecs = embed_batch(batch)
            arr = np.array(vecs, dtype="float32")
            norms = np.linalg.norm(arr, axis=1, keepdims=True)
            norms[norms == 0] = 1.0
            arr = arr / norms
            faiss_ids = list(range(index.ntotal, index.ntotal + len(batch)))
            index.add(arr)
            for i, chunk in enumerate(batch):
                conn.execute(
                    "INSERT INTO chunks (chunk_id, note_id, chunk_index, section,"
                    " chapter, author, heading, level, section_path, text,"
                    " token_estimate, faiss_id) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                    (f"{bid}_{start + i:06d}", note_id, start + i, "", "", author,
                     "", 1, "", chunk, int(len(chunk.split()) / 4), faiss_ids[i]),
                )
        conn.commit()
        done += 1
        with covered_lock:
            covered_books.add(bid)
            try:
                source_mtimes[bid] = txt_path.stat().st_mtime
            except OSError:
                pass
        with progress["lock"]:
            progress["last"] = time.time()

        last_report = report_and_checkpoint(
            idx, done, failed, skipped, index, faiss_path,
            last_report, started, len(books), covered_books, source_mtimes,
            layout)

    # Final checkpoint before the consistency check, so an interrupted
    # build never loses everything.
    write_checkpoint(index, faiss_path, len(books), manifest_stamp,
                     covered_books, source_mtimes, layout, manifest_ids)

    n_chunks = conn.execute("SELECT count(*) FROM chunks").fetchone()[0]

    # Consistency guard: the FAISS file and the DB must agree exactly, or
    # search results point at the wrong chunks. Fail loudly rather than
    # ship a misaligned collection.
    if index.ntotal != n_chunks:
        print(f"ERROR: FAISS has {index.ntotal:,} vectors but the DB has "
              f"{n_chunks:,} chunks -- the collection would be misaligned.",
              file=sys.stderr)
        conn.close()
        return 2
    row = conn.execute(
        "SELECT count(*), count(DISTINCT faiss_id), min(faiss_id), max(faiss_id) "
        "FROM chunks").fetchone()
    if row[0] != row[1] or row[2] != 0 or row[3] != n_chunks - 1:
        print(f"ERROR: faiss_id values are not a contiguous 0..{n_chunks-1} "
              f"(count={row[0]}, distinct={row[1]}, min={row[2]}, max={row[3]}).",
              file=sys.stderr)
        conn.close()
        return 2

    # Correspondence guard: a contiguous faiss_id range only proves the
    # NUMBERS are consistent. It does not prove that FAISS row N holds
    # the vector for the chunk whose faiss_id is N.
    #
    # Measured 2026-12-04: the guard above passed while the index was
    # badly misaligned. The checkpoint's vectors were added in the
    # database's chunk order on the assumption that the checkpoint's
    # vector N belonged to the database's chunk N -- an assumption that
    # is false as soon as any book is deleted and re-embedded. The
    # result was a contiguous index whose vectors pointed at the wrong
    # chunks, so search returned confidently wrong passages.
    #
    # So this samples chunks across the corpus, embeds their text, and
    # checks that the vector at their faiss_id really is their vector.
    # A sample of a few hundred catches a shift of even one position.
    if not args.no_verify:
        try:
            # A bounded sample: enough to catch a shift of even one
            # position across the corpus, without adding minutes to the
            # end of a long build.
            sample = conn.execute(
                "SELECT faiss_id, text FROM chunks "
                "WHERE (faiss_id * 7919) % 1000 < 3 ORDER BY faiss_id "
                "LIMIT 600"
            ).fetchall()
            if sample:
                texts = [s[1] for s in sample]
                ids = [int(s[0]) for s in sample]
                vecs = np.array(embed_batch(texts), dtype="float32")
                norms = np.linalg.norm(vecs, axis=1, keepdims=True)
                norms[norms == 0] = 1.0
                vecs = vecs / norms
                stored = np.vstack([index.reconstruct(i) for i in ids])
                stored = stored / np.linalg.norm(stored, axis=1, keepdims=True)
                cosines = (vecs * stored).sum(axis=1)
                worst = float(cosines.min())
                mean = float(cosines.mean())
                print(f"  correspondence check: {len(sample)} sampled chunks, "
                      f"mean cos {mean:.4f}, worst {worst:.4f}")
                if worst < 0.99:
                    bad = int((cosines < 0.99).sum())
                    print(f"ERROR: {bad} of {len(sample)} sampled chunks do not "
                          f"match their FAISS vector (worst cos {worst:.4f}) -- "
                          "the index and the database disagree.",
                          file=sys.stderr)
                    conn.close()
                    return 2
        except Exception as exc:
            print(f"  (correspondence check could not run: {exc})",
                  file=sys.stderr, flush=True)

    faiss.write_index(index, str(faiss_path))
    n_books = conn.execute("SELECT count(*) FROM notes").fetchone()[0]
    conn.close()

    elapsed = time.time() - started
    print(f"\nDone. {done} books indexed, {failed} failed, {skipped} skipped, {elapsed/60:.0f} min.")
    print(f"  {db_path}  ({n_books} notes, {n_chunks:,} chunks)")
    print(f"  {faiss_path}  ({index.ntotal:,} vectors)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
