#!/usr/bin/env python3
"""
fix_grimmory_titles.py -- give the books with broken embedded metadata a
proper title, taken from their filename.

Why
---
Grimmory reads a book's title from the file's embedded metadata. For
367 books in the library that embedded metadata is junk -- it says
"amazon", "Untitled", "06-395_01_Front.qxd", "BAU_PR.indd" -- because
those EPUBs and PDFs were produced by typesetting software and carry
the INTERNAL FILE NAME of the InDesign/QXD document instead of a
title.

The Calibre sidecar `metadata.opf` next to each book usually has the
right title, and when it does not, the FILE NAME does: the library was
organised by Calibre, so the names follow a consistent shape:

    <Author> - <Title> (<Publisher>, <Year>).pdf
    <Author> - <Title> (<Year>).pdf
    <Title> - <Author>.epub          (the _inbox shape)

So the title can be recovered from the name without guessing.

What it does
------------
For each book whose stored title is clearly not a title, derive one from
the filename, then PUT it through Grimmory's metadata endpoint.

The payload shape matters: the endpoint takes a WRAPPER, not a bare
metadata object:

    PUT /api/v1/books/{id}/metadata?mergeCategories=false&replaceMode=REPLACE_ALL
    {"metadata": {"title": ..., "authors": [...]},
     "clearFlags": {"title": false, "authors": false}}

A bare {"title": ...} is silently ignored -- the server logs "Metadata
is null for book ID N. Skipping update." and returns 200 with the old
title, which looks like success.

Usage:
    ./fix_grimmory_titles.py --preview
    ./fix_grimmory_titles.py --apply
"""

import argparse
import json
import os
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

from nas import grimmory_base
BASE = grimmory_base()
TOKEN_FILE = Path("/tmp/grimmory_token")

# Titles that are obviously not titles.
JUNK = {
    "amazon", "untitled", "unknown", "metadata", "cover", "frontmatter",
    "backmatter", "titlepage", "copyright", "contents", "preface",
    "intro", "introduction", "toc", "index",
}
JUNK_SUFFIXES = (".qxd", ".indd", ".idml", ".fm", ".tex", ".doc", ".docx",
                 ".rtf", ".jpg", ".jpeg", ".png", ".gif", ".txt", ".md",
                 ".html", ".xml", ".opf", ".json", ".css")


def is_junk(title: str) -> bool:
    """Does this title look like a typesetting artefact rather than a title?

    Two FALSE POSITIVES are irreducible and are accepted: a real title
    that begins with a number, such as '23 The 34th Rule' (a Star Trek
    novel) or '78 I, Q'. Both are legitimate, so the check is a
    heuristic and its output must be reviewed, not applied blindly.
    """
    t = (title or "").strip().lower()
    if not t:
        return True
    if t in JUNK:
        return True
    if any(t.endswith(s) for s in JUNK_SUFFIXES):
        return True
    if re.match(r"^\d\d[. _]", t):
        # '06-395_01_Front.qxd' is a typesetting artefact. But
        # '10 War of Honor' and '78 I, Q' are legitimate titles (a
        # series number, and a Star Trek novel), so only reject a
        # numeric prefix when the rest is ALSO artefact-like.
        rest = re.sub(r"^\d+[. _]+", "", t)
        if not rest:
            return True
        if re.search(r"\.(qxd|indd|idml|fm|tex|doc|docx)$", t):
            return True
        # The rest must read as words. 'I, Q' is two initials -- real
        # enough. But '_Front', '01_53-71' and 'SRSP.05.01' are not.
        if re.search(r"[_\d]{2,}", rest):
            return True
        if not re.search(r"[A-Za-z]{2,}", rest):
            return True
    if t.startswith("frontmatter") or t.startswith("backmatter"):
        return True
    # 'cover' and 'titlepage' are artefacts, but 'Covert One 1 - ...'
    # is a real title -- so match the word, not the prefix.
    if re.match(r"^cover\b", t) or t == "cover":
        return True
    if re.match(r"^title ?page\b", t):
        return True
    return False


def clean(text: str) -> str:
    text = re.sub(r"\s+", " ", text or "").strip()
    return text.strip(" -–_,;")


def split_publisher_year(text: str):
    """Split a trailing '(Publisher, Year)' or '(Year)' off a title."""
    m = re.search(r"\s*\(([^()]*)\)\s*$", text)
    if not m:
        return text, None, None
    inner = m.group(1)
    title = text[: m.start()].strip()
    pub = year = None
    parts = [p.strip() for p in inner.split(",")]
    if parts and re.fullmatch(r"(19|20)\d{2}", parts[-1]):
        year = parts[-1]
        parts = parts[:-1]
    if parts:
        pub = ", ".join(parts)
    return title, pub, year


