#!/usr/bin/env python3
"""
assign_imported_shelf.py -- put an imported book on a shelf, using the
metadata that came with the file.

Why this exists
---------------
An imported book lands on NO shelf, because a shelf in Grimmory is a
manual assignment. That is deliberate -- a shelf is a human judgement --
but it leaves a gap: every new book needs one.

The obvious thing to reach for is the subject lexicon from
`refine_shelves.py`. **Do not.** Measured against the 9,196-book corpus
that produced the 36 shelves, that classifier agrees with the shelf only
19% of the time, proposes a different shelf 21% of the time, and gives
up on 59%:

    Sapiens: A Brief History of Humankind  -> Writing      (wrong)
    The Design of Everyday Things         -> Art & Photo  (wrong)
    Bird by Bird                          -> Nature       (wrong)

It is good enough to PROPOSE refinements for a review. It is not good
enough to decide without one.

The signal that IS good
----------------------
The file's own embedded metadata. A Calibre EPUB carries hand-applied
subject tags, and they are exactly the vocabulary the 36 shelves came
from:

    '2 Chasm City - Alastair Reynolds.epub'
      originalMetadata.categories =
        ['Space colonies', 'Life on other planets', 'General', 'Fiction',
         'Science Fiction']

That is a human or a provider's choice, and it names "Science Fiction"
-- one of the shelves.

So the order is:
  1. the file's own tags, mapped onto a shelf
  2. the lexicon, as a proposal only -- never applied blind
  3. nothing, and the book is reported for a human

Usage:
    ./assign_imported_shelf.py --preview
    ./assign_imported_shelf.py --apply
"""

import argparse
import json
import re
import sqlite3
import subprocess
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import refine_shelves as RS  # noqa: E402

KN = Path.home() / ".openclaw/skills/knowledge"
LOCAL_DB = Path.home() / "Documents/EbookLibrary/library.db"

# Grimmory's shelves, by name -> id.
from nas import grimmory_base  # noqa: E402

GRIMMORY = grimmory_base()

# The tags that carry no subject.
NOT_SUBJECTS = {
    "general", "fiction", "nonfiction", "non fiction", "general fiction",
    "miscellaneous", "other", "adult", "unknown",
}

# Genre tags whose shelf is obvious, for books that arrive from outside
# the corpus the tag map was built from.
GENRE_ALIASES = {
    "science fiction": "Science Fiction",
    "sci-fi": "Science Fiction",
    "sci fi": "Science Fiction",
    "sf": "Science Fiction",
    "fantasy fiction": "Fantasy",
    "high fantasy": "Fantasy",
    "urban fantasy": "Fantasy",
    "historical fiction": "Historical Fiction",
    "literary fiction": "Literary Fiction",
    "mystery": "Crime & Mystery",
    "detective": "Crime & Mystery",
    "crime": "Crime & Mystery",
    "thriller": "Thriller & Spy",
    "espionage": "Thriller & Spy",
    "spy": "Thriller & Spy",
    "history": "History & War",
    "military": "History & War",
    "war": "History & War",
    "biography": "Biography & Memoir",
    "memoir": "Biography & Memoir",
    "autobiography": "Biography & Memoir",
    "philosophy": "Philosophy & Ideas",
    "economics": "Business & Economics",
    "business": "Business & Economics",
    "psychology": "Psychology & Self",
    "psychiatry": "Psychology & Self",
    "self help": "Psychology & Self",
    "personal development": "Psychology & Self",
    "poetry": "Literary Fiction",
    "essays": "Literary Fiction",
    "literature": "Literary Fiction",
    "language": "Reference & Language",
    "dictionaries": "Reference & Language",
    "encyclopedias": "Reference & Language",
    "reference": "Reference & Language",
    "computing": "Computing & Technology",
    "programming": "Computing & Technology",
    "computers": "Computing & Technology",
    "software": "Computing & Technology",
    "electronics": "Computing & Technology",
    "science": "Science & Nature",
    "mathematics": "Mathematics",
    "math": "Mathematics",
    "nature": "Nature & Outdoors",
    "biology": "Science & Nature",
    "physics": "Science & Nature",
    "chemistry": "Science & Nature",
    "religion": "Religion & Spirituality",
    "spirituality": "Religion & Spirituality",
    "christianity": "Religion & Spirituality",
    "mythology": "Religion & Spirituality",
    "folklore": "Religion & Spirituality",
    "music": "Music & Audio",
    "art": "Art & Photography",
    "photography": "Art & Photography",
    "politics": "Politics & Ideology",
    "political science": "Politics & Ideology",
    "sociology": "Society & Culture",
    "culture": "Society & Culture",
    "anthropology": "Society & Culture",
    "law": "Law & Justice",
    "legal": "Law & Justice",
    "medicine": "Science & Nature",
    "health": "Science & Nature",
    "cooking": "Home & Craft",
    "gardening": "Nature & Outdoors",
    "travel": "Nature & Outdoors",
    "sports": "Nature & Outdoors",
    "games": "Computing & Technology",
    "board games": "Computing & Technology",
    "comics": "Art & Photography",
    "graphic novel": "Art & Photography",
    "juvenile": "Literary Fiction",
    "children": "Literary Fiction",
}

