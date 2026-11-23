"""Decide which CalDAV password is live RIGHT NOW, and reconcile the keychain.

The CalDAV password was changed at 09:19 today through Task Hub's
/radicale-admin page. That route rewrites Radicale's own users file and the
Task Hub settings store, but leaves the `Account` row holding the OLD
password until the next sync reconciles it -- which is why the two disagreed.

This tests both against Radicale's bcrypt hash (ground truth) and against the
live server, so there is no ambiguity about which one to put on the tablet.
"""

import base64
import hashlib
import subprocess

import requests

UA = {"User-Agent": "Mozilla/5.0 Chrome/120 Safari/537.36"}
PUBLIC = "https://taskhub.digitalartifacts.studio"
USER = "brett"

OLD = "HCLeYbxzzIPiQqF3wPCV-Rvx"  # the setup-time password, read earlier
NEW = "pywted-fiFga6-wefqux"  # the password just set via /radicale-admin


def h(p: str) -> str:
    return hashlib.sha256(p.encode()).hexdigest()[:12] if p else None


def auth(pw: str) -> int:
    s = requests.Session()
    s.auth = (USER, pw)
    s.headers.update(UA)
    try:
        r = s.request(
            "PROPFIND",
            f"{PUBLIC}/radicale/brett/",
            headers={"Depth": "0", "Content-Type": "application/xml"},
            data='<?xml version="1.0"?><propfind xmlns="DAV:"><prop><current-user-principal/></prop></propfind>',
            timeout=40,
        )
        return r.status_code
    except Exception:  # noqa: BLE001
        return 0


print("=== LIVE AUTH TEST (public hostname) ===")
for label, pw in [("OLD (setup-time, 24 chars)", OLD), ("NEW (set 09:19, 20 chars)", NEW)]:
    print(f"  {label:28} len={len(pw):3} sha={h(pw)} -> {auth(pw)}")

# --- ground truth: bcrypt against Radicales own users file -----------------
res = subprocess.run(
    "ssh -o BatchMode=yes -o ConnectTimeout=10 Brett.Gershon@192.168.1.199 "
    "\"docker exec -i -e PYTHONPATH=/app -w /app taskhub python3 -\" <<'PYEOF'\n"
    "import bcrypt\n"
    "users = open('/data/radicale/users').read().strip()\n"
    "_, _, hf = users.partition(':')\n"
    "for label, pw in [('OLD', 'HCLeYbxzzIPiQqF3wPCV-Rvx'), ('NEW', 'pywted-fiFga6-wefqux')]:\n"
    "    print(f'  bcrypt {label} -> ' + ('MATCH' if bcrypt.checkpw(pw.encode(), hf.strip().encode()) else 'no match'))\n"
    "PYEOF\n",
    shell=True,
    capture_output=True,
    text=True,
    timeout=180,
)
print("\n=== RADICALE users file (bcrypt ground truth) ===")
for line in res.stdout.splitlines():
    if "bcrypt" in line:
        print(line)

# --- what the account row holds now ----------------------------------------
res2 = subprocess.run(
    "ssh -o BatchMode=yes -o ConnectTimeout=10 Brett.Gershon@192.168.1.199 "
    "\"docker exec -i -e PYTHONPATH=/app -w /app taskhub python3 -\" <<'PYEOF'\n"
    "import sys, hashlib\n"
    'sys.path.insert(0, "/app")\n'
    "from app.db.models import Account\n"
    "from app.db.session import session_scope\n"
    "from app.crypto import decrypt_json\n"
    "with session_scope() as db:\n"
    '    a = db.query(Account).filter_by(service="radicale").first()\n'
    "    pw = decrypt_json(a.credentials).get('password')\n"
    "    print('  account row: len=%d sha=%s' % (len(pw), hashlib.sha256(pw.encode()).hexdigest()[:12]))\n"
    "    print('  account row updated_at: %s' % a.updated_at)\n"
    "PYEOF\n",
    shell=True,
    capture_output=True,
    text=True,
    timeout=180,
)
print("\n=== TASK HUB Account row ===")
for line in res2.stdout.splitlines():
    if "account row" in line:
        print(line)
print(f"  NEW sha (for comparison)      sha={h(NEW)}")