def title_from_filename(path: str):
    """Derive (title, author) from a library filename.

    The library was organised by Calibre, so the names follow a few
    consistent shapes:

        'Author - Title (Publisher, Year).pdf'   the /books shape
        'Title - Author.epub'                    the /inbox shape
        '10 War of Honor - David Weber.epub'     a numbered series
        'Althoff, Cory - The Self-Taught ...'     the Calibre author shape

    A leading number in a series filename is part of the TITLE (the
    series position), so it is kept, but a leading number that looks
    like a chapter or a typesetting artefact ('06-395_01_Front.qxd')
    is not.
    """
    base = os.path.basename(path)
    stem = re.sub(r"\.(epub|pdf|mobi|azw3|fb2|cbz|azw)$", "", base, flags=re.I)
    stem = clean(stem)
    if not stem:
        return None, None

    # 'Althoff, Cory - The Self-Taught Programmer' (Calibre author shape)
    m = re.match(r"^([A-Z][^,]+,\s*.+?)\s*[-–]\s*(.+)$", stem)
    if m and "," in m.group(1):
        return clean(m.group(2)), clean(m.group(1))

    # '10 War of Honor - David Weber' / 'Ventura - 63 Documents ...'
    # Split on the LAST ' - ' when the trailing part looks like an
    # author (a name, not a long phrase).
    parts = re.split(r"\s+[-–]\s+", stem)
    if len(parts) == 2:
        head, tail = parts[0], parts[1]
        head_author = _looks_like_author(head)
        tail_author = _looks_like_author(tail)
        if tail_author and not head_author:
            # '10 War of Honor - David Weber'  ->  Title first, author last
            title, pub, year = split_publisher_year(head)
            return clean(title), clean(tail)
        if head_author and not tail_author:
            # 'Walker - Historical Dictionary of Marxism'
            title, pub, year = split_publisher_year(tail)
            return clean(title), clean(head)
        if head_author and tail_author:
            # 'Author - Title' where both look like names: the SHORTER
            # one is the author.
            if len(head) <= len(tail):
                title, pub, year = split_publisher_year(tail)
                return clean(title), clean(head)
            title, pub, year = split_publisher_year(head)
            return clean(title), clean(tail)
    elif len(parts) > 2:
        # 'Author - Title - Subtitle' or 'Title - Author - More'
        head, tail = parts[0], " - ".join(parts[1:])
        if _looks_like_author(head):
            title, pub, year = split_publisher_year(tail)
            return clean(title), clean(head)
        if _looks_like_author(parts[-1]):
            title, pub, year = split_publisher_year(" - ".join(parts[:-1]))
            return clean(title), clean(parts[-1])

    # Otherwise the whole stem is the title.
    title, pub, year = split_publisher_year(stem)
    return clean(title), None


def _looks_like_author(text: str) -> bool:
    """Does this look like a person's name rather than a title?"""
    t = clean(text)
    if not t or len(t) > 60:
        return False
    if any(ch.isdigit() for ch in t):
        # '10 War of Honor' has a number; 'Ludlum_ Robert' does not.
        if not re.match(r"^[A-Z][a-z]+", t):
            return False
    # An author is one to four capitalised words, possibly with
    # initials, an ampersand, or a comma.
    if re.match(r"^[A-Z][A-Za-z.'’-]*(?:\s+[A-Z][A-Za-z.'’-]*){0,3}"
                r"(?:\s*&\s*[A-Z][A-Za-z.'’-]*"
                r"(?:\s+[A-Z][A-Za-z.'’-]*){0,3})?$", t):
        return True
    # 'Ludlum_ Robert' -- the underscore shape Calibre uses.
    if re.match(r"^[A-Z][A-Za-z]+_\s*[A-Z][A-Za-z]+$", t):
        return True
    return False


def api(method, path, body=None, timeout=30, tries=3):
    """Call the API with curl.

    urllib was returning 502 for every request while curl got 200 for
    the same URL and body in 0.3 seconds -- so the transport, not the
    server, was the problem. curl it is.
    """
    import subprocess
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
                last = RuntimeError(f"unparseable response: {out[:120]}")
        else:
            last = RuntimeError(f"curl rc={proc.returncode}: {out[:120]}")
        time.sleep(3 * (attempt + 1))
    raise last


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()
    if not args.preview and not args.apply:
        ap.error("one of --preview or --apply is required")

    books = json.loads(Path("/tmp/big").read_text(encoding="utf-8"))
    if isinstance(books, dict):
        books = books.get("items") or books.get("content") or books.get("data") or []
    print(f"  the library: {len(books):,} books")

    targets = []
    for b in books:
        md = b.get("metadata") or {}
        pf = b.get("primaryFile") or {}
        if not is_junk(md.get("title")):
            continue
        title, author = title_from_filename(pf.get("filePath") or "")
        if not title or is_junk(title):
            continue
        targets.append({"id": b["id"], "old": md.get("title"),
                        "new": title, "author": author,
                        "path": pf.get("filePath")})

    print(f"  books whose title can be recovered: {len(targets):,}")
    for t in targets[:12]:
        print(f"    {t['id']:>6}  {str(t['old'])[:24]:26} -> {t['new'][:52]}")

    if args.preview:
        return 0

    if args.limit:
        targets = targets[: args.limit]

    fixed = failed = 0
    for i, t in enumerate(targets, 1):
        meta = {"title": t["new"]}
        if t.get("author"):
            meta["authors"] = [t["author"]]
        body = {"metadata": meta,
                "clearFlags": {"title": False, "authors": False}}
        try:
            res = api("PUT", f"/books/{t['id']}/metadata"
                              "?mergeCategories=false&replaceMode=REPLACE_ALL",
                      body)
            if res.get("title") == t["new"]:
                fixed += 1
            else:
                failed += 1
                print(f"    NOT APPLIED {t['id']}: {res.get('title')!r}")
        except Exception as exc:
            failed += 1
            print(f"    FAILED {t['id']}: {exc}")
        if i % 25 == 0:
            print(f"    ... {i}/{len(targets)} ({fixed} fixed, {failed} failed)")

    print(f"\n  {fixed} fixed, {failed} failed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