# Filled in from Grimmory's live shelf list at startup: normalized
# shelf name -> the shelf name exactly as Grimmory spells it. So a tag
# that IS a shelf name always resolves.
SHELF_NAMES = {}


def norm(text: str) -> str:
    return RS.norm(text)


def tag_to_shelf(tag: str):
    """Map one embedded tag onto a shelf name, or None."""
    t = norm(tag)
    if not t or t in NOT_SUBJECTS:
        return None
    if t in RS.TAG_TO_SHELF:
        return RS.TAG_TO_SHELF[t]
    # The tag map only carries the tags that appeared in the corpus
    # (58 of them), so a perfectly good tag from a NEW book can miss.
    # Two fallbacks, in order:
    #   1. the tag IS a shelf name -- "Science Fiction" -> Science Fiction
    #   2. the tag names a genre whose shelf is obvious
    if t in SHELF_NAMES:
        return SHELF_NAMES[t]
    if t in GENRE_ALIASES:
        return GENRE_ALIASES[t]
    return None


def best_shelf(categories, title, author, topic):
    """The best shelf for a book, and why."""
    # 1. the file's own tags
    votes = {}
    first_at = {}
    for pos, tag in enumerate(categories or []):
        shelf = tag_to_shelf(tag)
        if not shelf:
            continue
        if (norm(shelf) not in SHELF_NAMES
                and shelf not in RS.TAG_TO_SHELF.values()):
            continue
        votes[shelf] = votes.get(shelf, 0) + 1
        if shelf not in first_at:
            first_at[shelf] = pos
    if votes:
        # Most votes wins. On a tie, the shelf whose tag was listed
        # FIRST wins -- Calibre lists the most relevant tag first, and
        # it is a better signal than the length of a shelf name.
        # ("Dirty Sexy Politics" tags list 'politics' at #2 and
        #  'Essays' at #25; the latter must not win.)
        shelf = min(votes.items(),
                    key=lambda kv: (-kv[1], first_at[kv[0]]))[0]
        return shelf, f"its own tags ({', '.join(categories[:4])})"

    # 2. the lexicon -- as a proposal
    guess = RS.classify(title, author, topic)
    if guess:
        return guess, "the subject lexicon (a guess -- please check)"

    return None, "no signal"


def api(method, path, body=None, token=None, timeout=120):
    cmd = ["curl", "-s", "-m", str(timeout), "--noproxy", "*", "-X", method,
           "-H", f"Authorization: Bearer {token}", "-H", "Content-Type: application/json"]
    if body is not None:
        cmd += ["-d", json.dumps(body)]
    cmd.append(GRIMMORY + path)
    r = subprocess.run(cmd, capture_output=True, timeout=timeout + 15)
    out = r.stdout.decode("utf-8", "replace")
    try:
        return json.loads(out)
    except ValueError:
        return {"_raw": out}


