#!/usr/bin/env python3
"""
map_collections.py — attach the library's collections to the new full index.

The full-library index (`ebooks.db`) is built from the NAS manifest, whose
`path` values are NAS paths (`/volume2/library/Books/...`). The library
(`library.db`) holds the same books keyed by their **Mac SMB mount** path
(`/Volumes/library/Books/...`), along with the collection each book was
assigned.

So the two are joined on the path, with the NAS volume prefix swapped for
the Mac mount prefix. That produces a `book_id -> collection` mapping that
`embed_index.py --collections` consumes, so the index can be filtered by
collection (academic, politics, fiction, ...) rather than being one
undifferentiated pile.

Output: JSON mapping {book_id: collection}.

Usage:
    ./map_collections.py --manifest ~/Documents/EbookLibrary/index/text/_manifest.jsonl \
        --out /Volumes/library/index/collections.json
"""

import argparse
import json
import re
import sqlite3
import sys
from collections import Counter
from pathlib import Path

LIBRARY_DB = Path.home() / "Documents/EbookLibrary/library.db"

# NAS path prefix -> Mac mount prefix
NAS_PREFIX = "/volume2/library/Books"
MAC_PREFIX = "/Volumes/library/Books"
NAS_CALIBRE = "/volume2/documents/icloud-drive/Drive/Calibre Library/Main Library"
MAC_CALIBRE = "/Volumes/documents/icloud-drive/Drive/Calibre Library/Main Library"


def to_mac_path(nas_path: str) -> str:
    if nas_path.startswith(NAS_CALIBRE):
        return MAC_CALIBRE + nas_path[len(NAS_CALIBRE):]
    if nas_path.startswith(NAS_PREFIX):
        return MAC_PREFIX + nas_path[len(NAS_PREFIX):]
    return nas_path


def norm_title(text: str) -> str:
    """Normalise a title for matching: lowercase, alphanumeric only."""
    text = re.sub(r"\s*[\(\[]\s*(z-?library|libgen|uploaded|ocr)[^\)\]]*[\)\]]?", " ", text or "")
    text = text.replace("_", " ").replace("+", " ")
    return re.sub(r"[^a-z0-9]", "", text.lower())


def title_core(text: str) -> str:
    """A looser key: strip leading ISBN/publisher noise and a trailing year.

    The library's title usually comes from the ebook's internal metadata
    ("University Press The Cambridge Companion to Rawls Nov") while the
    manifest's comes from the filename
    ("0521657067.Cambridge.University.Press.The.Cambridge.Companion.to.Rawls.Nov.2002"),
    so the strict keys differ even though it is the same book.
    """
    key = norm_title(text)
    key = re.sub(r"^\d{9,13}", "", key)
    for publisher in ("cambridgeuniversitypress", "universitypress", "oxforduniversitypress",
                      "routledge", "harvarduniversitypress", "princetonuniversitypress"):
        key = key.replace(publisher, "")
    key = re.sub(r"(19|20)\d{2}$", "", key)
    key = re.sub(r"(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)$", "", key)
    return key


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--library", default=str(LIBRARY_DB))
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    if not Path(args.library).exists():
        print(f"missing library {args.library}", file=sys.stderr)
        return 1

    lib = sqlite3.connect(f"file:{args.library}?mode=ro", uri=True)
    by_path = {}
    # Fallback index on the normalised title: the same book can live in two
    # folders (e.g. "Leftist Bookshelf/..." and "Anti-Authoritarian Politics
    # Books/..."), and the manifest may hold the copy the library deduped away.
    by_title: dict[str, list[str]] = {}
    by_core: dict[str, list[str]] = {}
    for path, coll, title in lib.execute("SELECT path, collection, title FROM books"):
        by_path[path] = coll
        by_title.setdefault(norm_title(title), []).append(coll)
        core = title_core(title)
        if core:
            by_core.setdefault(core, []).append(coll)
    lib.close()
    print(f"library books: {len(by_path)}")

    mapping = {}
    unmatched = []
    via_title = 0
    total = 0
    with open(args.manifest, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except ValueError:
                continue
            total += 1
            mac = to_mac_path(rec.get("path", ""))
            coll = by_path.get(mac)
            if not coll:
                # Fall back to the manifest's own title, first strict, then
                # with publisher/ISBN/year noise stripped.
                key = norm_title(rec.get("title", ""))
                candidates = by_title.get(key)
                if not candidates:
                    core = title_core(rec.get("title", ""))
                    candidates = by_core.get(core) if core else None
                if candidates:
                    coll = Counter(candidates).most_common(1)[0][0]
                    via_title += 1
            if coll:
                mapping[rec["book_id"]] = coll
            else:
                unmatched.append(rec.get("path", ""))

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(mapping, indent=0), encoding="utf-8")

    print(f"manifest records: {total}")
    print(f"mapped:           {len(mapping)}  (by path: {len(mapping)-via_title}, by title: {via_title})")
    print(f"unmatched:        {len(unmatched)}")
    for p in unmatched[:5]:
        print(f"   {p}")
    print()
    print("By collection:")
    for coll, n in Counter(mapping.values()).most_common():
        print(f"  {n:>5}  {coll}")
    print(f"\nWritten: {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
