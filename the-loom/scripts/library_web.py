#!/usr/bin/env python3
"""
library_web.py — a small browser UI for the ebook library.

Why
---
The library was manageable from the command line only. Brett's question was
"how do I manage these books" — and a 9,192-book collection that can only be
navigated with `list --collection X` is not manageable. This serves a browser
UI over the same library database:

  /            browse by collection, with search
  /collection/<name>
  /book/<id>   one book: metadata, cover presence, and the file's location
  /api/books   JSON for the same list

It reads `library.db` (the catalogue) and, when the full index exists, also
reports whether a book's text is indexed and searchable.

Deliberately stdlib-light: FastAPI + uvicorn are already installed, so this
adds no dependency.

Run:
    ./library_web.py                    # http://127.0.0.1:4285
    ./library_web.py --port 4285 --open
"""

import argparse
import json
import sqlite3
import sys
from pathlib import Path

from fastapi import FastAPI, Query
from fastapi.responses import HTMLResponse, JSONResponse

HOME = Path.home()
LIBRARY_DB = HOME / "Documents/EbookLibrary/library.db"
INDEX_DB = HOME / "Documents/EbookLibrary/index/ebooks.db"
# The canonical searchable collection, served by the Knowledge API.
KNOWLEDGE_DB = HOME / ".openclaw/skills/knowledge/library_all.db"
# The manifest maps book_id -> source path, which is what the indexed
# join needs.
MANIFEST = HOME / "Documents/EbookLibrary/index/text/_manifest.jsonl"

app = FastAPI(title="Ebook Library", docs_url="/api/docs")


def library():
    conn = sqlite3.connect(f"file:{LIBRARY_DB}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    return conn


def indexed_books() -> set[str]:
    """Source paths of the books present in the full-text index.

    The join is on the SOURCE PATH, not the title. The collection's
    titles are derived from the extracted-text filenames ("12 Key Pillars
    of Novel Construction KINDLE 2017 (1), The") while the library's are
    the real titles ("A Gentle Introduction to SuperCollider"), so a
    title-based join matched nothing and every book showed as "not
    indexed".

    The path is recovered through the manifest, which holds both the
    book_id (the collection's rel_path is "<book_id>.txt") and the
    source path.
    """
    for db in (KNOWLEDGE_DB, INDEX_DB):
        if not db.exists():
            continue
        try:
            conn = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
            rel_paths = {r[0] for r in conn.execute(
                "SELECT rel_path FROM notes")}
            if not rel_paths:
                rel_paths = {r[0] for r in conn.execute(
                    "SELECT DISTINCT note_id FROM chunks")}
            conn.close()
        except sqlite3.Error:
            continue
        by_id = {}
        try:
            for line in MANIFEST.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if not line:
                    continue
                try:
                    rec = json.loads(line)
                except ValueError:
                    continue
                bid = rec.get("book_id")
                if bid and rec.get("path"):
                    by_id[bid] = rec["path"]
        except OSError:
            by_id = {}
        paths = set()
        for rel in rel_paths:
            bid = rel[:-4] if rel.endswith(".txt") else rel
            src = by_id.get(bid)
            if src:
                paths.add(norm_path(src))
        if paths:
            return paths
    return set()


def norm_key(text: str) -> str:
    """Normalise a title for matching between the library and the index."""
    import re
    import unicodedata
    text = re.sub(r"\s*[\(\[]\s*(z-?library|libgen|uploaded|ocr)[^\)\]]*[\)\]]?", " ", text or "")
    text = text.replace("_", " ").replace("+", " ")
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]", "", text.lower())


def norm_path(path: str) -> str:
    """Normalise a source path so the NAS and the Mac mount agree.

    The manifest records the NAS path ("/volume2/library/Books/x.pdf")
    while the library records the Mac's SMB mount
    ("/Volumes/library/Books/x.pdf"). They are the same file.
    """
    if not path:
        return ""
    p = str(path)
    for nas, mac in (("/volume2/library/", "/Volumes/library/"),
                      ("/volume2/documents/", "/Volumes/documents/"),
                      ("/volume2/polly-workspace/", "/Volumes/polly-workspace/")):
        if p.startswith(nas):
            return mac + p[len(nas):]
    return p


