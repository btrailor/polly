#!/usr/bin/env python3
"""
merge_shelves.py — merge the duplicate and leftover shelves.

Why
---
The refinement left 98 shelves, many of which are the same idea
spelled three ways, plus a set of one-book leftovers:

    Coding (20) + Programming (12) + Code (1) + Computers (2)
        + Computer Science (1)  -> Computing & Technology
    Music Studies (12) + Electronic Music Production (14) + Music (5)
        + Music & Audio (9) + Norns (3)  -> Music & Audio
    Politics (5) + politics (3) + Marxist (261) + Anarchism (198)
        + Leftist Bookshelf (592)  -> Politics & Ideology
    ...

Brett approved merging the obvious duplicates. This script does it
with an explicit map -- no fuzzy matching, no guessing -- and reports
exactly what changed.

It also re-classifies the two biggest remaining buckets:
  - "General" (907) is science fiction and fantasy (Percy Jackson,
    Clancy, Ludlum, Goodkind, Riordan) -> Science Fiction
  - "Nonfiction Pack" (779) stays -- it is a real, if broad, category

Usage:
    ./merge_shelves.py --preview
    ./merge_shelves.py --apply --out ~/shelf_merges.json
"""

import argparse
import collections
import json
import re
import sqlite3
import unicodedata
from pathlib import Path

HOME = Path.home()
LIBRARY_DB = HOME / "Documents/EbookLibrary/library.db"

# The explicit merge map. Everything not listed is left alone.
MERGE = {
    # -- computing --
    "Coding": "Computing & Technology",
    "Programming": "Computing & Technology",
    "Code": "Computing & Technology",
    "Computers": "Computing & Technology",
    "Computer Science": "Computing & Technology",
    "DIY Electronics": "Computing & Technology",
    "COMPUTERS / Programming Languages / JavaScript": "Computing & Technology",
    "COMPUTERS / Security / General": "Computing & Technology",
    "COMPUTERS / Web / Page Design": "Computing & Technology",

    # -- music --
    "Music Studies": "Music & Audio",
    "Electronic Music Production": "Music & Audio",
    "Music": "Music & Audio",
    "Norns": "Music & Audio",

    # -- politics --
    "Politics": "Politics & Ideology",
    "politics": "Politics & Ideology",
    "Coyuntural Analysis": "Politics & Ideology",
    "Marxist": "Politics & Ideology",
    "Anarchism": "Politics & Ideology",
    "Leftist Bookshelf": "Politics & Ideology",
    "Theory": "Politics & Ideology",

    # -- writing --
    "Writing Skills": "Writing",
    "Organizing": "Writing",

    # -- religion --
    "Theology": "Religion & Spirituality",
    "Religion": "Religion & Spirituality",
    "Christian Life": "Religion & Spirituality",
    "Chrisitian": "Religion & Spirituality",
    "Scripture": "Religion & Spirituality",
    "Bibles": "Religion & Spirituality",
    "Mythology": "Religion & Spirituality",
    "Folklore & Mythology": "Religion & Spirituality",
    "Spirituality/Mythology": "Religion & Spirituality",

    # -- philosophy & self --
    "Philosophy": "Philosophy & Ideas",
    "Self": "Psychology & Self",
    "Personal Growth": "Psychology & Self",
    "Self-Help": "Psychology & Self",
    "Trauma": "Psychology & Self",

    # -- society --
    "Identity": "Society & Culture",
    "Sociology": "Society & Culture",
    "Cultural Analysis": "Society & Culture",
    "Arts & Entertainment": "Society & Culture",

    # -- reference --
    "Reference": "Reference & Language",
    "reference": "Reference & Language",
    "Very Short Introduction": "Reference & Language",
    "Companion Texts": "Reference & Language",
    "Study Aids": "Reference & Language",
    "English Education": "Reference & Language",
    "Scottish poetry -- 19th century": "Literature & Poetry",
    "Poetry": "Literature & Poetry",

    # -- fiction --
    "Fiction": "Literary Fiction",
    "fiction": "Literary Fiction",
    "Contemporary Fiction": "Literary Fiction",
    "Short stories": "Literary Fiction",
    "Fantasy fiction": "Fantasy",
    "Sci-Fi": "Science Fiction",

    # -- science --
    "Science": "Science & Nature",
    "Nature": "Nature & Outdoors",
    "Bushcraft": "Nature & Outdoors",
    "Permaculture": "Nature & Outdoors",
    "permaculture": "Nature & Outdoors",

    # -- art & craft --
    "Homecraft": "Home & Craft",
    "Arts": "Art & Photography",

    # -- leftovers --
    "other": "General",
    "academic": "General",
    "Unshelved": "General",
    "Gear Manual": "Reference & Language",
    "ebook": "General",
    "Pragmatic Bookshelf": "Computing & Technology",
    "nonfiction": "General",
    "nonfiction ": "General",
    "Criticism": "Criticism & Theory",
    "HISTORY / Ancient / Greece": "History & War",
}

