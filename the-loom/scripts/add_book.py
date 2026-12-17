#!/usr/bin/env python3
"""
add_book.py -- add a book to the Grimmory library.

Why
---
Grimmory has a "bookdrop": drop a file into a watched folder and the
app picks it up, fetches the metadata, and imports it. That is the
best way to add a book, because the import also:

  * fetches and writes the metadata (title, author, publisher, date,
    description, cover)
  * FILES the book under its author and title
  * names the file with its year
  * leaves the corpus itself read-only

The corpus mounts (/books and /inbox) are read-only on purpose, so an
import can never corrupt them. The import lands in /imported, which is
writable.

How it works
------------
  1. copy the file into the NAS's bookdrop folder
  2. wait for Grimmory to pick it up (it watches the folder)
  3. approve the import, choosing the library and the destination path

Step 3 is what the GUI does; here it is done through the API, so a book
can be added from a script.

Usage:
    ./add_book.py <file.epub|file.pdf> [...]
    ./add_book.py --from-inbox
    ./add_book.py --status
"""

import argparse
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from nas import nas_address  # noqa: E402
import refine_shelves as RS  # noqa: E402

NAS_USER = "Brett.Gershon"
BOOKDROP = "/volume2/docker/grimmory/bookdrop"
IMPORTED = "/volume2/library/Imported"
GRIMMORY = f"http://{nas_address()}:6060"

# The library and path ids in Grimmory. Library 1 is "Ebook Library";
# path 1 is /books, the corpus itself -- the same destination the
# GUI bookdrop uses.
LIBRARY_ID = 1
# The import destination. /books (path 1) is the corpus itself, and is
# where the GUI's own bookdrop import puts things -- so the script must
# match, or the same book ends up in two places.
IMPORT_PATH_ID = 1


def ssh(cmd, timeout=300):
    return subprocess.run(
        ["ssh", "-o", "ConnectTimeout=20", "-o", "BatchMode=yes",
         f"{NAS_USER}@{nas_address()}", cmd],
        capture_output=True, timeout=timeout)


def api(method, path, body=None, token=None, timeout=120):
    import urllib.request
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
    import urllib.request
    cred = Path.home() / "Services/grimmory/ADMIN_CREDENTIALS.txt"
    pw = ""
    if cred.exists():
        for line in cred.read_text().split("\n"):
            if line.startswith("password="):
                pw = line.split("=", 1)[1].strip()
    if not pw:
        print("  the password is not in ~/Services/grimmory/ADMIN_CREDENTIALS.txt")
        return None
    r = subprocess.run(
        ["curl", "-s", "-m", "25", "--noproxy", "*", "-X", "POST",
         f"{GRIMMORY}/api/v1/auth/login", "-H", "Content-Type: application/json",
         "-d", json.dumps({"username": "brett", "password": pw})],
        capture_output=True, timeout=40)
    try:
        return json.loads(r.stdout.decode()).get("accessToken")
    except Exception:
        return None


def upload(local_path: Path, token) -> bool:
    """Copy the file into the bookdrop and wait for Grimmory to notice."""
    print(f"  copying {local_path.name} to the bookdrop...")
    # The file goes in over STDIN. A `cat > remote < local` would run
    # the redirect on the NAS, where the local path does not exist, and
    # silently produce a 0-byte file.
    with open(local_path, "rb") as fh:
        r = subprocess.run(
            ["ssh", "-o", "ConnectTimeout=20", "-o", "BatchMode=yes",
             f"{NAS_USER}@{nas_address()}",
             f"cat > '{BOOKDROP}/{local_path.name}'"],
            stdin=fh, capture_output=True, timeout=600)
    if r.returncode != 0:
        print(f"    FAILED to copy: {r.stderr.decode()[:160]}")
        return False
    # Make sure it actually arrived whole.
    size = local_path.stat().st_size
    check = ssh(f"stat -c %s '{BOOKDROP}/{local_path.name}'")
    got = (check.stdout.decode().strip() or "0")
    if got != str(size):
        print(f"    FAILED: the NAS has {got} bytes, the local file is {size}")
        return False

    # Wait for Grimmory to register it as pending.
    for _ in range(40):
        time.sleep(3)
        d = api("GET", "/api/v1/bookdrop/files", token=token)
        for f in (d.get("content") or []):
            if f.get("fileName") == local_path.name:
                return True
    print("    Grimmory did not pick it up within two minutes")
    return False


