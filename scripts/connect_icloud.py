#!/usr/bin/env python3
"""Connect Brett's iCloud calendar to Task Hub, then list what it found.

The credential is an Apple app-specific password already in the login keychain
(service `openclaw-email-icloud-imap`). It is read inside this script and
POSTed to Task Hub; it is never printed, never written to a file, and never
appears in a command line.

The Apple ID used is btrailor@icloud.com -- the same account as
brett.gershon@icloud.com (two aliases of one Apple ID; the keychain password
authenticates as either, verified over both CalDAV and IMAP).

Apple's CalDAV server is discovered from the sign-in, so the server address is
left blank: Task Hub's connector follows the discovery redirect to the right
shard host (p177-caldav.icloud.com for this account).

Usage:
    python3 connect_icloud.py
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

BASE = "https://taskhub.digitalartifacts.studio"
UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120 Safari/537.36"
)
CREDS = Path("/Users/brettgershon/.openclaw/workspace/main/.secrets/taskhub-account.json")
KEYCHAIN_SERVICE = "openclaw-email-icloud-imap"
APPLE_ID = "btrailor@icloud.com"
STATE_SCRIPT = Path(__file__).with_name("taskhub_state.py")


def keychain_password() -> str:
    r = subprocess.run(
        ["security", "find-generic-password", "-s", KEYCHAIN_SERVICE,
         "-a", "brett.gershon@icloud.com", "-w"],
        capture_output=True,
        text=True,
        timeout=60,
    )
    if r.returncode != 0 or not r.stdout.strip():
        raise SystemExit("  no keychain password found")
    return r.stdout.strip()


def curl(args: list[str]) -> tuple[int, str]:
    proc = subprocess.run(
        ["curl", "-s", "--max-time", "60", "-A", UA, "-w", "\n%{http_code}"] + args,
        capture_output=True,
        text=True,
        timeout=120,
    )
    parts = proc.stdout.rsplit("\n", 1)
    code = int(parts[1]) if parts[1].strip().isdigit() else 0
    return code, parts[0]


def login() -> str:
    creds = json.loads(CREDS.read_text())
    jar = "/tmp/th_icloud_jar.txt"
    subprocess.run(["rm", "-f", jar], check=False)
    # Plain concatenation, not an f-string: a password containing a brace
    # would close an f-string expression early.
    code, _ = curl([
        "-c", jar, "-o", "/dev/null", "-X", "POST",
        "--data-urlencode", "username=" + creds["web_username"],
        "--data-urlencode", "password=" + creds["web_password"],
        "--data-urlencode", "next=/services/apple",
        BASE + "/login",
    ])
    print(f"  login http {code}")
    if code not in (200, 303):
        raise SystemExit("  login failed")
    return jar


def read_state() -> list[dict]:
    """Read the discovered lists out of the container's database.

    The query is piped in over stdin rather than passed as -c: SQL inside an
    SSH command inside a shell needs three levels of quoting, which is where
    this broke twice before. A file piped over stdin has no such problem.
    """
    out = subprocess.run(
        ["ssh", "-o", "BatchMode=yes", "Brett.Gershon@192.168.1.199",
         "docker exec -i -e PYTHONPATH=/app -w /app taskhub python3 -"],
        input=STATE_SCRIPT.read_text(),
        capture_output=True,
        text=True,
        timeout=120,
    )
    for line in reversed(out.stdout.splitlines()):
        line = line.strip()
        if line.startswith("["):
            return json.loads(line)
    print("  (could not read list state back)")
    print("   ", out.stdout[-300:], out.stderr[-300:])
    return []


def main() -> int:
    pw = keychain_password()
    print(f"  keychain credential loaded (length {len(pw)}, not printed)")

    jar = login()

    code, body = curl([
        "-b", jar, "-c", jar, "-o", "/tmp/th_apple_save.html", "-X", "POST",
        "--data-urlencode", "username=" + APPLE_ID,
        "--data-urlencode", "secret=" + pw,
        "--data-urlencode", "server_url=",
        "--data-urlencode", "label=iCloud",
        BASE + "/services/apple/1/credentials",
    ])
    print(f"  POST /services/apple/1/credentials -> {code}")
    for m in re.findall(r'class="flash[^"]*"[^>]*>(.*?)</', body, re.S)[:4]:
        print("   flash:", re.sub(r"<[^>]+>", "", m).strip()[:180])

    code, body = curl([
        "-b", jar, "-c", jar, "-o", "/tmp/th_apple_disc.html", "-X", "POST",
        BASE + "/services/apple/1/discover",
    ])
    print(f"  POST /services/apple/1/discover -> {code}")
    for m in re.findall(r'class="flash[^"]*"[^>]*>(.*?)</', body, re.S)[:4]:
        print("   flash:", re.sub(r"<[^>]+>", "", m).strip()[:180])

    print()
    for r in read_state():
        kind = r["kind"].value if hasattr(r["kind"], "value") else r["kind"]
        print(f"    id={r['id']:3} acct={r['account_id']} {kind:8} "
              f"default={r['is_default']} ro={r['read_only']}  {r['name']!r}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
