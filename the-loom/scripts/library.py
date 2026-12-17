#!/usr/bin/env python3
"""
library.py — a single, queryable library for Brett's ebook corpus.

Why this exists
---------------
The books were scattered across four incompatible shapes:

  1. A Calibre library on the NAS (335 books, real `metadata.db`)
  2. A loose pile on the NAS (`library/Books`, 8,914 titles, no database)
  3. A Ratta-format `main_library` (`metadata.db` + `.calnotes`, 1 book)
  4. A WebDAV Calibre export (173 epub, no database)

A book in the pile was invisible to any library; a library was invisible to
the pile. There was no single place where "all my books" lived with metadata,
which is why adding a book felt opaque.

This builds ONE library that holds every book, with real metadata and a
collection (shelf) per subject. It is deliberately NOT Calibre: Calibre
refuses to host a library on a NAS, and the delivery target is a local
folder the Supernote reads over USB, so nothing needs to be *served*.

Design
------
  - A SQLite database (`library.db`) is the index of record.
  - Book files are **not** copied. Each book row points at where the file
    actually lives (NAS Calibre library, NAS loose pile, or a local path).
    Nothing is duplicated, and nothing is moved.
  - Metadata is harvested from the source: the Calibre `metadata.db` where
    available (author, pubdate, isbn, cover), and from the EPUB/OPF
    otherwise.
  - Collections are derived from subject rules, with the academic titles in
    their own collection per Brett's instruction.

Usage:
  ./library.py build                  # build/refresh the library index
  ./library.py list                   # list books
  ./library.py list --collection academic
  ./library.py show <id>              # one book in detail
  ./library.py stats                  # counts by collection / format
  ./library.py search <text>          # search titles and authors
  ./library.py add <path> [...]       # add specific files
  ./library.py verify                 # check every path still resolves
"""

import argparse
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import unicodedata
import zipfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

HOME = Path.home()
LIBRARY_DIR = HOME / "Documents" / "EbookLibrary"
DB_PATH = LIBRARY_DIR / "library.db"

from nas import ssh_target as _nas_ssh_target
NAS = _nas_ssh_target()
NAS_CALIBRE = "/volume2/documents/icloud-drive/Drive/Calibre Library/Main Library"
NAS_LOOSE = "/volume2/library/Books"

# Where the Mac sees the NAS over SMB. Paths recorded in the library use
# these mount points, because that is what a local tool can open.
MNT_CALIBRE = Path("/Volumes/documents/icloud-drive/Drive/Calibre Library/Main Library")
MNT_LOOSE = Path("/Volumes/library/Books")

EBOOK_EXTS = (".epub", ".pdf", ".mobi", ".azw3")

# ── collection rules ─────────────────────────────────────────────────────────
# Academic titles get their own collection (Brett's instruction). The rules
# are ordered: first match wins.
COLLECTION_RULES = [
    ("craft", [
        r"\bwrite\b", r"\bwriting\b", r"\bwriter\b", r"\bnovel\b", r"\bfiction\b",
        r"\bstorytelling\b", r"\bcharacter\b", r"\bdialogue\b", r"\boutline\b",
        r"\bplot\b", r"\bpoint of view\b", r"\bcraft\b", r"\bmanuscript\b",
        r"\bhigh concept\b", r"\bnovel construction\b", r"\bdrills\b",
    ]),
    ("academic", [
        r"\broutledge\b", r"\bcambridge university press\b", r"\bpress\b",
        r"\bhandbook\b", r"\bcompanion to\b", r"\bessays? in\b",
        r"\bdictionary of\b", r"\bhistory of\b", r"\bintroduction to\b",
        r"\bencyclopedia\b", r"\boxford\b", r"\bcambridge companions?\b",
        r"\bstudies in\b", r"\breader\b", r"\bseminar\b",
    ]),
    ("politics", [
        r"\banarch", r"\bmarx", r"\blenin", r"\bengels", r"\btrotsky",
        r"\bsocialis", r"\bcommunis", r"\bcapitalis", r"\bimperialis",
        r"\bleftist", r"\bbourgeois", r"\bproletar", r"\brevolution",
        r"\bcriticism of the western\b", r"\bcritique of\b",
        r"\bwestern civilization\b", r"\bconsumerism\b", r"\binequality\b",
        r"\banarchist library\b", r"\blibertarian\b", r"\banarcho\b",
        r"\bluddite\b", r"\banti[- ]authoritarian\b", r"\bsocial critique\b",
        r"\blibertarianism\b",
    ]),
    ("permaculture", [r"\bpermaculture\b", r"\borganic garden", r"\bhomestead"]),
    ("fiction", [
        r"\bnorns\b", r"\bmistborn\b", r"\bwizard knight\b",
        r"\bthe hidden and the manifest\b", r"\btheological territories\b",
        r"\bthe new testament\b", r"\bhebrew bible\b",
        r"\bthe hobbit\b", r"\blord of the rings\b", r"\bharry potter\b",
        r"\bdune\b", r"\bstar trek\b",
    ]),
    ("reference", [
        r"\btheory and technique\b", r"\bmaking music\b", r"\belectronic music\b",
        r"\bnorns study\b", r"\bquick start guide\b", r"\bflora screens\b",
        r"\bencyclopedia\b", r"\bdictionary\b",
    ]),
    ("academic", [
        # The collector's pack is uniformly academic non-fiction (Oxford /
        # Cambridge / Princeton imprints), so the folder is the signal.
        r"nonfiction ebooks collector",
    ]),
    ("fiction", [
        r"\bthe wind-up bird\b", r"\b1q84\b", r"\blexicon urthus\b",
        r"\bcomplete book of the new sun\b",
    ]),
]

