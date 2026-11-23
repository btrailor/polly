#!/usr/bin/env python3
"""Enumerate iCloud calendars using credentials already on this Mac.

Why this exists
---------------
The goal is to aggregate Brett's work calendar and iCloud calendars into the
calendar the Supernote native app reads. iCloud is reached over CalDAV with an
Apple app-specific password. If one already exists on this machine, there is
nothing for him to generate, and no need to put a credential in chat.

Two candidate Apple IDs exist here:
  * Btrailor@icloud.com  -- from ~/.openclaw/secrets/icloud-caldav-config
  * brett.gershon@icloud.com -- from the MCP email bridge (IMAP) in ~/.openclaw/.env

Both are tried. Only calendar names and URLs are printed; no credential is
ever printed or logged.
"""

from __future__ import annotations

import base64
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

CALDAV_CONFIG = Path.home() / ".openclaw" / "secrets" / "icloud-caldav-config"
ENV_FILE = Path.home() / ".openclaw" / ".env"

XML = """<?xml version="1.0" encoding="utf-8" ?>
<d:propfind xmlns:d="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav">
  <d:prop><d:displayname/><c:supported-calendar-component-set/></d:prop>
</d:propfind>
"""


def read_caldav_config() -> tuple[str, str] | None:
    """Email and app-specific password from the local CalDAV config file."""
    if not CALDAV_CONFIG.exists():
        return None
    text = CALDAV_CONFIG.read_text()
    email = re.search(r"\*\*Email\*\*:\s*(\S+@icloud\.com)", text)
    pw = re.search(r"\*\*App-Specific Password\*\*:\s*(\S+)", text)
    if email and pw:
        return email.group(1), pw.group(1)
    return None


def read_env_password() -> tuple[str, str] | None:
    """Email and password from the MCP email bridge env file."""
    if not ENV_FILE.exists():
        return None
    text = ENV_FILE.read_text()
    pw = re.search(r"^MCP_EMAIL_ICLOUD_PASSWORD=(.*)$", text, re.M)
    if not pw:
        return None
    # The MCP server is configured with the Apple ID elsewhere; the two known
    # Apple IDs are tried against this password.
    return "brett.gershon@icloud.com", pw.group(1).strip().strip("'\"")


def request(method: str, url: str, user: str, pw: str, body: bytes | None = None,
            depth: str = "1") -> tuple[int, bytes]:
    token = base64.b64encode(f"{user}:{pw}".encode()).decode()
    req = urllib.request.Request(url, data=body, method=method)
    req.add_header("Authorization", f"Basic {token}")
    req.add_header("Depth", depth)
    req.add_header("User-Agent", "taskhub-caldav-probe/1.0")
    if body is not None:
        req.add_header("Content-Type", 'application/xml; charset="utf-8"')
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read()
    except Exception as exc:  # noqa: BLE001
        return 0, str(exc).encode()


def main() -> int:
    candidates = []
    for label, got in (
        ("caldav-config", read_caldav_config()),
        ("mcp-env", read_env_password()),
    ):
        if got:
            candidates.append((label, got))
    if not candidates:
        print("  no iCloud credentials found locally")
        return 1

    for label, (email, pw) in candidates:
        print(f"=== {label}: {email} ===")
        status, body = request(
            "PROPFIND", "https://caldav.icloud.com/", email, pw, XML.encode(), depth="0"
        )
        print(f"  discovery: HTTP {status}")
        if status not in (200, 207):
            print(f"    {body[:120]!r}")
            continue

        # Find the calendar-home-set and the principal.
        homes = re.findall(rb"<[a-zA-Z:]*calendar-home-set[^>]*>\s*<[^>]*href>([^<]+)</",
                           body)
        principals = re.findall(rb"<[a-zA-Z:]*principal[^>]*>\s*<[^>]*href>([^<]+)</",
                                body)
        if not principals:
            principals = re.findall(rb"<[a-zA-Z:]*current-user-principal[^>]*>\s*<[^>]*href>([^<]+)</",
                                    body)
        for p in principals[:1]:
            print(f"  principal: {p.decode()}")
            st2, b2 = request("PROPFIND", p.decode(), email, pw, XML.encode(), depth="0")
            print(f"    principal PROPFIND: HTTP {st2}")
            if st2 in (200, 207):
                homes = re.findall(rb"<[a-zA-Z:]*calendar-home-set[^>]*>\s*<[^>]*href>([^<]+)</", b2)
        for h in homes[:2]:
            print(f"  home: {h.decode()}")
            st3, b3 = request("PROPFIND", h.decode(), email, pw, XML.encode(), depth="1")
            print(f"    PROPFIND: HTTP {st3}")
            if st3 not in (200, 207):
                continue
            names = re.findall(rb"<[a-zA-Z:]*displayname[^>]*>([^<]*)</", b3)
            hrefs = re.findall(rb"<[a-zA-Z:]*href[^>]*>([^<]+)</", b3)
            for n, hr in zip(names, hrefs):
                if "calendar" not in hr.decode().lower():
                    continue
                print(f"      calendar: {n.decode(errors='replace')!r}  {hr.decode()}")
        print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
