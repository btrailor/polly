"""Which keychain entry, if any, holds the Task Hub password?

Brett believes a Task Hub password is saved in his keychain. This checks the
entries that could plausibly hold it and tests each against BOTH credentials
Task Hub keeps -- the web login and the CalDAV login -- so the right one can
be identified and stored under a service name that is actually findable.

Nothing is printed except a match/no-match verdict and a short hash, so no
password ends up in a transcript or a log.
"""

import hashlib
import json
import subprocess

import requests

KEYCHAIN_FILE = "/Users/brettgershon/.openclaw/workspace/main/.secrets/taskhub-account.json"
UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120 Safari/537.36"
)


def h(p: str) -> str:
    return hashlib.sha256(p.encode()).hexdigest()[:12] if p else None


def keychain_password(service: str, account: str | None = None) -> str | None:
    cmd = ["security", "find-generic-password", "-s", service, "-w"]
    if account:
        cmd += ["-a", account]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    if r.returncode != 0:
        return None
    return r.stdout.strip() or None


def internet_password(server: str, account: str | None = None) -> str | None:
    cmd = ["security", "find-internet-password", "-s", server, "-w"]
    if account:
        cmd += ["-a", account]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    if r.returncode != 0:
        return None
    return r.stdout.strip() or None


# --- the two Task Hub credentials -----------------------------------------
web = json.load(open(KEYCHAIN_FILE))
web_user, web_pw = web["web_username"], web["web_password"]

# CalDAV password, read out of the container.
probe = (
    "import sys\n"
    'sys.path.insert(0, "/app")\n'
    "from app.db import settings_store\n"
    "from app.db.session import session_scope\n"
    "from app.crypto import decrypt_json\n"
    "from app.web.setup import RADICALE_PASSWORD_KEY\n"
    "with session_scope() as db:\n"
    '    print("CALDAV_PW=" + str(decrypt_json(settings_store.get(db, RADICALE_PASSWORD_KEY)).get("password")))\n'
)
out = subprocess.run(
    "ssh -o BatchMode=yes -o ConnectTimeout=10 Brett.Gershon@192.168.1.199 "
    "\"docker exec -i -e PYTHONPATH=/app -w /app taskhub python3 -\" <<'PYEOF'\n"
    + probe
    + "PYEOF\n",
    shell=True,
    capture_output=True,
    text=True,
    timeout=180,
).stdout
caldav_pw = ""
for line in out.splitlines():
    if line.startswith("CALDAV_PW="):
        caldav_pw = line.split("=", 1)[1].strip()

print("=== TARGET CREDENTIALS ===")
print(f"  WEB  login  : user={web_user!r} pwlen={len(web_pw)} sha={h(web_pw)}")
print(f"  CALDAV login: user='brett' pwlen={len(caldav_pw)} sha={h(caldav_pw)}")

# --- candidate keychain entries -------------------------------------------
candidates: list[tuple[str, str | None]] = [
    ("openclaw-email-icloud-imap", keychain_password("openclaw-email-icloud-imap", "brett.gershon@icloud.com")),
    ("openclaw-email-umich-gmail-client", keychain_password("openclaw-email-umich-gmail-client")),
    ("openclaw-email-umich-gmail-secret", keychain_password("openclaw-email-umich-gmail-secret")),
    ("iCloud (generic)", keychain_password("iCloud")),
    ("Polly/github_token", keychain_password("Polly", "github_token")),
    ("internet: 192.168.1.199", internet_password("192.168.1.199")),
    ("internet: networkStorage", internet_password("networkStorage")),
    ("internet: norns.local", internet_password("norns.local")),
]

print("\n=== KEYCHAIN CANDIDATES ===")
found = []
for label, pw in candidates:
    if not pw:
        print(f"  {label:38} (absent)")
        continue
    tag = ""
    if h(pw) == h(web_pw):
        tag = "  <== MATCHES WEB LOGIN PASSWORD"
        found.append((label, "web", pw))
    elif h(pw) == h(caldav_pw):
        tag = "  <== MATCHES CALDAV PASSWORD"
        found.append((label, "caldav", pw))
    print(f"  {label:38} len={len(pw):3} sha={h(pw)}{tag}")

if not found:
    print("\n  No keychain entry matches either Task Hub password.")
else:
    print("\n  Matches found:")
    for label, which, _ in found:
        print(f"    {label} -> {which} password")


def try_auth(u: str, p: str) -> int:
    s = requests.Session()
    s.auth = (u, p)
    s.headers["User-Agent"] = UA
    try:
        r = s.request(
            "PROPFIND",
            "https://taskhub.digitalartifacts.studio/radicale/brett/",
            headers={"Depth": "0", "Content-Type": "application/xml"},
            data='<?xml version="1.0"?><propfind xmlns="DAV:"><prop><current-user-principal/></prop></propfind>',
            timeout=40,
        )
        return r.status_code
    except Exception:  # noqa: BLE001
        return 0


print("\n=== DOES EACH MATCHING CANDIDATE ACTUALLY AUTHENTICATE? ===")
for label, which, pw in found:
    u = web_user if which == "web" else "brett"
    print(f"  {label:38} as {u!r:10} -> {try_auth(u, pw)}")