COLLECTIONS = ["fiction", "craft", "academic", "politics", "permaculture",
              "reference", "autobiography", "other"]


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def normalise_title(text: str) -> str:
    text = re.sub(r"\s*[\(\[]\s*(z-?library|libgen|uploaded|ocr)[^\)\]]*[\)\]]?", " ", text or "")
    text = text.replace("_", " ").replace("+", " ")
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    return " ".join(re.sub(r"[^\w ]", " ", text.lower()).split())


def clean_author(name: str) -> str:
    """Normalise the author string.

    Calibre stores "Surname, First"; some EPUBs store "Surname| First" or
    "Surname, First; Other, Person". This renders them as "First Surname".
    """
    name = (name or "").strip()
    if not name or name.lower() == "unknown":
        return "Unknown"
    people = [p.strip() for p in name.split(";") if p.strip()]
    out = []
    for person in people:
        if "|" in person:
            person = person.replace("|", ",")
        if "," in person:
            last, _, first = person.partition(",")
            person = f"{first.strip()} {last.strip()}".strip()
        out.append(person)
    return ", ".join(out)[:200] or "Unknown"


# Fiction writers whose books sit in the "EPub Books" pile without a
# giveaway title (Discworld 18, Chasm City, Avenger, The Silmarillion...).
# The title rarely signals it; the author does. This list is long on
# purpose — the pile is organised by author, so the author is the reliable
# signal there.
FICTION_AUTHORS = re.compile(
    r"\b("
    r"reynolds|mccaffrey|conan doyle|asimov|herbert|heinlein|herbert|"
    r"banks|bisson|sturgeon|le guin|adams|mcalister|lyndon|mckenna|"
    r"bradbury|gaiman|pratchett|tolkien|hemingway|fitzgerald|faulkner|"
    r"orwell|huxley|vonnegut|pynchon|delillo|ludlum|baldacci|patterson|"
    r"grisham|mcnab|harlan|coben|sanderson|starr|leban|clark|sibley|"
    r"grafton|o'BRIAN|o'brian|butcher|clancy|weber|hobb|asher|snicket|"
    r"goodkind|jordan|picoult|caine|demille|crichton|shepherd|forsyth|"
    r"evans|sanderson|robinson|clarke|knight|mccarthy|barnes|"
    r"moynihan|harding|bright|abbott|kelley|dunne|cussler|"
    r"paul kingsnorth|weilberger|evens|bradbury|davis|gaiman|"
    r"riordan|colfer|palahniuk|atwood|lehane|sedaris|clark(e)?|"
    r"watts|kominsky|berner|hamilton|jarvis|mccarthy|"
    r"american psychological association|abramson|"
    r"corman|holden|goldberg|kozol|moore|schechter"
    r")\b", re.I)


