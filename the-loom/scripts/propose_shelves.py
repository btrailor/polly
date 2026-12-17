#!/usr/bin/env python3
"""
propose_shelves.py — propose shelves for the whole catalogue from the
two real signals in the data.

The problem
-----------
The catalogue's `collection` column is the bulk import's guess:
4,174 `politics`, 3,434 `academic`, 1,128 `fiction`. Four buckets for
9,196 books, which is why organising felt like a big job.

But two BETTER signals are already in the data and the import squashed
them:

1. **The source folder.** The `topic` column IS the source folder for
   8,863 of 8,865 loose books -- it was never a placeholder, it was a
   real signal. There are 9 meaningful ones:
     Criticism of Western Civilization   1,696
     Finished Metadata TOC and Titles   1,837
     CUP (Cambridge UP)                1,166
     EPub Books                        1,137
     Nonfiction Ebooks Collector's Pack 1,056
     Routledge                           865
     Leftist Bookshelf                   592
     marx torrent                       261
     Anti-Authoritarian Politics         198

2. **Brett's own tags.** The curated Calibre library in `_inbox` has
   201 hand-applied tags on 276 books -- "Electronic Music Production",
   "Norns", "Coyuntural Analysis", "Bushcraft". Those are his subjects.

This script proposes a shelf for every book, preferring Brett's own
tags, then the source folder, then the keyword match against his
vocabulary.

It writes a PROPOSAL. Nothing changes in the catalogue without
--apply, because the source folders are a signal Brett may want to
rename or split.

Usage:
    ./propose_shelves.py --preview
    ./propose_shelves.py --apply --out ~/shelf_proposal.json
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
VOCAB_JSON = HOME / "Documents/EbookLibrary/shelf_vocabulary.json"

# The source folders, mapped to a shelf name. These are the folders
# Brett's own library uses, so the names are his -- but several are
# publishers rather than subjects (CUP, Routledge), so those become a
# Publisher shelf rather than a subject.
FOLDER_SHELVES = {
    "Criticism of Western Civilization": "Western Civilization",
    "Finished Metadata TOC and Titles": "Criticism of Western Civilization",
    "CUP": "Publisher: Cambridge",
    "EPub Books": "General",
    "Epub Books": "General",
    "Nonfiction Ebooks Collector's Pack Dec.2011-PHC": "Nonfiction Pack",
    "Routledge": "Publisher: Routledge",
    "Leftist Bookshelf": "Leftist Bookshelf",
    "marx torrent": "Marxist",
    "Anti-Authoritarian Politics Books - Anarchism, Democratic Socialism":
        "Anarchism",
    "Permaculture and Organic Gardening - Ebooks and Documentaries Collection":
        "Permaculture",
    "Leftist Bookshelf ": "Leftist Bookshelf",
}

# The one-off writing files at the top of the Books folder.
WRITING_HINTS = [
    "write", "writer", "writing", "novel", "fiction", "story", "plot",
    "character", "dialogue", "manuscript", "outline", "draft", "prose",
    "screenplay", "poetry", "poem", "critical thinking", "infostack",
    "highconcept", "book", "epub", "concept",
]

# Publisher spines -- these are subjects, not publishers.
PUBLISHER_SUBJECT = {
    "CUP": "Academic",
    "Routledge": "Academic",
}


def norm(text: str) -> str:
    text = unicodedata.normalize("NFKD", text or "")
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = text.lower()
    return " ".join(re.sub(r"[^a-z0-9]+", " ", text).split())


def contains_word(haystack: str, needle: str) -> bool:
    if not needle:
        return False
    return (" " + " ".join(needle.split()) + " ") in (
        " " + " ".join(haystack.split()) + " ")


def source_folder(path: str):
    """The source folder under Books/, for a loose-source path."""
    if not path:
        return None
    parts = str(path).split("/")
    if "Books" in parts:
        i = parts.index("Books")
        if i + 1 < len(parts):
            return parts[i + 1]
    return None


def load_vocab():
    if not VOCAB_JSON.exists():
        raise SystemExit(f"no vocabulary at {VOCAB_JSON}")
    return json.loads(VOCAB_JSON.read_text(encoding="utf-8"))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--out")
    args = ap.parse_args()
    if not args.preview and not args.apply:
        ap.error("one of --preview or --apply is required")

    vocab = load_vocab()
    shelves = {e["tag"] for e in vocab["tags"] if e["count"] >= 2}

    conn = sqlite3.connect(f"file:{LIBRARY_DB}?mode=ro", uri=True, timeout=60)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        "select id, title, author, collection, topic, path, source, isbn "
        "from books").fetchall()

    # Brett's own tags, by title.
    tagged = {}
    for f in (HOME / "Documents/EbookLibrary/calibre-inbox-metadata").glob("*.json"):
        d = json.loads(f.read_text(encoding="utf-8"))
        if d.get("tags"):
            tagged[norm(d["title"])] = d["tags"]

    proposal = []
    reasons = collections.Counter()
    for r in rows:
        title = r["title"] or ""
        shelf = None
        reason = ""

        # 1. Brett's own tag on this exact book.
        own = tagged.get(norm(title))
        if own:
            best = max(own, key=lambda t: next(
                (e["count"] for e in vocab["tags"] if e["tag"] == t), 0))
            shelf = best
            reason = "brett's tag"

        # 2. The source folder.
        if shelf is None:
            folder = source_folder(r["path"])
            if folder:
                mapped = FOLDER_SHELVES.get(folder)
                if mapped:
                    shelf = mapped
                    reason = f"source folder: {folder}"

        # 3. A writing-related file at the top of the Books folder.
        if shelf is None:
            folder = source_folder(r["path"])
            if folder:
                h = norm(folder)
                if any(w in h for w in WRITING_HINTS):
                    shelf = "Writing"
                    reason = "writing resource"

        # 4. The keyword match against Brett's vocabulary.
        if shelf is None:
            hay = norm(" ".join([title, r["author"] or "", r["topic"] or ""]))
            for term in shelves:
                low = norm(term)
                if low in ("general", "self", "books"):
                    continue
                if contains_word(hay, low):
                    shelf = term
                    reason = "title match"
                    break

        # 5. Fall back to the current collection.
        if shelf is None:
            shelf = r["collection"] or "Unshelved"
            reason = "kept the import's guess"

        reasons[reason.split(":")[0]] += 1
        if (shelf or "").lower() != (r["collection"] or "").lower():
            proposal.append({
                "id": r["id"], "title": title, "author": r["author"],
                "from": r["collection"] or "", "to": shelf, "why": reason,
                "source": r["source"], "path": r["path"],
            })

    print(f"  catalogue rows:        {len(rows):,}")
    print(f"  rows that would change: {len(proposal):,}")
    print()
    print("  how each shelf was decided:")
    for why, n in reasons.most_common():
        print(f"    {n:>6,}  {why}")
    print()
    print("  the proposed shelf distribution:")
    dist = collections.Counter(p["to"] for p in proposal)
    for s, n in dist.most_common():
        print(f"    {n:>6,}  {s}")
    print()
    print("  samples:")
    for p in proposal[:14]:
        print(f"    {p['title'][:38]:40} {p['from'] or '-':10} -> {p['to']:26}"
              f" ({p['why']})")

    if args.out:
        Path(args.out).write_text(json.dumps({
            "generated": __import__("datetime").datetime.now().isoformat(
                timespec="seconds"),
            "changes": proposal}, indent=2, ensure_ascii=False), encoding="utf-8")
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
