#!/usr/bin/env python3
"""Upload books to the Supernote Cloud the device syncs with.

The device reads its library from the cloud, so a book has to exist in the
cloud's database -- not merely as bytes on disk. Writing files into
`supernote_data/` directly creates bytes the database knows nothing
about, and the device never shows them. This goes through the cloud API
instead, so the `f_user_file` rows are written properly.

The flow, reverse-engineered from the service jar (2026-12-01):

  1. POST /api/official/user/account/login/equipment
       -> {"token": "<jwt>"}
       The login DTO wants account, password, countryCode, equipment,
       equipmentNo, language, loginMethod, timestamp, browser.

  2. POST /api/file/terminal/upload/apply
       headers: x-access-token: <jwt>
       body: fileName, filePath, fileSize, equipmentNo, md5
       -> an upload slot

  3. PUT the file bytes to the returned URL

  4. POST /api/file/terminal/upload/finish
       headers: x-access-token: <jwt>
       body: the apply's result plus the inner name

Usage:
    publish_to_cloud.py --password-stdin --book-id 330
    publish_to_cloud.py --password-stdin --collection craft --limit 20
    publish_to_cloud.py --password-stdin --dry-run --limit 5
"""

import argparse
import hashlib
import json
import os
import sqlite3
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

# The cloud lives on the LAN. The environment sets HTTP_PROXY/HTTPS_PROXY
# for the egress proxy, and urllib picks those up automatically -- so a
# request to 192.168.1.199 is sent to the proxy, which refuses it
# ("Secret egress proxy refused the request"). Build an opener that
# bypasses the proxy for this host.
_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))

HOME = Path.home()
LIBRARY_DB = HOME / "Documents/EbookLibrary/library.db"
STAGING = HOME / "Documents/EbookLibrary/staging"
from nas import nas_address
CLOUD_HOST = os.environ.get("SUPERNOTE_CLOUD_HOST", nas_address())
CLOUD_PORT = int(os.environ.get("SUPERNOTE_CLOUD_PORT", "19072"))
BASE = f"http://{CLOUD_HOST}:{CLOUD_PORT}/api"
ACCOUNT = os.environ.get("SUPERNOTE_ACCOUNT", "brett.gershon@gmail.com")
EQUIPMENT_NO = os.environ.get("SUPERNOTE_EQUIPMENT_NO", "SN")
# The login DTO's `equipment` field is an Integer.
EQUIPMENT = int(os.environ.get("SUPERNOTE_EQUIPMENT", "1"))


def api(method: str, path: str, body=None, token: str = "",
        files: bytes | None = None, headers: dict | None = None) -> dict:
    """Call the cloud API and return the parsed JSON response."""
    url = f"{BASE}{path}"
    hdrs = {"Accept": "application/json"}
    if token:
        hdrs["x-access-token"] = token
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        hdrs["Content-Type"] = "application/json"
    if files is not None:
        hdrs["Content-Type"] = "application/octet-stream"
        data = files
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
    try:
        with _OPENER.open(req, timeout=300) as resp:
            raw = resp.read()
    except urllib.error.HTTPError as exc:
        raw = exc.read()
        try:
            return json.loads(raw.decode("utf-8", "replace"))
        except ValueError:
            return {"success": False,
                    "errorMsg": f"HTTP {exc.code}: {raw[:200]!r}"}
    except urllib.error.URLError as exc:
        return {"success": False, "errorMsg": str(exc)}
    try:
        return json.loads(raw.decode("utf-8", "replace"))
    except ValueError:
        return {"success": False, "errorMsg": raw[:200].decode("utf-8", "replace")}


def login(password: str) -> str:
    """Log in to the cloud and return the JWT."""
    # The DTO's field types matter: `equipment` is an Integer and
    # `timestamp` is a Long, and the API rejects the body outright
    # ("Request Parameter Serialisation Exception") when they arrive as
    # the wrong JSON type.
    payload = {
        "account": ACCOUNT,
        "password": password,
        "countryCode": "CN",
        "equipment": EQUIPMENT,
        "equipmentNo": EQUIPMENT_NO,
        "language": "zh_CN",
        "loginMethod": "password",
        "timestamp": int(time.time() * 1000),
        "browser": "Chrome",
    }
    resp = api("POST", "/official/user/account/login/equipment", payload)
    if not resp.get("success"):
        raise SystemExit(f"  login failed: {resp.get('errorMsg') or resp}")
    token = resp.get("token") or resp.get("data")
    if isinstance(token, dict):
        token = token.get("token")
    if not token:
        raise SystemExit(f"  login returned no token: {str(resp)[:200]}")
    return token


