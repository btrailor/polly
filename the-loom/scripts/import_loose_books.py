#!/usr/bin/env python3
"""
import_loose_books.py — inventory and stage the loose ebook collection.

`/Volumes/library/Books/` holds a large ebook collection that is NOT a Calibre
library: no metadata.db, files grouped by topic folder, and substantial
cross-folder duplication (measured 2026-12-01: 9,862 files -> 8,768 unique
titles, 1,094 redundant copies across folders like
"Anti-Authoritarian Politics Books" and "Leftist Bookshelf").

The Loom corpus is Calibre-shaped: every book needs a `meta.json` and lives in
`index/extracted/<book_id>/`. This script bridges the two:

  --inventory   Report what is there: file counts, duplicates, overlap with the
                existing corpus, and the projected cost of ingesting it.
  --stage <dir> Copy books from the loose collection into the Loom extraction
                layout, writing the meta.json the pipeline needs. Does NOT
                chunk or embed — run add-book.sh afterwards.

Staging is separate from ingestion on purpose. Staging 8,768 books is a long
copy over SMB; chunking and embedding them adds ~1.94M chunks and ~14 GB.
Both are resumable, but they are separate decisions.

Duplicate handling: when the same normalised title appears more than once, the
best copy is chosen (EPUB > PDF > MOBI, then shortest path) and the rest are
recorded in the manifest as skipped duplicates. Normalisation strips the
"(Z-Library)" style suffixes and flattens "_" and "+" that different folders
use interchangeably.
"""

import argparse
import json
import os
import re
import shutil
import sys
import unicodedata
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
INDEX_DIR = PROJECT_DIR / "index"
EXTRACTED_DIR = INDEX_DIR / "extracted"
DB_PATH = INDEX_DIR / "loom-rag.db"

LOOSE_ROOT = Path("/Volumes/library/Books")
FORMATS = (".epub", ".pdf", ".mobi", ".azw3")
FORMAT_PRIORITY = {".epub": 0, ".pdf": 1, ".azw3": 2, ".mobi": 3}


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def normalise_title(path: Path) -> str:
    """Reduce a filename to a comparable title key."""
    stem = path.stem
    # Strip trailing provenance tags: (Z-Library), [Libgen], (Uploaded) ...
    stem = re.sub(r"\s*[\(\[]\s*(z-?library|libgen|uploaded|ocr)[^\)\]]*[\)\]]?", " ", stem, flags=re.I)
    stem = re.sub(r"\s*[-–]\s*(retitled?|re-?authored?)\s*$", " ", stem, flags=re.I)
    # Folders use "_" and "+" where filenames use spaces.
    stem = stem.replace("_", " ").replace("+", " ")
    stem = unicodedata.normalize("NFKD", stem)
    stem = "".join(c for c in stem if not unicodedata.combining(c))
    return re.sub(r"[^\w ]", " ", stem.lower()).split()


def title_key(path: Path) -> str:
    return " ".join(normalise_title(path))


def scan_loose(root: Path) -> list[Path]:
    if not root.exists():
        return []
    found = []
    for dirpath, _dirnames, filenames in os.walk(root):
        for name in filenames:
            if name.lower().endswith(FORMATS):
                found.append(Path(dirpath) / name)
    return found


def pick_best(paths: list[Path]) -> Path:
    """Prefer EPUB, then PDF, then shortest path (stable tiebreak)."""
    return sorted(
        paths,
        key=lambda p: (FORMAT_PRIORITY.get(p.suffix.lower(), 9), len(str(p)), str(p)),
    )[0]


def load_corpus_titles() -> set[str]:
    import sqlite3

    if not DB_PATH.exists():
        return set()
    conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    try:
        rows = conn.execute("SELECT title FROM books").fetchall()
    except sqlite3.Error:
        return set()
    finally:
        conn.close()
    keys = set()
    for (title,) in rows:
        if not title:
            continue
        p = Path(f"{title}.x")
        keys.add(" ".join(normalise_title(p)))
    return keys