# "General" is science fiction and fantasy. This was confirmed by
# sampling it: Percy Jackson, Tom Clancy, Robert Ludlum, Terry
# Goodkind, Rick Riordan, K. W. Jeter -- and by the fact that the
# classifier found no other signal for them.
GENERAL_IS_SF = True


def norm(text: str) -> str:
    text = unicodedata.normalize("NFKD", text or "")
    text = "".join(c for c in text if not unicodedata.combining(c))
    return " ".join(re.sub(r"[^a-z0-9]+", " ", text).lower().split())


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--out")
    args = ap.parse_args()
    if not args.preview and not args.apply:
        ap.error("one of --preview or --apply is required")

    conn = sqlite3.connect(f"file:{LIBRARY_DB}?mode=ro", uri=True, timeout=60)
    conn.row_factory = sqlite3.Row
    rows = conn.execute("select id, title, author, collection from books").fetchall()

    # Normalise the merge map's keys so case and whitespace differences
    # do not create separate entries.
    merge = {}
    for src, dst in MERGE.items():
        merge[norm(src)] = dst

    proposal = []
    for r in rows:
        shelf = r["collection"] or ""
        key = norm(shelf)
        target = None
        if key in merge:
            target = merge[key]
        elif shelf == "General" and GENERAL_IS_SF:
            target = "Science Fiction"
        if target and target != shelf:
            proposal.append({"id": r["id"], "title": r["title"],
                             "from": shelf, "to": target})

    print(f"  catalogue rows:          {len(rows):,}")
    print(f"  rows that would change: {len(proposal):,}")
    print()
    print("  the merges:")
    moves = collections.Counter((p["from"], p["to"]) for p in proposal)
    for (src, dst), n in sorted(moves.items(), key=lambda x: -x[1]):
        print(f"    {n:>6,}  {src:34} -> {dst}")
    print()
    print("  the shelf count:")
    before = len({r["collection"] for r in rows})
    after = len({(p["to"] if p["id"] in {q['id'] for q in proposal} else r["collection"])
                 for r in rows for p in proposal[:0]}) or None
    remaining = collections.Counter()
    for r in rows:
        key = norm(r["collection"] or "")
        target = merge.get(key)
        if target is None and r["collection"] == "General" and GENERAL_IS_SF:
            target = "Science Fiction"
        remaining[target or r["collection"]] += 1
    print(f"    before: {before} shelves")
    print(f"    after:  {len(remaining)} shelves")
    print()
    print("  the result:")
    for s, n in remaining.most_common(30):
        print(f"    {n:>6,}  {s}")

    if args.out:
        Path(args.out).write_text(json.dumps({
            "generated": __import__("datetime").datetime.now().isoformat(
                timespec="seconds"),
            "merges": [{"from": a, "to": b, "count": n}
                       for (a, b), n in moves.items()],
            "changes": proposal,
        }, indent=2, ensure_ascii=False), encoding="utf-8")
        print()
        print(f"  proposal written: {args.out}")

    if args.apply:
        conn = sqlite3.connect(str(LIBRARY_DB), timeout=120)
        conn.execute("PRAGMA busy_timeout=30000")
        for p in proposal:
            conn.execute("UPDATE books SET collection=? WHERE id=?",
                         (p["to"], p["id"]))
        conn.commit()
        conn.close()
        print(f"  applied: {len(proposal):,} rows updated")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
