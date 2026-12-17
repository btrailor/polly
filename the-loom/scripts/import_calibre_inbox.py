#!/usr/bin/env python3
"""
import_calibre_inbox.py — bring a real Calibre library into the catalogue.

Why this exists
---------------
The catalogue was built from a BULK import of loose files on the NAS:
8,865 loose books plus 327 from a Calibre library in iCloud Drive. That
import harvested titles and rough author strings and nothing else. The
result was 9,192 rows with a title, an author, a crude collection, and
an empty ISBN for most of them.

/volume2/library/_inbox is the opposite: a genuine Calibre library,
hand-curated, with a metadata.db holding 338 books carrying
  - 333 covers
  - 243 books with tags
  - 210 books with a publisher
  - 143 comments (blurbs, notes, annotations)
  - 240 identifiers (125 ISBNs, 56 mobi-asin, 17 google, ...)
  - pubdates, series, ratings, languages

Measured 2026-12-04: 314 of those 338 titles are ALREADY in the
catalogue, but as metadata-poor rows imported from the bulk sources.
So this is not an "add the missing books" job -- it is an ENRICHMENT
job. Adding them again would create 314 duplicates and make the
catalogue worse, not better.

So the rule is:
  - match on ISBN first (exact), then normalised title+author
  - if a row exists, ENRICH it in place: fill empty fields, upgrade
    collections to Calibre's, keep the richer of the two authors
  - if no row exists, INSERT it
  - never touch rows the Calibre library knows nothing about

The Calibre library is the source of truth for metadata because it is
curated by hand. The bulk sources are the source of truth for files
that exist.

Modes
-----
  --inventory   Report only. What is in the Calibre DB, how it maps onto
                the catalogue, what would change, what would be added.
  --apply       Make the changes. Writes to library.db.

Usage:
    ./import_calibre_inbox.py --inventory
    ./import_calibre_inbox.py --apply --calibre-root /volume2/library/_inbox
"""

import argparse
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

HOME = Path.home()
LIBRARY_DB = HOME / "Documents/EbookLibrary/library.db"
from nas import ssh_target as _nas_ssh_target
NAS = _nas_ssh_target()
DEFAULT_CALIBRE_ROOT = "/volume2/library/_inbox"

# A delimiter that cannot appear in a title, author, or path. Calibre
# titles can contain the obvious separators, so use a control char.
DELIM = "\x1f"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def norm_title(t: str) -> str:
    """Normalised title key: accents folded, punctuation to spaces."""
    if not t:
        return ""
    t = unicodedata.normalize("NFKD", t)
    t = "".join(c for c in t if not unicodedata.combining(c))
    t = t.lower()
    t = re.sub(r"[^a-z0-9]+", " ", t)
    return " ".join(t.split())


def norm_author(a: str) -> str:
    """'Ackerman, Angela' and 'Angela Ackerman' -> the same key."""
    if not a:
        return ""
    a = unicodedata.normalize("NFKD", a)
    a = "".join(c for c in a if not unicodedata.combining(c))
    a = a.lower().strip()
    if "," in a:
        last, first = [p.strip() for p in a.split(",", 1)]
        a = f"{first} {last}"
    return " ".join(re.sub(r"[^a-z0-9]+", " ", a).split())


def norm_isbn(v: str) -> str:
    """ISBN-10 and ISBN-13 for the same book must compare equal.

    ISBN-10 '1889975' and ISBN-13 '9781889975009' are the same title.
    Calibre stores both forms across different rows, so a plain string
    match would miss real duplicates.
    """
    if not v:
        return ""
    digits = re.sub(r"[^0-9Xx]", "", v).upper()
    if len(digits) == 10 and digits.startswith("978"):
        # Some sources already prefix an ISBN-10 with 978.
        return digits
    if len(digits) == 13 and digits.startswith("978"):
        # Convert to the ISBN-10 form so 10- and 13-digit forms match.
        core = digits[3:12]
        check = sum((10 - i) * int(c) for i, c in enumerate(core))
        rem = (11 - (check % 11)) % 11
        return core + ("X" if rem == 10 else str(rem))
    return digits


def isbn13(v: str) -> str:
    """The canonical 13-digit form, for storing."""
    d = norm_isbn(v)
    if len(d) == 10:
        core = "978" + d[:9]
        check = sum((1 if i % 2 == 0 else 3) * int(c) for i, c in enumerate(core))
        return core + str((10 - (check % 10)) % 10)
    return d