def approve(token, title=None, author=None):
    """Approve every pending bookdrop file."""
    d = api("GET", "/api/v1/bookdrop/files", token=token)
    pending = d.get("content") or []
    if not pending:
        print("  nothing is pending")
        return 0
    files = []
    shelve = {}
    for f in pending:
        md = dict(f.get("fetchedMetadata") or {})
        md.pop("thumbnailUrl", None)
        # The FETCHED metadata carries no useful categories, but the
        # file's own embedded metadata does -- hand-applied subject tags
        # from Calibre. That is the one signal strong enough to pick a
        # shelf without a human, so keep it.
        orig = f.get("originalMetadata") or {}
        if not md.get("categories"):
            md["categories"] = orig.get("categories") or []
        # The fetched metadata sometimes has no title at all. The
        # original's is better than nothing -- and the shelf lookup
        # needs it to find the book after the import.
        if not md.get("title"):
            md["title"] = orig.get("title") or ""
        if title:
            md["title"] = title
        if author:
            md["authors"] = [author]
        files.append({"fileId": f["id"], "libraryId": LIBRARY_ID,
                      "pathId": IMPORT_PATH_ID, "metadata": md})
        # Decide the shelf NOW, while we still know the file's tags.
        try:
            import assign_imported_shelf as AIS
            if not AIS.SHELF_NAMES:
                AIS.SHELF_NAMES.update(
                    {RS.norm(s["name"]): s["name"]
                     for s in (api("GET", "/api/v1/shelves", token=token) or [])})
            shelf, why = AIS.best_shelf(md.get("categories"),
                                        md.get("title") or "",
                                        ", ".join(md.get("authors") or []),
                                        "")
            if shelf:
                # Key by title, not file name: Grimmory RENAMES the file
                # on import ("2 Chasm City - Alastair Reynolds.epub"
                # becomes "2 Chasm City.epub"), so the file name in the
                # finalize result does not match the one we submitted.
                shelve[(md.get("title") or "").strip().lower()] = (
                    shelf, why, md.get("title") or "")
        except Exception as e:
            # A silent failure here means a book lands on no shelf, so
            # say so rather than swallow it.
            print(f"    (no shelf: {type(e).__name__}: {e})")
    res = api("POST", "/api/v1/bookdrop/imports/finalize",
              {"selectAll": False, "files": files}, token=token)
    print(f"  imported {res.get('successfullyImported')} of {res.get('totalFiles')}")
    for r in (res.get("results") or []):
        mark = "OK " if r.get("success") else "ERR"
        print(f"    {mark} {r.get('fileName')}: {r.get('message', '')[:70]}")
    # Assign the shelves, now that the books exist.
    if shelve:
        assign_shelves(token, shelve, res)
    return res.get("successfullyImported") or 0