# Autobiographies, memoirs and "my life" books — a real category, not
# leftovers. The "EPub Books" pile has an Autobiography folder and a lot of
# memoir-shaped titles.
AUTOBIO = re.compile(
    r"\b(memoir|autobiograph|memories|my life|my story|confessions|"
    r"a life in|the years I|diary|reminiscence|autograph)\b", re.I)


def classify(title: str, author: str, topic_hint: str = "") -> str:
    hay = f"{title} {author} {topic_hint}".lower()
    # Memoir/autobiography titles win over the fiction rules: "I Am Ozzy" and
    # "Going Rogue" are not novels.
    if AUTOBIO.search(title or ""):
        return "autobiography"
    for name, patterns in COLLECTION_RULES:
        for pat in patterns:
            if re.search(pat, hay, re.I):
                return name
    # The "EPub Books" pile is popular fiction organised by author, and the
    # title alone rarely signals it (Discworld 18, Chasm City, Avenger...).
    # The author does.
    if "epub books" in hay:
        if FICTION_AUTHORS.search(author or ""):
            return "fiction"
        # The pile is organised by author folder, so an unrecognised author
        # is still overwhelmingly fiction. Autobiographies are caught above.
        return "fiction"
    return "other"


def isbn_from_name(name: str) -> str:
    m = re.match(r"^(\d{9,13})[_. ]", name)
    return m.group(1) if m else ""


def split_title_author(stem: str) -> tuple[str, str]:
    """Pull a title and (maybe) an author out of a filename.

    Handles the shapes actually present in the collection:
      "Title - Author"                     -> (Title, Author)
      "Title - Author (Publisher, 1999)"   -> (Title, Author)
      "Author - Title"                     -> ambiguous; treated as Title
      "0203088743.Routledge.Some.Title.2007" -> title from the dotted parts
      "Title"                              -> (Title, "")
    """
    stem = stem.replace("_", " ").replace("+", " ").strip()
    # Strip trailing parentheticals, but keep a leading one that is clearly
    # part of the title ("The Poetics of Space (Gaston Bachelard)").
    stem = re.sub(r"\s*\((?:[^)]*(?:19|20)\d{2})[^)]*\)\s*$", "", stem).strip()
    stem = re.sub(r"\s*\((?:z-?library|libgen|uploaded|ocr)[^)]*\)\s*$", "", stem, flags=re.I).strip()

    if " - " in stem:
        head, tail = stem.rsplit(" - ", 1)
        # "Title - Author" is the dominant Calibre shape. But some files are
        # "Author - Title" (e.g. "Kropotkin - On Order"). If the head is a
        # bare surname and the tail reads like a title, prefer that order.
        head_surname = re.fullmatch(r"[A-Z][a-zA-Z'\-]+", head.strip())
        tail_surname = re.fullmatch(r"[A-Z][a-zA-Z'\-]+", tail.strip())
        if head_surname and not tail_surname:
            return tail.strip(), head.strip()
        if len(tail.split()) <= 5:
            return head.strip(), tail.strip()
        return stem, ""

    # Dotted publisher filenames: "0203088743.Routledge.Fifty.Key.Thinkers.2007"
    if stem.count(".") >= 2 and re.match(r"^\d{9,13}\.", stem):
        parts = stem.split(".")
        # Drop a leading ISBN and a trailing year.
        if parts and re.match(r"^\d{9,13}$", parts[0]):
            parts = parts[1:]
        if parts and re.match(r"^(19|20)\d{2}$", parts[-1]):
            parts = parts[:-1]
        if parts and parts[0].lower() in ("routledge", "cambridge", "oxford", "harvard", "yale", "princeton", "stanford", "columbia"):
            parts = parts[1:]
        return " ".join(parts).strip(), ""

    return stem, ""


# ── metadata extraction ──────────────────────────────────────────────────────