def ssh(sql: str, path: str) -> str:
    """Run sqlite3 against a DB on the NAS and return the TSV output."""
    script = f"sqlite3 -separator '{DELIM}' '{path}' \"{sql}\""
    r = subprocess.run(
        ["ssh", "-o", "ConnectTimeout=15", "-o", "BatchMode=yes", NAS, script],
        capture_output=True, text=True, timeout=300)
    if r.returncode != 0:
        raise RuntimeError(f"ssh/sqlite3 failed: {r.stderr.strip()[:300]}")
    # Some ssh configurations emit the post-quantum warning on stdout.
    lines = [ln for ln in r.stdout.splitlines()
             if not ln.startswith("** WARNING")
             and "store now, decrypt later" not in ln
             and not ln.startswith("** The server may need")]
    return "\n".join(lines)


def calibre_rows(calibre_root: str):
    """Pull every useful table out of the Calibre metadata.db.

    The DB lives on the NAS, so it is queried over ssh rather than
    copied -- it is 888 KB, but the path is a live mount and a copy
    would be a needless moving part.
    """
    db = f"{calibre_root}/metadata.db"
    out = {}

    rows = []
    for line in ssh(
            "select id,title,sort,author_sort,path,has_cover,pubdate,series_index "
            "from books;", db).splitlines():
        # Split from the RIGHT for the numeric tail and from the LEFT
        # for the leading id. The middle fields (title, sort,
        # author_sort, path) are positional, but a title or sort string
        # may itself contain the delimiter -- so the count is fixed by
        # taking id from the front and has_cover/pubdate/series_index
        # from the back, leaving the middle as the 4 known fields.
        parts = line.split(DELIM)
        if len(parts) < 8:
            continue
        try:
            book_id = int(parts[0])
            series_index = parts[-1]
            pubdate = parts[-2]
            has_cover = int(parts[-3] or 0)
        except ValueError:
            continue
        title = parts[1] if len(parts) > 1 else ""
        sort = parts[2] if len(parts) > 2 else ""
        author_sort = parts[3] if len(parts) > 3 else ""
        path = parts[4] if len(parts) > 4 else ""
        rows.append({
            "id": book_id, "title": title, "sort": sort,
            "author_sort": author_sort, "path": path,
            "has_cover": has_cover, "pubdate": pubdate,
            "series_index": series_index,
        })
    out["books"] = rows

    # Identifiers: the ISBNs live here, not on the books row.
    out["identifiers"] = defaultdict(list)
    # The identifiers table is (id, book, type, val). The book reference
    # is the `book` column, NOT the row id -- selecting `id` attached
    # every ISBN to the wrong book.
    for line in ssh("select book,type,val from identifiers;", db).splitlines():
        p = line.split(DELIM)
        if len(p) >= 3 and p[1] == "isbn":
            out["identifiers"][int(p[0])].append(p[2])

    # Authors, with their sort name and the link table.
    authors = {}
    for line in ssh("select id,name,sort from authors;", db).splitlines():
        p = line.split(DELIM)
        if len(p) >= 3:
            authors[int(p[0])] = {"name": p[1], "sort": p[2]}
    out["authors"] = authors
    out["book_authors"] = defaultdict(list)
    for line in ssh("select book,author from books_authors_link;", db).splitlines():
        p = line.split(DELIM)
        if len(p) >= 2:
            out["book_authors"][int(p[0])].append(int(p[1]))

    # Publishers, tags, series -- all many-to-many with a name table.
    def fetch_named(table, link):
        """A name table plus its books_<table>_link, as book_id -> [names]."""
        names = {}
        for line in ssh(f"select id,name from {table};", db).splitlines():
            p = line.split(DELIM)
            if len(p) >= 2:
                names[int(p[0])] = p[1]
        mapping = defaultdict(list)
        link_table = f"books_{table}_link"
        for line in ssh(f"select book,{link} from {link_table};", db).splitlines():
            p = line.split(DELIM)
            if len(p) >= 2:
                mapping[int(p[0])].append(names.get(int(p[1]), ""))
        return mapping

    out["publishers"] = fetch_named("publishers", "publisher")
    out["tags"] = fetch_named("tags", "tag")
    out["series"] = fetch_named("series", "series")

    # Languages are keyed by a code, not an id.
    langs = {}
    for line in ssh("select id,lang_code from languages;", db).splitlines():
        p = line.split(DELIM)
        if len(p) >= 2:
            langs[int(p[0])] = p[1]
    out["languages"] = defaultdict(list)
    for line in ssh("select book,lang_code from books_languages_link;", db).splitlines():
        p = line.split(DELIM)
        if len(p) >= 2:
            out["languages"][int(p[0])].append(langs.get(int(p[1]), p[1]))

    # Ratings.
    out["ratings"] = defaultdict(list)
    for line in ssh("select book,rating from books_ratings_link;", db).splitlines():
        p = line.split(DELIM)
        if len(p) >= 2:
            out["ratings"][int(p[0])].append(p[1])

    # Comments: the hand-written blurbs and notes.
    out["comments"] = defaultdict(list)
    for line in ssh("select book,text from comments;", db).splitlines():
        p = line.split(DELIM, 1)
        if len(p) >= 2:
            out["comments"][int(p[0])].append(p[1])

    return out


