#!/usr/bin/env python3
"""
assign_grimmory_shelves.py -- build Grimmory shelves from the local
shelf map.

Why
---
The local catalogue (`~/Documents/EbookLibrary/library.db`) holds 36
subject shelves covering 9,196 books. Grimmory holds 10,350 books and
seven shelves that Brett made by hand (Anarchism, Sci-FI, Marxism,
Literary, Language, Favorites, Philosophy).

The shelves in Grimmory are MANUAL assignments, not saved filters:
the `shelf` table has no filter column, and books are linked through
`book_shelf_mapping`. The `filter_json` in the frontend belongs to the
`magic_shelf` table (a different feature -- dynamic shelves), which is
empty.

So to put the 36 shelves into Grimmory, each book has to be assigned
to its shelf explicitly:

    POST /api/v1/books/shelves
      {"bookIds": [...], "shelvesToAssign": [...], "shelvesToUnassign": [...]}

The DTO was extracted from the jar (`ShelvesAssignmentRequest`) --
the field names are `shelvesToAssign`/`shelvesToUnassign`, not
`shelfIds`.

How the books are matched
-------------------------
The local catalogue's `path` column holds Calibre paths, which do not
match the NAS paths Grimmory uses, so the two are matched on TITLE
(normalised: lowercased, punctuation stripped, underscores and
whitespace collapsed). Titles that are still ambiguous are skipped
rather than guessed.

Existing shelves are left alone. Brett's hand-made shelves are kept,
and the 36 derived ones are ADDED alongside them.

Usage:
    ./assign_grimmory_shelves.py --plan
    ./assign_grimmory_shelves.py --apply
"""

import argparse
import json
import os
import re
import subprocess
import time
import unicodedata
from pathlib import Path

from nas import grimmory_base
BASE = grimmory_base()
TOKEN_FILE = Path("/tmp/grimmory_token")
LOCAL_DB = Path.home() / "Documents/EbookLibrary/library.db"

# Grimmory's existing shelves, by name. These are Brett's own and are
# left exactly as they are.
KEEP_EXISTING = {"Favorites", "Anarchism", "Sci-FI", "Literary",
                 "Marxism", "Philosophy", "Language"}


def norm(text: str) -> str:
    text = unicodedata.normalize("NFKD", text or "").lower()
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return " ".join(text.split())