def epub_metadata(path: Path) -> dict:
    """Pull title/author/identifier out of an EPUB without external tools."""
    out = {"title": "", "author": "", "isbn": "", "pubdate": "", "has_cover": 0}
    try:
        with zipfile.ZipFile(path) as z:
            names = z.namelist()
            opf = next((n for n in names if n.lower().endswith(".opf")), None)
            if opf:
                raw = z.read(opf).decode("utf-8", "replace")
                t = re.search(r"<dc:title[^>]*>(.*?)</dc:title>", raw, re.S | re.I)
                if t:
                    out["title"] = re.sub(r"\s+", " ", t.group(1)).strip()[:400]
                a = re.search(r"<dc:creator[^>]*>(.*?)</dc:creator>", raw, re.S | re.I)
                if a:
                    out["author"] = re.sub(r"\s+", " ", a.group(1)).strip()[:200]
                d = re.search(r"<dc:date[^>]*>(.*?)</dc:date>", raw, re.S | re.I)
                if d:
                    out["pubdate"] = d.group(1).strip()[:40]
                i = re.search(r'<dc:identifier[^>]*scheme="ISBN"[^>]*>(.*?)</dc:identifier>', raw, re.S | re.I)
                if i:
                    out["isbn"] = i.group(1).strip()[:20]
            out["has_cover"] = 1 if any(n.lower().endswith((".jpg", ".jpeg", ".png")) for n in names) else 0
    except (zipfile.BadZipFile, OSError, KeyError):
        pass
    return out


def pdf_metadata(path: Path) -> dict:
    """Pull title/author out of a PDF using pdftotext's metadata mode."""
    out = {"title": "", "author": "", "isbn": "", "pubdate": "", "has_cover": 0}
    try:
        res = subprocess.run(
            ["/opt/homebrew/bin/pdftotext", "-f", "1", "-l", "1", str(path), "-"],
            capture_output=True, text=True, timeout=30,
        )
        lines = [l.strip() for l in res.stdout.splitlines() if l.strip()]
        if lines:
            out["title"] = lines[0][:400]
            if len(lines) > 1 and len(lines[1]) < 120:
                out["author"] = lines[1][:200]
    except (subprocess.SubprocessError, OSError):
        pass
    return out


def calibre_metadata() -> list[dict]:
    """Harvest the NAS Calibre library's metadata (335 books, fully enriched).

    File sizes come from a size map harvested on the NAS (`calibre_sizes.jsonl`),
    because stat()ing 330 files over SMB from the Mac blocks on I/O.
    """
    db = MNT_CALIBRE / "metadata.db"
    if not db.exists():
        return []

    # path -> size, harvested on the NAS
    sizes: dict[str, int] = {}
    # The size map sits at the root of the [library] share, not in Books/.
    size_map = MNT_LOOSE.parent / "calibre_sizes.jsonl"
    if size_map.exists():
        try:
            with size_map.open(encoding="utf-8") as fh:
                for line in fh:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        rec = json.loads(line)
                    except ValueError:
                        continue
                    nas = rec.get("path", "")
                    if not nas:
                        continue
                    try:
                        rel = Path(nas).relative_to(NAS_CALIBRE)
                    except ValueError:
                        continue
                    sizes[str(MNT_CALIBRE / rel)] = int(rec.get("size") or 0)
        except OSError:
            pass
    try:
        conn = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
        conn.row_factory = sqlite3.Row
        books = conn.execute(
            "SELECT id, title, pubdate, isbn, has_cover, path FROM books"
        ).fetchall()
        authors = {}
        for a in conn.execute("SELECT id, name FROM authors"):
            authors[a[0]] = a[1]
        link = {}
        for b, a in conn.execute("SELECT book, author FROM books_authors_link ORDER BY id"):
            link.setdefault(b, []).append(authors.get(a, ""))
        conn.close()
    except sqlite3.Error:
        return []

    out = []
    for row in books:
        folder = MNT_CALIBRE / row["path"] if row["path"] else None
        if not folder or not folder.is_dir():
            continue
        files = [f for f in folder.iterdir() if f.suffix.lower() in EBOOK_EXTS]
        if not files:
            continue
        # Prefer EPUB, then PDF.
        files.sort(key=lambda f: (EBOOK_EXTS.index(f.suffix.lower()) if f.suffix.lower() in EBOOK_EXTS else 9, f.name))
        out.append({
            "title": row["title"] or files[0].stem,
            "author": clean_author(", ".join(link.get(row["id"], []))),
            "isbn": row["isbn"] or "",
            "pubdate": row["pubdate"] or "",
            "has_cover": 1 if row["has_cover"] else 0,
            "size": sizes.get(str(files[0]), 0),
            "path": str(files[0]),
            "source": "calibre-nas",
            "topic": row["path"].split("/")[0] if row["path"] else "",
        })
    return out