def get_token():
    cred = Path.home() / "Services/grimmory/ADMIN_CREDENTIALS.txt"
    pw = ""
    if cred.exists():
        for line in cred.read_text().splitlines():
            line = line.strip()
            if line.startswith("password="):
                pw = line.split("=", 1)[1].strip()
                break
    r = subprocess.run(
        ["curl", "-s", "-m", "25", "--noproxy", "*", "-X", "POST",
         f"{GRIMMORY}/auth/login", "-H", "Content-Type: application/json",
         "-d", json.dumps({"username": "brett", "password": pw})],
        capture_output=True, timeout=40)
    try:
        return json.loads(r.stdout.decode()).get("accessToken")
    except Exception:
        return None


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    if not args.preview and not args.apply:
        ap.error("one of --preview or --apply is required")

    # The shelves Grimmory has.
    token = get_token()
    if not token:
        print("  could not log in to Grimmory")
        return 1
    shelves = api("GET", "/shelves", token=token)
    by_name = {s["name"]: s["id"] for s in shelves}
    SHELF_NAMES.clear()
    SHELF_NAMES.update({norm(n): n for n in by_name})
    print(f"  Grimmory has {len(by_name)} shelves")

    # The books that are on no shelf.
    books = api("GET", "/books", token=token)
    if isinstance(books, dict):
        books = books.get("items") or books.get("content") or books.get("data") or []
    unshelved = [b for b in books if not b.get("shelves")]
    print(f"  {len(unshelved):,} books are on no shelf")
    if not unshelved:
        print("  nothing to do")
        return 0

    # Their embedded tags, from the local catalogue (the same metadata
    # the import saw) -- or from Grimmory's own record.
    local = sqlite3.connect(f"file:{LOCAL_DB}?mode=ro", uri=True, timeout=60)
    local_rows = {RS.norm(t): (t, a, top)
                  for t, a, top in local.execute(
                      "select title, author, topic from books")}
    local.close()

    proposals = []
    for b in unshelved:
        md = b.get("metadata") or {}
        title = md.get("title") or ""
        authors = md.get("authors") or []
        author = ", ".join(authors) if authors else ""
        cats = md.get("categories") or []
        # the original embedded tags, if the local catalogue has them
        _, _, topic = local_rows.get(norm(title), (title, author, ""))
        shelf, why = best_shelf(cats, title, author, topic)
        if shelf and shelf in by_name:
            proposals.append({"book": b, "shelf": shelf, "why": why,
                              "title": title, "cats": cats})

    print()
    for p in proposals:
        print(f"  {p['title'][:38]:40} -> {p['shelf']:26} ({p['why'][:40]})")
    guessy = [p for p in proposals if "lexicon" in p["why"]]
    print(f"\n  {len(proposals):,} proposals, of which {len(guessy)} are "
          f"lexicon guesses")

    if args.preview:
        return 0

    if guessy:
        print("\n  the lexicon guesses are NOT applied -- they need a human.")
        print("  applying only the ones backed by the file's own tags:")
        proposals = [p for p in proposals if p not in guessy]

    applied = 0
    for p in proposals:
        res = api("POST", "/books/shelves",
                  {"bookIds": [p["book"]["id"]],
                   "shelvesToAssign": [by_name[p["shelf"]]],
                   "shelvesToUnassign": []}, token=token)
        ok = isinstance(res, list) or (isinstance(res, dict) and not res.get("_raw"))
        if ok:
            applied += 1
            print(f"    {p['title'][:44]:46} -> {p['shelf']}")
        else:
            print(f"    FAILED {p['title'][:40]}: {res}")
    print(f"\n  {applied} books shelved")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