def book_dir(calibre_root: str, rel_path: str):
    """Resolve a Calibre relative path to its folder on the NAS."""
    return f"{calibre_root}/{rel_path}"


def _shq(path: str) -> str:
    """Quote a path for the REMOTE shell.

    Calibre folder names routinely contain apostrophes -- "Men's
    Attitudes", "Can't Pay Attention" -- and a single-quoted shell
    string breaks on them. Measured 2026-12-04: 22 books were skipped
    with "no file" purely because of this quoting bug.

    Single-quote the path and escape any embedded single quote the
    POSIX way: '\'' closes the quote, adds a literal quote, and
    reopens it.
    """
    return "'" + path.replace("'", "'\\''") + "'"


EBOOK_EXTS = (".epub", ".pdf", ".mobi", ".azw3", ".fb2", ".cbz", ".cbr",
              ".djvu", ".zip", ".md")


def _remote_tree(calibre_root: str):
    """Every ebook file in the Calibre library, in ONE ssh round-trip.

    The library has ~340 book folders, but 139 of them are EMPTY stubs
    -- Calibre leaves the folder behind when the file is removed. The
    duplicate often survives in a differently-named author folder
    ("Jacques Ellul 2"), so resolving a book may need to look anywhere.

    Doing that with one `ls` per candidate folder cost 674 ssh calls and
    took 7 minutes. A single `find` over the tree takes 0.6 seconds.

    Returns: {book_folder_name: [(full_path, size), ...]}
    """
    script = (
        f"cd '{calibre_root}' && "
        "find . -type f \( -iname '*.epub' -o -iname '*.pdf' "
        "-o -iname '*.mobi' -o -iname '*.azw3' -o -iname '*.fb2' "
        "-o -iname '*.cbz' -o -iname '*.cbr' -o -iname '*.djvu' "
        # Two books store the epub as a .zip and one is a markdown file.
        "-o -iname '*.zip' -o -iname '*.md' \\) "
        # The `!` predicate cannot go inside the escaped parens -- the
        # remote shell treats it as a negation and find fails outright.
        # Filter metadata.opf out with grep instead.
        "-printf '%s|%h|%f\\n' 2>/dev/null | grep -v '|metadata.opf$'"
    )
    out = subprocess.run(
        ["ssh", "-o", "ConnectTimeout=15", "-o", "BatchMode=yes", NAS, script],
        capture_output=True, text=True, timeout=300)
    tree = defaultdict(list)
    for line in out.stdout.splitlines():
        if "|" not in line:
            continue
        parts = line.split("|", 2)
        if len(parts) < 3:
            continue
        try:
            size = int(parts[0])
        except ValueError:
            size = 0
        folder = parts[1]
        # './Author/Title (id)' -> 'Title (id)'
        name = folder.rstrip("/").rsplit("/", 1)[-1]
        full = f"{calibre_root}/{folder.lstrip('./')}/{parts[2]}"
        tree[name].append((full, size))
    return tree