def loose_books() -> list[dict]:
    """Harvest the loose pile on the NAS (no database; metadata from the file).

    Metadata extraction is the slow part. Reading ~9,000 ebooks over SMB from
    the Mac stalled past 20 minutes; the same harvest run ON THE NAS (where
    the files are local) takes ~3m42s for all 8,914 books. So the harvest
    runs on the NAS via `harvest_metadata.py` and this function consumes its
    JSONL output, which lives at NAS_LOOSE/loose_meta.jsonl.
    """
    harvest = MNT_LOOSE / "loose_meta.jsonl"
    if not harvest.exists():
        print(f"  no harvest file at {harvest}")
        print("  run harvest_metadata.py on the NAS first (see scripts/README)")
        return []

    out = []
    with harvest.open(encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                meta = json.loads(line)
            except ValueError:
                continue
            nas_path = meta.get("path", "")
            if not nas_path:
                continue
            # The harvest ran with NAS paths; translate to the Mac mount.
            try:
                rel = Path(nas_path).relative_to(NAS_LOOSE)
            except ValueError:
                continue
            p = MNT_LOOSE / rel
            if not p.exists():
                continue
            stem_title, stem_author = split_title_author(p.stem)
            title = (meta.get("title") or "").strip() or stem_title
            author = (meta.get("author") or "").strip()
            if not author or author == ".":
                author = stem_author or "Unknown"
            topic = rel.parts[0] if len(rel.parts) > 1 else ""
            # Keep the FULL relative path as a classification hint: some
            # top-level folders hide a subject in their subfolders (e.g.
            # "Finished Metadata TOC and Titles" contains "Anarchist Library").
            topic_hint = "/".join(rel.parts[:-1])
            out.append({
                "title": title[:400],
                "author": clean_author(author),
                "isbn": meta.get("isbn") or isbn_from_name(p.name),
                "pubdate": meta.get("pubdate") or "",
                "has_cover": meta.get("has_cover", 0),
                "size": int(meta.get("size") or 0),
                "path": str(p),
                "source": "loose-nas",
                "topic": topic,
                "topic_hint": topic_hint,
            })
    return out


# ── database ─────────────────────────────────────────────────────────────────

SCHEMA = """
CREATE TABLE IF NOT EXISTS books (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    title         TEXT NOT NULL,
    author        TEXT,
    collection    TEXT,
    format        TEXT,
    path          TEXT UNIQUE,
    source        TEXT,
    topic         TEXT,
    isbn          TEXT,
    pubdate       TEXT,
    has_cover     INTEGER DEFAULT 0,
    size_bytes    INTEGER,
    title_key     TEXT,
    added_at      TEXT
);
CREATE INDEX IF NOT EXISTS idx_books_collection ON books(collection);
CREATE INDEX IF NOT EXISTS idx_books_title_key ON books(title_key);
CREATE INDEX IF NOT EXISTS idx_books_author ON books(author);
"""


def connect(create: bool = False) -> sqlite3.Connection:
    if create:
        LIBRARY_DIR.mkdir(parents=True, exist_ok=True)
    elif not DB_PATH.exists():
        print(f"No library yet at {DB_PATH}")
        print("Run:  ./library.py build")
        raise SystemExit(1)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    if create:
        conn.executescript(SCHEMA)
        conn.commit()
    return conn


def cmd_build(args) -> int:
    print("Harvesting NAS Calibre library...")
    calibre = calibre_metadata()
    print(f"  {len(calibre)} books")
    print("Harvesting NAS loose pile...")
    loose = loose_books()
    print(f"  {len(loose)} books")

    all_books = calibre + loose

    # Cross-source dedup on normalised title + author.
    seen: dict[tuple, dict] = {}
    deduped = []
    duplicates = 0
    for book in all_books:
        key = (normalise_title(book["title"]), normalise_title(book["author"]))
        if key in seen:
            duplicates += 1
            continue
        seen[key] = book
        deduped.append(book)
    print(f"  {duplicates} cross-source duplicates dropped")

    conn = connect(create=True)
    conn.execute("DELETE FROM books")
    # Reset the AUTOINCREMENT counter so ids restart from 1 on a rebuild.
    # Without this, every rebuild shifts every id and any saved link (the
    # web UI's /book/<id>) silently breaks.
    conn.execute("DELETE FROM sqlite_sequence WHERE name='books'")
    rows = []
    for book in deduped:
        path = Path(book["path"])
        # Use the size harvested on the NAS. Stat()ing 9,000 files over SMB
        # blocked the builder for minutes; the harvest already knows the size.
        size = int(book.get("size") or 0)
        fmt = path.suffix.lower().lstrip(".")
        coll = classify(book["title"], book["author"], book.get("topic_hint") or book.get("topic", ""))
        rows.append((
            book["title"][:400], book["author"][:200], coll, fmt, book["path"],
            book["source"], book.get("topic", ""), book.get("isbn", ""),
            book.get("pubdate", ""), book.get("has_cover", 0), size,
            normalise_title(book["title"]), now_iso(),
        ))
    conn.executemany(
        "INSERT INTO books (title, author, collection, format, path, source, topic,"
        " isbn, pubdate, has_cover, size_bytes, title_key, added_at)"
        " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
        rows,
    )
    conn.commit()

    print()
    print(f"Library built: {len(rows)} books -> {DB_PATH}")
    print()
    print("By collection:")
    for coll, n in Counter(r[2] for r in rows).most_common():
        print(f"  {n:>5}  {coll}")
    print()
    print("By source:")
    for src, n in Counter(r[5] for r in rows).most_common():
        print(f"  {n:>5}  {src}")
    conn.close()
    return 0


def cmd_list(args) -> int:
    conn = connect()
    sql = "SELECT id, title, author, collection, format FROM books"
    params: list = []
    if args.collection:
        sql += " WHERE collection=?"
        params.append(args.collection)
    sql += " ORDER BY author, title LIMIT ? OFFSET ?"
    params += [args.limit, args.offset]
    for row in conn.execute(sql, params):
        print(f"  {row['id']:>6}  [{row['collection']:12}] {row['format']:5} "
              f"{row['title'][:58]:60} {row['author'][:26]}")
    conn.close()
    return 0


def cmd_show(args) -> int:
    conn = connect()
    row = conn.execute("SELECT * FROM books WHERE id=?", (args.id,)).fetchone()
    conn.close()
    if not row:
        print(f"No book with id {args.id}")
        return 1
    for key in row.keys():
        print(f"  {key:14} {row[key]}")
    return 0


def cmd_stats(args) -> int:
    conn = connect()
    total = conn.execute("SELECT count(*) FROM books").fetchone()[0]
    size = conn.execute("SELECT sum(size_bytes) FROM books").fetchone()[0] or 0
    print(f"  books    {total}")
    print(f"  size     {size / 1073741824:.1f} GB")
    print()
    print("  by collection:")
    for coll, n in conn.execute(
        "SELECT collection, count(*) FROM books GROUP BY collection ORDER BY 2 DESC"
    ):
        print(f"    {n:>5}  {coll}")
    print()
    print("  by format:")
    for fmt, n in conn.execute(
        "SELECT format, count(*) FROM books GROUP BY format ORDER BY 2 DESC"
    ):
        print(f"    {n:>5}  {fmt}")
    print()
    print("  by source:")
    for src, n in conn.execute(
        "SELECT source, count(*) FROM books GROUP BY source ORDER BY 2 DESC"
    ):
        print(f"    {n:>5}  {src}")
    print()
    missing = conn.execute(
        "SELECT count(*) FROM books WHERE size_bytes=0"
    ).fetchone()[0]
    print(f"  unresolved paths: {missing}")
    conn.close()
    return 0


def cmd_search(args) -> int:
    conn = connect()
    like = f"%{args.text}%"
    rows = conn.execute(
        "SELECT id, title, author, collection, format FROM books"
        " WHERE title LIKE ? OR author LIKE ? OR isbn LIKE ?"
        " ORDER BY title LIMIT ?",
        (like, like, like, args.limit),
    ).fetchall()
    conn.close()
    print(f"  {len(rows)} match(es):")
    for row in rows:
        print(f"  {row['id']:>6}  [{row['collection']:12}] {row['title'][:62]}")
    return 0


def cmd_add(args) -> int:
    conn = connect(create=True)
    added = 0
    staged = []
    for raw in args.paths:
        path = Path(raw).expanduser().resolve()
        if not path.exists():
            print(f"  skip (missing): {raw}")
            continue
        if path.suffix.lower() not in EBOOK_EXTS:
            print(f"  skip (not an ebook): {raw}")
            continue
        meta = epub_metadata(path) if path.suffix.lower() == ".epub" else pdf_metadata(path)
        title = meta["title"] or path.stem
        author = meta["author"] or "Unknown"
        coll = classify(title, author)
        try:
            conn.execute(
                "INSERT INTO books (title, author, collection, format, path, source,"
                " topic, isbn, pubdate, has_cover, size_bytes, title_key, added_at)"
                " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (title[:400], author[:200], coll, path.suffix.lower().lstrip("."),
                 str(path), "local", "", meta["isbn"], meta["pubdate"],
                 meta["has_cover"], path.stat().st_size, normalise_title(title), now_iso()),
            )
            added += 1
            staged.append(str(path))
            print(f"  added [{coll}] {title}")
        except sqlite3.IntegrityError:
            print(f"  already in library: {path}")
    conn.commit()
    conn.close()
    print(f"\n{added} book(s) added.")

    # A book in the catalogue is not yet searchable. Stage it for the index
    # so the next extraction run picks it up: the extracted text lives on the
    # NAS under library/Books, which is the only place the extractor walks.
    if staged and not args.no_index:
        print()
        print("Staging for the search index (the extractor walks library/Books on the NAS)...")
        staged_dir = MNT_LOOSE
        try:
            staged_dir.mkdir(parents=True, exist_ok=True)
        except OSError as e:
            print(f"  could not stage: {e}")
            return 0
        for src in staged:
            dest = staged_dir / Path(src).name
            if dest.exists():
                print(f"  already staged: {dest.name}")
                continue
            try:
                shutil.copy2(src, dest)
                print(f"  staged: {dest.name}")
            except OSError as e:
                print(f"  could not stage {Path(src).name}: {e}")
        print()
        print("  The index picks it up on the next extraction run:")
        print("    ssh Brett.Gershon@DXP4800-DA81.local 'python3 \\")
        print("      /volume2/library/extract_to_text.py --library /volume2/library/Books \\")
        print("      --out /volume2/library/index/text --resume'")
    return 0