def cmd_inventory(args) -> int:
    root = Path(args.root)
    files = scan_loose(root)
    if not files:
        print(f"No ebook files found under {root}")
        return 1

    by_key = defaultdict(list)
    for p in files:
        by_key[title_key(p)].append(p)

    dup_groups = {k: v for k, v in by_key.items() if len(v) > 1}
    redundant = sum(len(v) - 1 for v in dup_groups.values())
    unique = len(by_key)

    corpus_titles = load_corpus_titles()
    already = sorted(k for k in by_key if k in corpus_titles)
    new_books = unique - len(already)

    ext_counts = Counter(p.suffix.lower() for p in files)
    topic_counts = Counter()
    for p in files:
        try:
            topic_counts[p.relative_to(root).parts[0]] += 1
        except ValueError:
            topic_counts["(other)"] += 1

    print(f"Source: {root}")
    print(f"  files found          : {len(files)}")
    for ext, n in ext_counts.most_common():
        print(f"      {ext:8} {n:>6}")
    print(f"  unique titles        : {unique}")
    print(f"  duplicate groups     : {len(dup_groups)}  ({redundant} redundant files)")
    print(f"  already in corpus    : {len(already)}")
    print(f"  NEW to ingest        : {new_books}")
    print()
    print("  by topic folder:")
    for topic, n in topic_counts.most_common():
        print(f"      {n:>6}  {topic}")
    print()

    avg_chunks = 221
    est_chunks = new_books * avg_chunks
    print("  projected cost if fully ingested:")
    print(f"      chunks        ~{est_chunks:,.0f}  ({est_chunks / 71_318:.0f}x current corpus)")
    print(f"      embeddings    ~{est_chunks * 768 * 4 / 1073741824:.1f} GB")
    print(f"      extracted text~{est_chunks * 750 * 6 / 1073741824:.1f} GB")
    print(f"      disk free     {shutil.disk_usage(root).free / 1073741824:.0f} GB")
    print()

    if args.report:
        manifest = {
            "generated_at": now_iso(),
            "source_root": str(root),
            "files_found": len(files),
            "unique_titles": unique,
            "duplicate_groups": len(dup_groups),
            "redundant_files": redundant,
            "already_in_corpus": len(already),
            "new_to_ingest": new_books,
            "duplicates": {
                k: [str(p) for p in v] for k, v in dup_groups.items()
            },
            "selected": {
                k: str(pick_best(v)) for k, v in by_key.items()
            },
        }
        out = Path(args.report)
        out.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"  manifest written: {out}")
    return 0


def cmd_stage(args) -> int:
    root = Path(args.root)
    files = scan_loose(root)
    if not files:
        print(f"No ebook files found under {root}")
        return 1

    by_key = defaultdict(list)
    for p in files:
        by_key[title_key(p)].append(p)

    corpus_titles = load_corpus_titles()
    already = {k for k in by_key if k in corpus_titles}

    # Deterministic book_id: "loose_<short hash>" keeps ids stable across runs
    # and avoids the case-insensitivity collisions that affect the inbox ids.
    import hashlib

    staged = 0
    skipped_dup = 0
    skipped_corpus = 0
    copied_bytes = 0

    targets = [
        (k, v) for k, v in sorted(by_key.items())
        if k not in already
    ]

    for idx, (key, group) in enumerate(targets, 1):
        if len(group) > 1:
            skipped_dup += len(group) - 1
        src = pick_best(group)

        digest = hashlib.sha1(str(src).encode("utf-8")).hexdigest()[:8]
        book_id = f"loose_{digest}"
        dest_dir = EXTRACTED_DIR / book_id
        dest_file = dest_dir / f"book{src.suffix.lower()}"

        if (dest_dir / "meta.json").exists():
            continue  # already staged

        try:
            dest_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dest_file)
        except OSError as e:
            print(f"  [fail] {src.name}: {e}", file=sys.stderr)
            continue

        meta = {
            "book_id": book_id,
            "title": src.stem,
            "author": "Unknown",
            "format": src.suffix.lower().lstrip(".").upper(),
            "source_path": str(src),
            "calibre_path": "",
            "extracted_path": str(dest_dir),
            "extraction_method": "",
            "extraction_date": None,
            "warnings": "",
            "chapters": [],
            "staged_at": now_iso(),
        }
        (dest_dir / "meta.json").write_text(
            json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        staged += 1
        copied_bytes += dest_file.stat().st_size

        if idx % 25 == 0:
            print(
                f"  staged {idx}/{len(targets)} "
                f"({copied_bytes / 1073741824:.2f} GB copied)",
                flush=True,
            )

    print()
    print(f"Staged {staged} book(s) into {EXTRACTED_DIR}")
    print(f"  skipped (already in corpus) : {len(already)}")
    print(f"  skipped (duplicate titles)  : {skipped_dup}")
    print(f"  bytes copied                : {copied_bytes / 1073741824:.2f} GB")
    print()
    print("Staged books have a meta.json but no full.txt yet.")
    print("Next: run ./add-book.sh --from-inbox  (extract -> chunk -> embed -> classify -> bridge)")
    print("or the Loom Index Update cron, which will pick them up.")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--inventory", action="store_true", help="Report on the loose collection")
    ap.add_argument("--stage", action="store_true", help="Stage books into the Loom extraction layout")
    ap.add_argument("--root", default=str(LOOSE_ROOT), help="Source directory")
    ap.add_argument("--report", default="", help="Write a JSON manifest to this path")
    args = ap.parse_args()

    if args.inventory:
        return cmd_inventory(args)
    if args.stage:
        return cmd_stage(args)
    ap.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())