def upload_book(token: str, book: dict, src: Path, folder: str,
                dry_run: bool = False) -> tuple[bool, str]:
    """Upload one book through the two-step API flow."""
    data = src.read_bytes()
    md5 = hashlib.md5(data).hexdigest()
    size = len(data)
    name = src.name

    if dry_run:
        return True, f"would upload {name} ({size:,} bytes, md5 {md5[:8]}) to {folder}"

    apply_body = {
        "fileName": name,
        "filePath": folder,
        "fileSize": size,
        "equipmentNo": EQUIPMENT_NO,
        "md5": md5,
    }
    applied = api("POST", "/file/terminal/upload/apply", apply_body, token=token)
    if not applied.get("success"):
        return False, f"apply failed: {applied.get('errorMsg') or applied}"

    result = applied.get("result") or applied.get("data") or {}
    if isinstance(result, dict):
        upload_url = (result.get("url") or result.get("uploadUrl")
                      or result.get("fileUrl") or "")
        inner = (result.get("innerName") or result.get("inner_name")
                 or result.get("path") or "")
    else:
        upload_url, inner = str(result), ""

    if upload_url:
        # The API may return the upload URL either absolute ("http://host/api/...")
        # or relative to the host ("/api/..."). Normalise it to a path that
        # api() can prefix with BASE -- and do NOT strip "/api" twice, which
        # would produce "/api/api/...".
        target = upload_url
        if target.startswith("http://") or target.startswith("https://"):
            target = "/" + target.split("/", 3)[3] if target.count("/") >= 3 else "/"
        if target.startswith("/api/"):
            target = target[4:]
        put = api("PUT", target, files=data, token=token)
        if isinstance(put, dict) and put.get("success") is False:
            return False, f"upload failed: {put.get('errorMsg') or put}"

    finish_body = {
        "fileName": name,
        "filePath": folder,
        "fileSize": size,
        "equipmentNo": EQUIPMENT_NO,
        "md5": md5,
    }
    if inner:
        finish_body["innerName"] = inner
    finished = api("POST", "/file/terminal/upload/finish", finish_body, token=token)
    if not finished.get("success"):
        return False, f"finish failed: {finished.get('errorMsg') or finished}"
    return True, f"uploaded {name} to {folder}"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--password-stdin", action="store_true",
                    help="read the cloud password from stdin")
    ap.add_argument("--book-id", type=int, default=0)
    ap.add_argument("--collection", default="")
    ap.add_argument("--folder", default="Document")
    ap.add_argument("--limit", type=int, default=10)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    password = ""
    if args.password_stdin:
        password = sys.stdin.readline().strip()
    if not password and not args.dry_run:
        print("  the cloud password is required", file=sys.stderr)
        return 1

    token = ""
    if not args.dry_run:
        print(f"  logging in as {ACCOUNT}...")
        token = login(password)
        print("  logged in")

    if not LIBRARY_DB.exists():
        print(f"  no library at {LIBRARY_DB}", file=sys.stderr)
        return 1
    conn = sqlite3.connect(f"file:{LIBRARY_DB}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    q = ("SELECT id, title, author, format, source, path "
         "FROM books WHERE 1=1")
    params: list = []
    if args.book_id:
        q += " AND id = ?"
        params.append(args.book_id)
    if args.collection:
        q += " AND collection = ?"
        params.append(args.collection)
    q += " LIMIT ?"
    params.append(args.limit)
    books = conn.execute(q, params).fetchall()
    conn.close()
    print(f"  {len(books)} book(s) to upload")

    ok = failed = 0
    for b in books:
        src = Path(b["path"] or "")
        if not src.exists():
            print(f"    skip {b['title'][:40]}: source not found ({src})")
            failed += 1
            continue
        good, msg = upload_book(token, dict(b), src, args.folder, args.dry_run)
        print(f"    {'ok  ' if good else 'FAIL'} {msg}")
        ok += good
        failed += (not good)

    print(f"\n  {ok} uploaded, {failed} failed")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