def resolve_book_file(calibre_root: str, rel_path: str, tree=None):
    """Find the ebook file for a Calibre book path.

    Calibre's book folder holds '<title> - <author>.epub' plus
    metadata.opf and cover.jpg. The extension is not in the DB, and the
    folder may be an empty stub whose file survives under a duplicate
    author folder, so the lookup goes through the whole-library tree.
    """
    book_folder = rel_path.rpartition("/")[2]
    if tree is None:
        tree = _remote_tree(calibre_root)

    # The DB's path is authoritative when it resolves.
    preferred = f"{calibre_root}/{rel_path}"
    for full, size in tree.get(book_folder, []):
        if full.rsplit("/", 2)[-2].endswith(rel_path.rpartition("/")[0]):
            return full, size, True

    # Fall back to any folder with the same name.
    for full, size in tree.get(book_folder, []):
        return full, size, True

    return None, 0, False


# ---------------------------------------------------------------------------
# Inventory
# ---------------------------------------------------------------------------

def build_inventory(calibre_root: str):
    """Read the Calibre DB and work out how it maps onto the catalogue."""
    data = calibre_rows(calibre_root)
    books = data["books"]

    cat = sqlite3.connect(f"file:{LIBRARY_DB}?mode=ro", uri=True, timeout=60)
    cat.row_factory = sqlite3.Row
    cat_rows = cat.execute(
        "select id,title,author,collection,format,path,source,topic,isbn,"
        "pubdate,has_cover,size_bytes,title_key from books").fetchall()
    cat.close()

    by_isbn = {}
    by_title = {}
    for r in cat_rows:
        if r["isbn"]:
            by_isbn.setdefault(norm_isbn(r["isbn"]), []).append(r)
        by_title.setdefault(norm_title(r["title"]), []).append(r)

    plan = []
    for b in books:
        bids = data["book_authors"].get(b["id"], [])
        author_names = [data["authors"][a]["sort"] or data["authors"][a]["name"]
                        for a in bids if a in data["authors"]]
        author = b["author_sort"] or (author_names[0] if author_names else "")

        isbns = [isbn13(i) for i in data["identifiers"].get(b["id"], [])]
        isbns = [i for i in isbns if len(i) == 13]

        # Match: ISBN first, then normalised title.
        #
        # An ISBN match must ALSO agree on the title. Calibre's data has
        # genuine shared ISBNs -- "Writing the Mind Alive" (a Norton
        # Kindle Single) and "Oxford Dictionary of English" are both
        # 9780307493446 -- so an ISBN on its own would attach the
        # identifier to whichever row happened to be catalogued first.
        matched = None
        match_kind = "new"
        tk = norm_title(b["title"])
        if isbns:
            for i in isbns:
                for row in by_isbn.get(i, []):
                    if norm_title(row["title"]) == tk:
                        matched = row
                        match_kind = "isbn"
                        break
                if matched:
                    break
        if matched is None:
            cands = by_title.get(tk, [])
            if cands:
                matched = cands[0]
                match_kind = "title"

        plan.append({
            "calibre_id": b["id"],
            "title": b["title"],
            "author": author,
            "isbns": isbns,
            "pubdate": b["pubdate"],
            "has_cover": b["has_cover"],
            "series": data["series"].get(b["id"], []),
            "tags": data["tags"].get(b["id"], []),
            "publishers": data["publishers"].get(b["id"], []),
            "languages": data["languages"].get(b["id"], []),
            "ratings": data["ratings"].get(b["id"], []),
            "comments": data["comments"].get(b["id"], []),
            "calibre_path": b["path"],
            "matched": matched,
            "match_kind": match_kind,
        })

    return plan, cat_rows