PAGE = """<!doctype html>
<html><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Ebook Library</title>
<style>
  :root{--bg:#12100e;--panel:#1c1917;--line:#302b27;--fg:#e8e2da;--dim:#a3968a;
        --accent:#d9a441;--accent2:#7ba05b}
  *{box-sizing:border-box}
  body{margin:0;background:var(--bg);color:var(--fg);
       font:15px/1.55 ui-serif,Georgia,"Times New Roman",serif}
  header{padding:22px 26px 14px;border-bottom:1px solid var(--line);background:var(--panel)}
  h1{margin:0;font-size:23px;letter-spacing:.3px}
  h1 span{color:var(--accent)}
  .sub{color:var(--dim);font-size:13px;margin-top:4px}
  .wrap{max-width:1150px;margin:0 auto;padding:18px 26px 60px}
  .row{display:flex;gap:9px;flex-wrap:wrap;margin:14px 0}
  a.pill,.pill{display:inline-block;padding:5px 13px;border:1px solid var(--line);
    border-radius:999px;color:var(--fg);text-decoration:none;background:#252120}
  a.pill:hover{border-color:var(--accent);color:var(--accent)}
  a.pill.on{background:var(--accent);color:#17130e;border-color:var(--accent);font-weight:600}
  input[type=search]{flex:1;min-width:220px;padding:10px 14px;border-radius:8px;
    border:1px solid var(--line);background:#252120;color:var(--fg);font-size:14px}
  table{width:100%;border-collapse:collapse;margin-top:8px}
  th{text-align:left;font-size:12px;text-transform:uppercase;letter-spacing:.9px;
    color:var(--dim);padding:8px 10px;border-bottom:1px solid var(--line)}
  td{padding:7px 10px;border-bottom:1px solid #221e1b}
  tr:hover td{background:#1e1b19}
  .t{color:var(--fg);text-decoration:none} .t:hover{color:var(--accent)}
  .m{color:var(--dim);font-size:12.5px}
  .tag{font-size:11px;padding:2px 8px;border-radius:4px;border:1px solid var(--line);
       color:var(--dim);white-space:nowrap}
  .tag.ok{color:var(--accent2);border-color:#3d4a33}
  .tag.no{color:#8a6a5a}
  .empty{color:var(--dim);padding:36px 0;text-align:center}
  .meta{display:grid;grid-template-columns:190px 1fr;gap:9px 18px;margin:16px 0}
  .meta dt{color:var(--dim);font-size:13px}
  .meta dd{margin:0;word-break:break-all}
  code{background:#252120;padding:2px 6px;border-radius:4px;font-size:12.5px}
</style></head><body>
<header>
  <h1>Ebook <span>Library</span></h1>
  <div class="sub">__TOTAL__ books &middot; __COLLCOUNT__ collections &middot; __INDEXED__ indexed for full-text search</div>
</header>
<div class="wrap">
__NAV__
__CONTENT__
</div></body></html>"""


def esc(s) -> str:
    return (str(s or "").replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))


def nav(active: str, counts: dict) -> str:
    pills = [f'<a class="pill{" on" if active == "" else ""}" href="/">All</a>']
    for name, n in sorted(counts.items(), key=lambda kv: -kv[1]):
        on = " on" if active == name else ""
        pills.append(f'<a class="pill{on}" href="/collection/{esc(name)}">{esc(name)} '
                     f'<span class="m">({n})</span></a>')
    return ('<form class="row" method="get" action="/">'
            '<input type="search" name="q" placeholder="Search titles, authors, ISBN…" value="__Q__">'
            '<button class="pill" type="submit">Search</button></form>'
            '<div class="row">' + "".join(pills) + "</div>")


def book_rows(rows, indexed: set[str]) -> str:
    out = []
    for r in rows:
        # Match on the source path, which both the library and the
        # collection record (see indexed_books).
        hit = norm_path(r["path"]) in indexed
        if not hit:
            # Fall back to the title for the older pilot index.
            hit = norm_key(r["title"]) in {norm_key(t) for t in indexed}
        idx = '<span class="tag ok">indexed</span>' if hit else \
              '<span class="tag no">not indexed</span>'
        out.append(
            f'<tr><td class="m">{r["id"]}</td>'
            f'<td><a class="t" href="/book/{r["id"]}">{esc(r["title"])}</a></td>'
            f'<td class="m">{esc(r["author"])}</td>'
            f'<td class="m">{esc(r["collection"])}</td>'
            f'<td class="m">{esc(r["format"])}</td>'
            f'<td>{idx}</td></tr>')
    return ('<table><thead><tr><th>#</th><th>Title</th><th>Author</th>'
            '<th>Collection</th><th>Fmt</th><th>Search</th></tr></thead><tbody>'
            + "".join(out) + "</tbody></table>")


def page(active: str, q: str, content: str, counts: dict, total: int, n_indexed: int) -> str:
    return (PAGE.replace("__NAV__", nav(active, counts))
                 .replace("__CONTENT__", content)
                 .replace("__Q__", esc(q))
                 .replace("__TOTAL__", f"{total:,}")
                 .replace("__COLLCOUNT__", str(len(counts)))
                 .replace("__INDEXED__", f"{n_indexed:,}"))


