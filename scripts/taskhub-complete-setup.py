#!/usr/bin/env python3
"""Drive Task Hub's first-run setup wizard to completion over HTTP.

Why this exists
---------------
Task Hub's middleware redirects every request to /setup until the wizard is
finished, so /services/google (where the Google client credentials are saved)
is unreachable until then. The wizard is seven screens of clicking.

The wizard is reachable without a login until setup completes, and the project
uses no CSRF tokens, so a scripted POST of each step's form fields is enough.

Credentials generated here are written to a chmod-600 file and are never
printed. The Google OAuth client secret is NOT part of this script: that one is
typed by the human into Task Hub's own form, so it never passes through chat.

Usage:
    python3 taskhub-complete-setup.py [--base http://localhost:8080]
"""

from __future__ import annotations

import argparse
import http.cookiejar
import json
import secrets
import string
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

OUTFILE = Path(
    "/Users/brettgershon/.openclaw/workspace/main/.secrets/taskhub-account.json"
)

ALPHABET = string.ascii_letters + string.digits + "-_"


def make_password(length: int = 24) -> str:
    return "".join(secrets.choice(ALPHABET) for _ in range(length))


def build_opener(base: str) -> urllib.request.OpenerDirector:
    jar = http.cookiejar.CookieJar()
    opener = urllib.request.build_opener(
        urllib.request.HTTPCookieProcessor(jar),
        urllib.request.HTTPRedirectHandler(),
    )
    return opener


def post(opener: urllib.request.OpenerDirector, base: str, path: str, fields: dict) -> str:
    data = urllib.parse.urlencode(fields).encode()
    req = urllib.request.Request(
        base + path, data=data, method="POST",
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    try:
        with opener.open(req, timeout=30) as resp:
            return resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", "replace")
        raise RuntimeError(f"POST {path} -> HTTP {exc.code}") from exc


def get(opener: urllib.request.OpenerDirector, base: str, path: str) -> tuple[str, str]:
    req = urllib.request.Request(base + path)
    with opener.open(req, timeout=30) as resp:
        return resp.read().decode("utf-8", "replace"), resp.geturl()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", default="http://localhost:8080")
    parser.add_argument("--tz", default="America/Detroit")
    args = parser.parse_args()
    base = args.base.rstrip("/")

    opener = build_opener(base)

    username = "brett"
    web_password = make_password()
    radicale_user = "brett"
    radicale_password = make_password()

    steps = [
        ("/setup/welcome", {}),
        ("/setup/account", {
            "username": username,
            "password": web_password,
            "password_confirm": web_password,
        }),
        ("/setup/preferences", {
            "timezone": args.tz,
            "date_format": "YYYY-MM-DD",
            "time_format": "24h",
            "week_start": "monday",
        }),
        ("/setup/radicale", {
            "radicale_username": radicale_user,
            "radicale_password": radicale_password,
            "radicale_password_confirm": radicale_password,
        }),
        ("/setup/collections", {
            "task_list_name": "Tasks",
            "calendar_name": "Calendar",
        }),
        ("/setup/sync", {"interval_minutes": "15", "sync_enabled": "1"}),
        ("/setup/email", {"skip": "1"}),
    ]

    for path, fields in steps:
        body = post(opener, base, path, fields)
        marker = "error" if "class=\"flash error" in body else "ok"
        print(f"  {path:22} -> {marker}")
        if marker == "error":
            print("    (page re-rendered with an error; stopping)")
            return 1

    OUTFILE.parent.mkdir(parents=True, exist_ok=True)
    OUTFILE.write_text(
        json.dumps(
            {
                "base_url": base,
                "web_username": username,
                "web_password": web_password,
                "radicale_username": radicale_user,
                "radicale_password": radicale_password,
                "note": "Task Hub local service credentials. Google OAuth secret "
                        "is NOT stored here - it is entered in the web UI.",
            },
            indent=2,
        )
        + "\n"
    )
    OUTFILE.chmod(0o600)
    print(f"\n  credentials written to {OUTFILE} (mode 600), not printed.")

    html, final_url = get(opener, base, "/services/google")
    print(f"\n  GET /services/google -> {final_url}")
    for marker in ("/oauth/google/callback", "Authorised redirect URI"):
        print(f"    contains {marker!r}: {marker in html}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:  # noqa: BLE001
        print(f"FAILED: {exc}", file=sys.stderr)
        raise SystemExit(1)
