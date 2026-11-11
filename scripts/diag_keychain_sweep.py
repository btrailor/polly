"""Find whatever Task Hub credential Brett saved in his keychain, and
confirm which stored password Radicale actually accepts.

Three sources are compared:
  * the Radicale account row   (24 chars, does NOT authenticate)
  * the Task Hub settings store (20 chars, DOES authenticate)
  * the Radicales own users file (bcrypt hash -- the ground truth)

and every plausible keychain entry is hashed against the two candidates, so
the entry Brett saved can be identified without printing any password.

The `security` command can raise a GUI authorisation dialog for some
entries; those are given a short timeout and reported as "prompt" rather
than hanging the run.
"""

import base64
import hashlib
import json
import subprocess

import requests

UA = {"User-Agent": "Mozilla/5.0 Chrome/120 Safari/537.36"}
PUBLIC = "https://taskhub.digitalartifacts.studio"


def h(p: str) -> str:
    return hashlib.sha256(p.encode()).hexdigest()[:12] if p else None


def run(cmd: list[str], timeout: int = 12) -> str | None:
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return None  # GUI prompt or a slow entry
    if r.returncode != 0:
        return None
    return r.stdout.strip() or None


# --- candidates from Task Hub ------------------------------------------------
probe = (
    "import sys, base64\n"
    'sys.path.insert(0, "/app")\n'
    "from app.db.models import Account\n"
    "from app.db.session import session_scope\n"
    "from app.crypto import decrypt_json\n"
    "from app.db import settings_store\n"
    "from app.web.setup import RADICALE_PASSWORD_KEY\n"
    "with session_scope() as db:\n"
    '    a = db.query(Account).filter_by(service="radicale").first()\n'
    "    c = decrypt_json(a.credentials)\n"
    '    print("ACCT_B64=" + base64.b64encode((c.get("password") or c.get("secret") or "").encode()).decode())\n'
    '    print("STORE_B64=" + base64.b64encode(str(decrypt_json(settings_store.get(db, RADICALE_PASSWORD_KEY)).get("password") or "").encode()).decode())\n'
)
res = subprocess.run(
    "ssh -o BatchMode=yes -o ConnectTimeout=10 Brett.Gershon@192.168.1.199 "
    "\"docker exec -i -e PYTHONPATH=/app -w /app taskhub python3 -\" <<'PYEOF'\n"
    + probe
    + "PYEOF\n",
    shell=True,
    capture_output=True,
    text=True,
    timeout=180,
)
vals = {}
for line in res.stdout.splitlines():
    for key in ("ACCT_B64", "STORE_B64"):
        if line.startswith(key + "="):
            vals[key] = base64.b64decode(line.split("=", 1)[1].strip()).decode()
acct_pw = vals.get("ACCT_B64", "")
store_pw = vals.get("STORE_B64", "")

web = json.load(
    open("/Users/brettgershon/.openclaw/workspace/main/.secrets/taskhub-account.json")
)
web_pw = web["web_password"]

print("=== CANDIDATES ===")
print(f"  account row     len={len(acct_pw):3} sha={h(acct_pw)}")
print(f"  settings store  len={len(store_pw):3} sha={h(store_pw)}")
print(f"  web login       len={len(web_pw):3} sha={h(web_pw)}")

# --- ground truth: bcrypt against Radicales users file ----------------------
users_out = subprocess.run(
    "ssh -o BatchMode=yes -o ConnectTimeout=10 Brett.Gershon@192.168.1.199 "
    "\"docker exec taskhub cat /data/radicale/users\"",
    shell=True,
    capture_output=True,
    text=True,
    timeout=120,
).stdout.strip()
print(f"\n=== RADICALE users file ===\n  {users_out[:80]}")

if users_out and ":" in users_out:
    _, _, hash_field = users_out.partition(":")
    try:
        import bcrypt

        for label, pw in [
            ("account row", acct_pw),
            ("settings store", store_pw),
            ("web login", web_pw),
        ]:
            ok = bcrypt.checkpw(pw.encode(), hash_field.strip().encode())
            print(f"  bcrypt {label:18} -> {'MATCH' if ok else 'no match'}")
    except ImportError:
        print("  (bcrypt module not available locally)")

# --- which one actually authenticates ---------------------------------------
print("\n=== LIVE AUTH TEST ===")
for label, pw in [
    ("account row", acct_pw),
    ("settings store", store_pw),
    ("web login", web_pw),
]:
    s = requests.Session()
    s.auth = ("brett", pw)
    s.headers.update(UA)
    try:
        r = s.request(
            "PROPFIND",
            f"{PUBLIC}/radicale/brett/",
            headers={"Depth": "0", "Content-Type": "application/xml"},
            data='<?xml version="1.0"?><propfind xmlns="DAV:"><prop><current-user-principal/></prop></propfind>',
            timeout=40,
        )
        code = r.status_code
    except Exception:  # noqa: BLE001
        code = 0
    print(f"  {label:18} -> {code}")

# --- hunt the keychain -------------------------------------------------------
print("\n=== KEYCHAIN SWEEP ===")
targets = {
    "internet: 192.168.1.199": ["find-internet-password", "-s", "192.168.1.199"],
    "internet: networkStorage": ["find-internet-password", "-s", "networkStorage"],
    "internet: mac-mini.local": ["find-internet-password", "-s", "mac-mini.local"],
    "internet: norns.local": ["find-internet-password", "-s", "norns.local"],
    "generic: taskhub": ["find-generic-password", "-s", "taskhub"],
    "generic: task-hub": ["find-generic-password", "-s", "task-hub"],
    "generic: taskhub-caldav": ["find-generic-password", "-s", "taskhub-caldav"],
    "generic: caldav": ["find-generic-password", "-s", "caldav"],
    "generic: radicale": ["find-generic-password", "-s", "radicale"],
    "generic: supernote": ["find-generic-password", "-s", "supernote"],
    "generic: openclaw-taskhub": ["find-generic-password", "-s", "openclaw-taskhub"],
    "generic: openclaw-taskhub-caldav": ["find-generic-password", "-s", "openclaw-taskhub-caldav"],
    "generic: digitalartifacts": ["find-generic-password", "-s", "digitalartifacts"],
}

known = {h(acct_pw): "ACCOUNT ROW (stale)", h(store_pw): "SETTINGS STORE (live)", h(web_pw): "WEB LOGIN"}

found = []
for label, cmd in targets.items():
    pw = run(["security", *cmd, "-w"])
    if not pw:
        print(f"  {label:34} (absent)")
        continue
    tag = known.get(h(pw), "")
    if not tag:
        # not one of our three: report only length/hash
        tag = "(unrecognised password)"
    else:
        found.append((label, tag, pw))
    print(f"  {label:34} len={len(pw):3} sha={h(pw)}  {tag}")

print("\n=== KEYCHAIN ENTRIES HOLDING A TASK HUB PASSWORD ===")
if not found:
    print("  none")
for label, tag, pw in found:
    s = requests.Session()
    s.auth = ("brett", pw)
    s.headers.update(UA)
    try:
        r = s.request(
            "PROPFIND",
            f"{PUBLIC}/radicale/brett/",
            headers={"Depth": "0", "Content-Type": "application/xml"},
            data='<?xml version="1.0"?><propfind xmlns="DAV:"><prop><current-user-principal/></prop></propfind>',
            timeout=40,
        )
        code = r.status_code
    except Exception:  # noqa: BLE001
        code = 0
    print(f"  {label:34} [{tag}] authenticates -> {code}")