def fetch_rows(collection: str = "", q: str = "", limit: int = 300):
    conn = library()
    sql = ("SELECT id, title, author, collection, format, source, topic, path, "
           "isbn, pubdate, has_cover, size_bytes FROM books WHERE 1=1")
    params: list = []
    if collection:
        sql += " AND collection=?"
        params.append(collection)
    if q:
        sql += " AND (title LIKE ? OR author LIKE ? OR isbn LIKE ? OR topic LIKE ?)"
        params += [f"%{q}%"] * 4
    sql += " ORDER BY author, title LIMIT ?"
    params.append(limit)
    rows = [dict(r) for r in conn.execute(sql, params)]
    conn.close()
    return rows


def counts() -> dict:
    conn = library()
    out = {r[0]: r[1] for r in conn.execute(
        "SELECT collection, count(*) FROM books GROUP BY collection")}
    conn.close()
    return out


def total_books() -> int:
    conn = library()
    n = conn.execute("SELECT count(*) FROM books").fetchone()[0]
    conn.close()
    return n


@app.get("/", response_class=HTMLResponse)
def home(q: str = Query(default="")):
    rows = fetch_rows(q=q)
    indexed = indexed_books()
    content = book_rows(rows, indexed)
    if not rows:
        content = '<div class="empty">No books match.</div>'
    return page("", q, content, counts(), total_books(), len(indexed))


@app.get("/collection/{name}", response_class=HTMLResponse)
def collection(name: str):
    rows = fetch_rows(collection=name)
    indexed = indexed_books()
    content = f'<h2 style="font-size:18px">{esc(name)} <span class="m">({len(rows)} shown)</span></h2>'
    content += book_rows(rows, indexed) if rows else '<div class="empty">Empty collection.</div>'
    return page(name, "", content, counts(), total_books(), len(indexed))


@app.get("/book/{book_id}", response_class=HTMLResponse)
def book(book_id: int):
    conn = library()
    row = conn.execute("SELECT * FROM books WHERE id=?", (book_id,)).fetchone()
    conn.close()
    if row is None:
        return page("", "", '<div class="empty">No such book.</div>', counts(), total_books(), 0)
    r = dict(row)
    size = (r["size_bytes"] or 0) / 1073741824
    fields = [
        ("Author", r["author"]), ("Collection", r["collection"]), ("Format", r["format"]),
        ("Source", r["source"]), ("Topic folder", r["topic"]), ("ISBN", r["isbn"]),
        ("Published", r["pubdate"]), ("Cover", "yes" if r["has_cover"] else "no"),
        ("Size", f"{size:.2f} GB" if size > 1 else f"{(r['size_bytes'] or 0)/1048576:.1f} MB"),
        ("Added", r["added_at"]),
        ("File location", f'<code>{esc(r["path"])}</code>'),
    ]
    meta = "".join(f"<dt>{esc(k)}</dt><dd>{v if k == 'File location' else esc(v)}</dd>"
                   for k, v in fields)
    content = (f'<h2 style="font-size:19px">{esc(r["title"])}</h2>'
               f'<dl class="meta">{meta}</dl>'
               f'<p class="m">This path is on the NAS. To read it on the Supernote, '
               f'use Browse &amp; Access or USB (OpenMTP) and place it in the '
               f'device\'s <code>Document</code> folder.</p>')
    return page(r["collection"], "", content, counts(), total_books(), len(indexed_books()))


@app.get("/api/books")
def api_books(collection: str = Query(default=""), q: str = Query(default=""),
              limit: int = Query(default=100, le=1000)):
    return JSONResponse(fetch_rows(collection=collection, q=q, limit=limit))


@app.get("/api/stats")
def api_stats():
    return JSONResponse({
        "total": total_books(),
        "by_collection": counts(),
        "indexed_for_search": len(indexed_books()),
        "library_db": str(LIBRARY_DB),
        "index_db": str(INDEX_DB) if INDEX_DB.exists() else None,
    })


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=4285)
    ap.add_argument("--open", action="store_true", help="Open a browser")
    args = ap.parse_args()

    if not LIBRARY_DB.exists():
        print(f"No library at {LIBRARY_DB} — run library.py build first.", file=sys.stderr)
        return 1

    print(f"Ebook Library UI -> http://{args.host}:{args.port}")
    print(f"  library: {LIBRARY_DB}")
    print(f"  index:   {INDEX_DB if INDEX_DB.exists() else '(not built yet)'}")
    if args.open:
        import threading, webbrowser
        threading.Timer(1.5, lambda: webbrowser.open(f"http://{args.host}:{args.port}")).start()

    import uvicorn
    uvicorn.run(app, host=args.host, port=args.port, log_level="warning")
    return 0


if __name__ == "__main__":
    sys.exit(main())