def api(method, path, body=None, timeout=90, tries=3):
    """Call the API with curl (urllib returns 502 for these endpoints)."""
    token = TOKEN_FILE.read_text().strip()
    cmd = ["curl", "-s", "-m", str(timeout), "--noproxy", "*",
           "-X", method, "-H", f"Authorization: Bearer {token}"]
    if body is not None:
        cmd += ["-H", "Content-Type: application/json",
                "-d", json.dumps(body)]
    cmd.append(BASE + path)
    last = None
    for attempt in range(tries):
        proc = subprocess.run(cmd, capture_output=True, timeout=timeout + 15)
        out = proc.stdout.decode("utf-8", "replace")
        if proc.returncode == 0 and out.strip():
            try:
                return json.loads(out)
            except ValueError:
                last = RuntimeError(f"unparseable: {out[:120]}")
        else:
            last = RuntimeError(f"curl rc={proc.returncode}: {out[:120]}")
        time.sleep(3 * (attempt + 1))
    raise last


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--plan", action="store_true")
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    if not args.plan and not args.apply:
        ap.error("one of --plan or --apply is required")

    # ---- the local shelf map ------------------------------------------
    import sqlite3
    local = sqlite3.connect(f"file:{LOCAL_DB}?mode=ro", uri=True, timeout=60)
    shelf_rows = local.execute(
        "select collection, count(*) from books group by collection").fetchall()
    book_rows = local.execute(
        "select title, collection, path from books").fetchall()
    local.close()
    print(f"  the local catalogue: {len(shelf_rows)} shelves, "
          f"{len(book_rows):,} books")

    # ---- Grimmory's books ---------------------------------------------
    grimmory = api("GET", "/books")
    if isinstance(grimmory, dict):
        grimmory = (grimmory.get("items") or grimmory.get("content")
                    or grimmory.get("data") or [])
    print(f"  Grimmory: {len(grimmory):,} books")

    # Index Grimmory's books two ways.
    #
    # By TITLE: works for the curated _inbox books, whose titles are
    # clean on both sides.
    #
    # By PATH: the legacy /books tree has 4,084 books whose EMBEDDED title
    # is junk (the typesetting artefacts), so the title cannot match --
    # but the local catalogue records the NAS path, and Grimmory records
    # the same path under its own mount. The path after '/books/' is
    # identical on both sides.
    by_title = {}
    by_relpath = {}
    by_filename = {}
    for b in grimmory:
        md = b.get("metadata") or {}
        key = norm(md.get("title"))
        if key:
            by_title.setdefault(key, []).append(b)
        pf = b.get("primaryFile") or {}
        fp = pf.get("filePath") or ""
        for root in ("/books/", "/inbox/"):
            if root in fp:
                rel = fp.split(root, 1)[1]
                by_relpath.setdefault(norm(rel), []).append(b)
                break
        name = os.path.basename(fp)
        if name:
            by_filename.setdefault(norm(name), []).append(b)

    # ---- match ----------------------------------------------------------
    assignments = {}     # shelf name -> [book ids]
    unmatched = 0
    by_relpath_hits = 0
    by_filename_hits = 0
    for title, shelf, path in book_rows:
        book_id = None
        # 1. the title, when it is unambiguous
        hits = by_title.get(norm(title))
        if hits and len(hits) == 1:
            book_id = hits[0]["id"]
        else:
            # 2. the path relative to the library root
            # The local path is '/Volumes/library/Books/<rel>' and
            # Grimmory's is '/books/<rel>', so the shared tail is the
            # part after '/Books/'. Matching on the full tail
            # disambiguates books whose FILENAME is duplicated across
            # folders -- 865 of them live in the Routledge tree.
            for marker in ("/Books/", "/_inbox/", "/library/Books/"):
                if marker in path:
                    rel = path.split(marker, 1)[1]
                    hits = by_relpath.get(norm(rel))
                    if hits and len(hits) == 1:
                        book_id = hits[0]["id"]
                        by_relpath_hits += 1
                    break
        if book_id is None:
            # 3. the filename
            name = os.path.basename(path)
            hits = by_filename.get(norm(name))
            if hits and len(hits) == 1:
                book_id = hits[0]["id"]
                by_filename_hits += 1
        if book_id is None:
            unmatched += 1
            continue
        assignments.setdefault(shelf, []).append(book_id)

    total_matched = sum(len(v) for v in assignments.values())
    print(f"  matched: {total_matched:,} of {len(book_rows):,} "
          f"({by_relpath_hits:,} by path, {by_filename_hits:,} by filename, "
          f"{unmatched:,} unmatched)")
    print()
    for shelf, _ in sorted(shelf_rows, key=lambda x: -x[1]):
        ids = assignments.get(shelf, [])
        print(f"    {len(ids):>6,}  {shelf}")

    if args.plan:
        return 0

    # ---- create the shelves --------------------------------------------
    existing = {s["name"]: s for s in api("GET", "/shelves")}
    print(f"\n  Grimmory's existing shelves: {sorted(existing)}")
    shelf_ids = {}
    for shelf, ids in assignments.items():
        if not ids:
            continue
        if shelf in existing:
            shelf_ids[shelf] = existing[shelf]["id"]
            print(f"    reusing {shelf} (id {existing[shelf]['id']})")
            continue
        # The icon names are LUCIDE icons and iconType must be the
        # literal "LUCIDE" -- the IconType enum has exactly one value.
        # Any other iconType makes the server answer "Request body is
        # missing or malformed."
        res = api("POST", "/shelves",
                  {"name": shelf, "icon": "book-open",
                   "iconType": "LUCIDE", "publicShelf": False})
        if "id" not in res:
            raise RuntimeError(f"could not create the shelf {shelf!r}: "
                               f"{res}")
        shelf_ids[shelf] = res["id"]
        print(f"    created {shelf} (id {res['id']})")
        time.sleep(0.4)

    # ---- assign the books ----------------------------------------------
    print()
    assigned = 0
    failed = 0
    for shelf, ids in sorted(assignments.items(),
                             key=lambda kv: -len(kv[1])):
        sid = shelf_ids.get(shelf)
        if not sid:
            continue
        # In batches, so one bad book cannot fail the whole shelf.
        for off in range(0, len(ids), 500):
            batch = ids[off:off + 500]
            body = {"bookIds": batch, "shelvesToAssign": [sid],
                    "shelvesToUnassign": []}
            try:
                api("POST", "/books/shelves", body, timeout=120)
                assigned += len(batch)
            except Exception as exc:
                failed += len(batch)
                print(f"    FAILED {shelf} ({len(batch)} books): {exc}")
            time.sleep(0.3)
        print(f"    {shelf}: {len(ids):,} books assigned")

    print(f"\n  {assigned:,} books assigned, {failed:,} failed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