def print_inventory(plan, resolve_files=False):
    kinds = Counter(p["match_kind"] for p in plan)
    print(f"  Calibre books:          {len(plan)}")
    print(f"  match by ISBN:          {kinds['isbn']}")
    print(f"  match by title:         {kinds['title']}")
    print(f"  genuinely new:          {kinds['new']}")
    print()

    enrich_isbn = sum(1 for p in plan
                      if p["match_kind"] in ("isbn", "title")
                      and p["isbns"] and not p["matched"]["isbn"])
    enrich_pub = sum(1 for p in plan
                     if p["match_kind"] in ("isbn", "title")
                     and p["publishers"])
    enrich_cover = sum(1 for p in plan
                       if p["match_kind"] in ("isbn", "title")
                       and p["has_cover"] and not p["matched"]["has_cover"])
    enrich_date = sum(1 for p in plan
                      if p["match_kind"] in ("isbn", "title")
                      and p["pubdate"] and not p["matched"]["pubdate"])
    enrich_topic = sum(1 for p in plan
                       if p["match_kind"] in ("isbn", "title")
                       and p["tags"]
                       and p["tags"] != [x for x in (p["matched"]["topic"] or "").split(", ") if x])
    tagged = sum(1 for p in plan if p["tags"])
    commented = sum(1 for p in plan if p["comments"])

    print("  enrichment available on ALREADY-CATALOGUED books:")
    print(f"    ISBN:      {enrich_isbn}")
    print(f"    publisher: {enrich_pub}")
    print(f"    cover:     {enrich_cover}")
    print(f"    pubdate:   {enrich_date}")
    print(f"    topic:     {enrich_topic}  (the catalogue's topic is a duplicated author)")
    print()
    print(f"  curated data carried in (not in the catalogue schema):")
    print(f"    tagged books:   {tagged}")
    print(f"    commented books: {commented}")
    print(f"    rated books:    {sum(1 for p in plan if p['ratings'])}")
    print(f"    series books:   {sum(1 for p in plan if p['series'])}")
    print()

    print("  the genuinely new books:")
    for p in plan:
        if p["match_kind"] == "new":
            print(f"    {p['title'][:56]:58} | {p['author'][:28]}")

    if resolve_files:
        print()
        print("  resolving files on the NAS (one tree listing)...")
        tree = _remote_tree(CALIBRE_ROOT)
        missing = 0
        for p in plan:
            f, size, cover = resolve_book_file(CALIBRE_ROOT, p["calibre_path"], tree)
            p["file"] = f
            p["size"] = size
            p["has_cover_file"] = cover
            if not f:
                missing += 1
        print(f"    books with no ebook file found: {missing}")


# ---------------------------------------------------------------------------
# Apply
# ---------------------------------------------------------------------------

def apply(plan, calibre_root: str):
    """Enrich matched rows and insert unmatched ones."""
    print("  listing the Calibre tree once...")
    tree = _remote_tree(calibre_root)
    print(f"  {len(tree)} book folders with files")
    cat = sqlite3.connect(str(LIBRARY_DB), timeout=120)
    cat.row_factory = sqlite3.Row
    cat.execute("PRAGMA busy_timeout=30000")

    enriched = Counter()
    inserted = Counter()
    now = subprocess.run(
        ["date", "+%Y-%m-%dT%H:%M:%SZ"], capture_output=True, text=True).stdout.strip()

    for p in plan:
        f, size, cover = resolve_book_file(calibre_root, p["calibre_path"], tree)
        if not f:
            print(f"    SKIP (no file): {p['title'][:60]}")
            continue

        # Only take the ISBN when the title agrees, so a shared ISBN is
        # never attached to the wrong book.
        isbn = ""
        if p["isbns"]:
            row_isbn = p["matched"]["isbn"] if p["matched"] else ""
            for cand in p["isbns"]:
                if not row_isbn or norm_isbn(row_isbn) == cand:
                    isbn = cand
                    break
        publisher = p["publishers"][0] if p["publishers"] else ""
        # Calibre's tags are the closest thing to a shelf.
        collection = p["tags"][0] if p["tags"] else ""
        topic = ", ".join(p["tags"]) if p["tags"] else ""
        fmt = Path(f).suffix.lstrip(".").lower()
        has_cover = 1 if (p["has_cover"] or cover) else 0
        title = p["title"]
        author = p["author"]
        pubdate = p["pubdate"] or ""

        m = p["matched"]
        if m is not None:
            # ENRICH in place. Only fill what is empty or clearly worse;
            # never overwrite a value the catalogue already has.
            new_isbn = m["isbn"] or isbn
            # Calibre's author is the curated one (a proper sort name
            # from a hand-maintained library). The catalogue's came from
            # a bulk filename parse. Prefer Calibre's.
            new_author = author or m["author"]
            new_pub = publisher
            new_date = m["pubdate"] or pubdate
            new_coll = m["collection"] or collection
            # The catalogue's `topic` column holds the AUTHOR, not a
            # topic -- the bulk import filled it as a duplicate author.
            # Calibre's tags are real subjects ("Electronic Music
            # Production", "Norns"), so they REPLACE it rather than
            # filling an empty field. Leaving it would keep the
            # placeholder and lose the curation.
            new_topic = topic or m["topic"]
            new_cover = m["has_cover"] or has_cover
            new_size = m["size_bytes"] or size
            new_path = m["path"] or f
            changed = []
            for label, old, new in (
                ("isbn", m["isbn"], new_isbn), ("author", m["author"], new_author),
                ("pubdate", m["pubdate"], new_date),
                ("collection", m["collection"], new_coll), ("topic", m["topic"], new_topic),
                ("cover", m["has_cover"], new_cover), ("size", m["size_bytes"], new_size),
                ("path", m["path"], new_path),
            ):
                if old != new and new:
                    changed.append(label)
            if changed:
                cat.execute(
                    "update books set isbn=?,author=?,topic=?,pubdate=?,has_cover=?,"
                    "size_bytes=?,path=?,collection=? where id=?",
                    (new_isbn, new_author, new_topic, new_date, new_cover,
                     new_size, new_path, new_coll, m["id"]))
                enriched.update(changed)
                enriched["rows"] += 1
            else:
                enriched["unchanged"] += 1
        else:
            cat.execute(
                "insert into books (title,author,collection,format,path,source,"
                "topic,isbn,pubdate,has_cover,size_bytes,title_key,added_at) "
                "values (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (title, author, collection, fmt, f, "calibre-inbox", topic,
                 isbn, pubdate, has_cover, size, norm_title(title), now))
            inserted["rows"] += 1
            inserted["tags"] += 1 if p["tags"] else 0
            inserted["covers"] += 1 if has_cover else 0

    cat.commit()
    cat.close()

    print(f"  enriched rows:          {enriched['rows']}")
    print(f"  unchanged rows:         {enriched['unchanged']}")
    for k in ("isbn", "author", "pubdate", "collection", "topic",
              "cover", "size", "path"):
        if enriched[k]:
            print(f"    {k:12} {enriched[k]}")
    print(f"  inserted rows:          {inserted['rows']} "
          f"({inserted['tags']} tagged, {inserted['covers']} with covers)")

    # The curated extras -- tags, comments, ratings, series -- have no
    # home in the catalogue schema. Write them where they will not be
    # lost: a sidecar file per book, next to the catalogue.
    write_sidecars(plan, calibre_root)