def assign_shelves(token, shelve, res):
    """Put each imported book on the shelf its own tags name."""
    shelves = api("GET", "/api/v1/shelves", token=token)
    by_name = {s["name"]: s["id"] for s in shelves}
    import refine_shelves as RS
    by_norm = {RS.norm(n): n for n in by_name}
    # The finalize result names each file; the book it became is found
    # by title.
    for r in (res.get("results") or []):
        if not r.get("success"):
            continue
        fname = r.get("fileName") or ""
        hit = shelve.get(fname.lower())
        if not hit:
            # Match on the title the import was given.
            stem = Path(fname).stem.strip().lower()
            for key, val in shelve.items():
                if key and (key == stem or key.startswith(stem)
                            or stem.startswith(key)):
                    hit = val
                    break
        if not hit:
            continue
        shelf, why, book_title = hit
        # by_name maps the shelf NAME to its id.
        real = shelf if shelf in by_name else by_norm.get(RS.norm(shelf))
        if real is None or real not in by_name:
            continue
        book = find_imported_book(token, fname, book_title)
        if not book:
            continue
        api("POST", "/api/v1/books/shelves",
            {"bookIds": [book["id"]], "shelvesToAssign": [by_name[real]],
             "shelvesToUnassign": []}, token=token)
        print(f"    shelved {book['id']} -> {real} ({why[:40]})")


def find_imported_book(token, file_name, title):
    """The book that an imported file became.

    Grimmory renames the file on import -- "2 Chasm City - Alastair
    Reynolds.epub" becomes "Chasm City - Alastair Reynolds (2001).epub"
    -- so the original file name does not match the book's path.

    The join has to be on the PATH, not the file name or the title:
    a book already in the corpus can share both with the one just
    imported ("2 Chasm City - Alastair Reynolds.epub" exists in
    /books AND lands in /imported with the same title). Only the path
    tells them apart.
    """
    d = api("GET", "/api/v1/books", token=token, timeout=180)
    items = d if isinstance(d, list) else (d.get("items") or d.get("content") or [])
    target = (title or "").strip().lower()
    # The title may carry the series number the file name had
    # ("2 Chasm City" -> "Chasm City"). Compare on the distinctive part.
    def same(a, b):
        a = (a or "").strip().lower()
        b = (b or "").strip().lower()
        if a == b:
            return True
        return a.split(" ", 1)[-1] == b.split(" ", 1)[-1] and len(b) > 4
    # 1. the one that landed in the writable import tree
    for b in items:
        pf = b.get("primaryFile") or {}
        fp = pf.get("filePath") or ""
        if fp.startswith("/imported/"):
            md = b.get("metadata") or {}
            if not target or same(md.get("title"), target):
                return b
    # 2. fall back to the exact file path
    for b in items:
        pf = b.get("primaryFile") or {}
        if (pf.get("filePath") or "").startswith("/imported/"):
            if Path(pf.get("filePath") or "").name.lower() == Path(file_name).name.lower():
                return b
    # 3. and finally, the file name anywhere
    for b in items:
        pf = b.get("primaryFile") or {}
        if (pf.get("fileName") or "").lower() == Path(file_name).name.lower():
            return b
    for b in items:
        md = b.get("metadata") or {}
        if target and same(md.get("title"), target):
            return b
    return None


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="*")
    ap.add_argument("--from-inbox", action="store_true",
                    help="import everything in the NAS's _inbox")
    ap.add_argument("--title")
    ap.add_argument("--author")
    ap.add_argument("--status", action="store_true")
    args = ap.parse_args()

    token = get_token()
    if not token:
        return 1

    if args.status:
        d = api("GET", "/api/v1/bookdrop/files", token=token)
        c = d.get("content") or []
        print(f"  {len(c)} pending in the bookdrop")
        for f in c:
            print(f"    {f.get('fileName')} [{f.get('status')}]")
        return 0

    if args.from_inbox:
        print("  copying the _inbox into the bookdrop...")
        r = ssh(f"cp -a /volume2/library/_inbox/. '{BOOKDROP}/'")
        if r.returncode != 0:
            print(f"    FAILED: {r.stderr.decode()[:200]}")
            return 1
        time.sleep(20)
        return 0 if approve(token, args.title, args.author) else 1

    if not args.files:
        ap.error("give at least one file, or --from-inbox / --status")

    for name in args.files:
        p = Path(name).expanduser()
        if not p.exists():
            print(f"  {name}: not found")
            continue
        if upload(p, token):
            approve(token, args.title, args.author)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
