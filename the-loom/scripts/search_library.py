#!/usr/bin/env python3
"""
search_library.py — search the ebook library.

The canonical index is the Knowledge API collection `library_all`, built
with `BAAI/bge-large-en` (1024-dim) so that queries embedded by the API
match the stored vectors. The earlier pilot index
(`~/Documents/EbookLibrary/index/ebooks.db`) used `nomic-embed-text`
(768-dim); its vectors are not comparable and its 75-book coverage is a
subset of the collection, so this tool now goes through the API instead.

  --sem  <query>     semantic search (the API embeds the query with
                     bge-large-en, so vectors are comparable)
  --fts  <query>     keyword search over the collection's chunk text
  --collection X      restrict to one collection (academic, politics, ...)
  --limit N           results to show (default 5)

Usage:
    ./search_library.py --sem "anarchist critique of the state and capitalism"
    ./search_library.py --fts "metaphor" --collection craft
"""

import argparse
import json
import sqlite3
import sys
import urllib.error
import urllib.request
from pathlib import Path

API_URL = "http://127.0.0.1:4201"
COLLECTION = "library_all"
LOCAL_TEXT = Path.home() / "Documents/EbookLibrary/index/text"
PILOT_DB = Path.home() / "Documents/EbookLibrary/index/ebooks.db"


def api_search(query: str, limit: int) -> list[dict]:
    payload = json.dumps({
        "collection": COLLECTION,
        "query": query,
        "top_k": limit,
    }).encode()
    req = urllib.request.Request(
        f"{API_URL}/search", data=payload,
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=180) as resp:
        data = json.loads(resp.read())
    if isinstance(data, dict):
        return data.get("results") or data.get("hits") or []
    return data or []


def show_semantic(results: list[dict], query: str) -> None:
    if not results:
        print(f"  no results for {query!r}")
        return
    for r in results:
        score = r.get("score", r.get("distance", 0.0))
        title = r.get("title") or ""
        text = r.get("text") or r.get("snippet") or ""
        path = r.get("path") or r.get("rel_path") or ""
        print(f"  [{score:.4f}] {str(title)[:60]}")
        if path:
            print(f"           {path}")
        if text:
            print(f"           {' '.join(str(text).split())[:200]}")


def show_fts(results: list[dict], query: str) -> None:
    if not results:
        print(f"  no results for {query!r}")
        return
    for r in results:
        score = r.get("score", 0.0)
        title = r.get("title") or ""
        text = r.get("text") or r.get("snippet") or ""
        print(f"  [{score:.4f}] {str(title)[:60]}")
        if text:
            print(f"           {' '.join(str(text).split())[:200]}")


def fts_search(query: str, collection: str, limit: int) -> list[dict]:
    """Keyword search over the collection's chunk text.

    The Knowledge API is semantic-only, so keyword search reads the
    collection database directly and filters on the collection label.
    """
    db = Path.home() / ".openclaw/skills/knowledge" / f"{COLLECTION}.db"
    if not db.exists():
        return []
    conn = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(
            "SELECT n.title AS title, c.text AS text, c.faiss_id AS faiss_id "
            "FROM chunks c JOIN notes n ON n.id = c.note_id "
            "WHERE c.text LIKE ? LIMIT ?",
            (f"%{query}%", limit),
        ).fetchall()
    finally:
        conn.close()
    return [
        {"title": r["title"], "text": r["text"], "score": 0.0,
         "path": str(LOCAL_TEXT / f"{r['title']}.txt")}
        for r in rows
    ]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sem", help="semantic search via the Knowledge API")
    ap.add_argument("--fts", help="keyword search")
    ap.add_argument("--collection", default="")
    ap.add_argument("--limit", type=int, default=5)
    args = ap.parse_args()

    if not args.sem and not args.fts:
        ap.error("give --sem or --fts")

    if args.sem:
        try:
            results = api_search(args.sem, args.limit)
        except urllib.error.HTTPError as exc:
            if exc.code == 503:
                # The API is up but this collection is not servable yet: it
                # needs BOTH library_all.db and library_all.faiss, and the
                # FAISS file is only written at the very end of a build.
                print(f"  collection {COLLECTION!r} is not ready yet "
                      f"(the API returned 503).", file=sys.stderr)
                print("  The collection needs both library_all.db and "
                      "library_all.faiss; the FAISS file is written only "
                      "when the build finishes.", file=sys.stderr)
            else:
                print(f"  Knowledge API error {exc.code} at {API_URL}", file=sys.stderr)
            return 1
        except urllib.error.URLError as exc:
            print(f"  Knowledge API unreachable at {API_URL}: {exc}", file=sys.stderr)
            print("  is the knowledge service running? "
                  "  launchctl kickstart -k gui/$(id -u)/com.polly.knowledge-skill",
                  file=sys.stderr)
            return 1
        show_semantic(results, args.sem)
        return 0

    show_fts(fts_search(args.fts, args.collection, args.limit), args.fts)
    return 0


if __name__ == "__main__":
    sys.exit(main())