def write_sidecars(plan, calibre_root: str):
    """Write Calibre's curated metadata to sidecar JSON files.

    The catalogue's `books` table has no columns for tags, comments,
    ratings, series, or publishers-as-list. Those are the parts that
    took hand-curation, so they are written to a sidecar directory
    rather than dropped.
    """
    import json
    outdir = LIBRARY_DB.parent / "calibre-inbox-metadata"
    outdir.mkdir(parents=True, exist_ok=True)
    written = 0
    for p in plan:
        if not (p["tags"] or p["comments"] or p["ratings"] or p["series"]):
            continue
        rec = {
            "calibre_id": p["calibre_id"],
            "title": p["title"],
            "author": p["author"],
            "isbns": p["isbns"],
            "tags": p["tags"],
            "series": p["series"],
            "publishers": p["publishers"],
            "languages": p["languages"],
            "ratings": p["ratings"],
            "comments": p["comments"],
            "calibre_path": p["calibre_path"],
        }
        key = norm_title(p["title"])[:80] or str(p["calibre_id"])
        (outdir / f"{key}.json").write_text(
            json.dumps(rec, indent=2, ensure_ascii=False), encoding="utf-8")
        written += 1
    print(f"  sidecar metadata files: {written} -> {outdir}")


# ---------------------------------------------------------------------------

CALIBRE_ROOT = DEFAULT_CALIBRE_ROOT


def main() -> int:
    global CALIBRE_ROOT
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--calibre-root", default=DEFAULT_CALIBRE_ROOT,
                    help="Path to the Calibre library on the NAS")
    ap.add_argument("--inventory", action="store_true", help="Report only")
    ap.add_argument("--apply", action="store_true", help="Make the changes")
    ap.add_argument("--resolve-files", action="store_true",
                    help="In inventory mode, check every book folder for its file")
    args = ap.parse_args()

    CALIBRE_ROOT = args.calibre_root

    if not args.inventory and not args.apply:
        ap.error("one of --inventory or --apply is required")

    print(f"Calibre library: {CALIBRE_ROOT}")
    print(f"Catalogue:      {LIBRARY_DB}")
    print()

    plan, _ = build_inventory(CALIBRE_ROOT)

    if args.inventory:
        print_inventory(plan, resolve_files=args.resolve_files)
        return 0

    print("Applying...")
    apply(plan, CALIBRE_ROOT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
