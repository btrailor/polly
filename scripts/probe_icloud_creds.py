#!/usr/bin/env python3
"""Work out whether the locally-stored iCloud credentials are dead or mismatched.

Two Apple IDs and two passwords exist on this machine:
  * Btrailor@icloud.com      with the password in secrets/icloud-caldav-config
  * brett.gershon@icloud.com with MCP_EMAIL_ICLOUD_PASSWORD in .env

The first pairing attempt tried each password with its own Apple ID and both
returned 401 on CalDAV. That does not say the password is dead -- it could be
the pairing that is wrong. So all four combinations are tried, and IMAP is
tried too, because IMAP is what the MCP email bridge actually uses, and a
password that works over IMAP but not CalDAV means something other than
"expired".

No credential is printed. Only the outcome.
"""

from __future__ import annotations

import base64
import imaplib
import re
import ssl
import urllib.error
import urllib.request
from pathlib import Path

CALDAV_CONFIG = Path.home() / ".openclaw" / "secrets" / "icloud-caldav-config"
ENV_FILE = Path.home() / ".openclaw" / ".env"

XML = b"""<?xml version="1.0" encoding="utf-8" ?>
<d:propfind xmlns:d="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav">
  <d:prop><d:displayname/></d:prop>
</d:propfind>
"""


def config_pw() -> str | None:
    if not CALDAV_CONFIG.exists():
        return None
    m = re.search(r"\*\*App-Specific Password\*\*:\s*(\S+)", CALDAV_CONFIG.read_text())
    return m.group(1) if m else None


def env_pw() -> str | None:
    if not ENV_FILE.exists():
        return None
    m = re.search(r"^MCP_EMAIL_ICLOUD_PASSWORD=(.*)$", ENV_FILE.read_text(), re.M)
    return m.group(1).strip().strip("'\"") if m else None


def caldav_probe(user: str, pw: str) -> str:
    token = base64.b64encode(f"{user}:{pw}".encode()).decode()
    req = urllib.request.Request(
        "https://caldav.icloud.com/", data=XML, method="PROPFIND"
    )
    req.add_header("Authorization", f"Basic {token}")
    req.add_header("Depth", "0")
    req.add_header("Content-Type", 'application/xml; charset="utf-8"')
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return f"HTTP {resp.status}"
    except urllib.error.HTTPError as exc:
        return f"HTTP {exc.code}"
    except Exception as exc:  # noqa: BLE001
        return f"error {type(exc).__name__}"


def imap_probe(user: str, pw: str) -> str:
    try:
        ctx = ssl.create_default_context()
        with imaplib.IMAP4_SSL("imap.mail.me.com", 993, ssl_context=ctx) as box:
            box.login(user, pw)
            typ, data = box.list()
            return f"OK ({len(data)} folders)"
    except imaplib.IMAP4.error as exc:
        return f"IMAP error: {str(exc)[:60]}"
    except Exception as exc:  # noqa: BLE001
        return f"error {type(exc).__name__}"


def main() -> int:
    pw_config = config_pw()
    pw_env = env_pw()
    users = ["Btrailor@icloud.com", "brett.gershon@icloud.com"]

    print("=== CalDAV (https://caldav.icloud.com) ===")
    for user in users:
        for label, pw in (("config-pw", pw_config), ("mcp-env-pw", pw_env)):
            if not pw:
                continue
            print(f"  {user:28} + {label:11} -> {caldav_probe(user, pw)}")

    print()
    print("=== IMAP (imap.mail.me.com) ===")
    for user in users:
        for label, pw in (("config-pw", pw_config), ("mcp-env-pw", pw_env)):
            if not pw:
                continue
            print(f"  {user:28} + {label:11} -> {imap_probe(user, pw)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