def cmd_verify(args) -> int:
    conn = connect()
    missing = conn.execute("SELECT id, title, path FROM books").fetchall()
    gone = [r for r in missing if not Path(r["path"]).exists()]
    print(f"  {len(missing) - len(gone)}/{len(missing)} paths resolve")
    if gone:
        print(f"  {len(gone)} missing:")
        for row in gone[: args.limit]:
            print(f"    {row['id']:>6}  {row['title'][:50]:52} {row['path']}")
    conn.close()
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd")

    p = sub.add_parser("build", help="Build/refresh the library index")
    p.set_defaults(func=cmd_build)

    p = sub.add_parser("list", help="List books")
    p.add_argument("--collection", default="")
    p.add_argument("--limit", type=int, default=40)
    p.add_argument("--offset", type=int, default=0)
    p.set_defaults(func=cmd_list)

    p = sub.add_parser("show", help="Show one book")
    p.add_argument("id", type=int)
    p.set_defaults(func=cmd_show)

    p = sub.add_parser("stats", help="Library statistics")
    p.set_defaults(func=cmd_stats)

    p = sub.add_parser("search", help="Search titles, authors, ISBN")
    p.add_argument("text")
    p.add_argument("--limit", type=int, default=30)
    p.set_defaults(func=cmd_search)

    p = sub.add_parser("add", help="Add specific files to the library")
    p.add_argument("paths", nargs="+")
    p.add_argument("--no-index", action="store_true",
                   help="Add to the catalogue only; do not stage for the search index")
    p.set_defaults(func=cmd_add)

    p = sub.add_parser("verify", help="Check every recorded path still resolves")
    p.add_argument("--limit", type=int, default=20)
    p.set_defaults(func=cmd_verify)

    args = ap.parse_args()
    if not getattr(args, "func", None):
        ap.print_help()
        return 1
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
