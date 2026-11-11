"""Which credential set does the Supernote plugin actually need?

Task Hub holds two independent credentials:

  * the WEB login (web_username / web_password) -- for the browser UI
  * the CALDAV login (username "brett" + a CalDAV password) -- for Radicale

Brett typed his web password into the plugin's Server Password field. The
plugin talks CalDAV, so it needs the second one.

This reads both from the container and the local secrets file (without
printing either), then tests every combination against Radicale over the
public hostname to show exactly which one is accepted.
"""

import hashlib
import json
import re
import subprocess

import requests


def ssh_probe() -> str:
    probe = (
        "import sys\n"
        'sys.path.insert(0, "/app")\n'
        "from app.db.models import Account\n"
        "from app.db.session import session_scope\n"
        "from app.crypto import decrypt_json\n"
        "from app.db import settings_store\n"
        "from app.web.setup import RADICALE_PASSWORD_KEY\n"
        "with session_scope() as db:\n"
        '    a = db.query(Account).filter_by(service="radicale").first()\n'
        "    c = decrypt_json(a.credentials)\n"
        '    print("ACCT_USER=" + (c.get("username") or ""))\n'
        '    print("ACCT_PW=" + (c.get("password") or c.get("secret") or ""))\n'
        "    print('STORE_USER=' + str(settings_store.get(db, settings_store.RADICALE_USERNAME)))\n"
        '    print("STORE_PW=" + str(decrypt_json(settings_store.get(db, RADICALE_PASSWORD_KEY)).get("password")))\n'
    )
    cmd = (
        "ssh -o BatchMode=yes -o ConnectTimeout=10 Brett.Gershon@192.168.1.199 "
        "\"docker exec -i -e PYTHONPATH=/app -w /app taskhub python3 -\" <<'PYEOF'\n"
        + probe
        + "PYEOF\n"
    )
    out = subprocess.run(cmd, shell=True, capture_output=True, text=True).stdout
    return dict(re.findall(r"^([A-Z_]+)=(.*)$", out, re.M))


def h(p: str) -> str:
    return hashlib.sha256(p.encode()).hexdigest()[:10] if p else None


env = ssh_probe()
acct_u = env.get("ACCT_USER", "")
acct_p = env.get("ACCT_PW", "")
store_u = env.get("STORE_USER", "")
store_p = env.get("STORE_PW", "")

web = json.load(
    open("/Users/brettgershon/.openclaw/workspace/main/.secrets/taskhub-account.json")
)
web_u, web_p = web["web_username"], web["web_password"]

print("=== CREDENTIAL SETS (hashes only, no plaintext) ===")
print(f"  WEB  login  : user={web_u!r} pwlen={len(web_p)} sha={h(web_p)}")
print(f"  CALDAV acct : user={acct_u!r} pwlen={len(acct_p)} sha={h(acct_p)}")
print(f"  CALDAV store: user={store_u!r} pwlen={len(store_p)} sha={h(store_p)}")
print(f"  -> acct pw == store pw ? {h(acct_p) == h(store_p)}")
print(f"  -> web pw  == caldav pw ? {h(web_p) == h(acct_p)}")


def test(label: str, u: str, p: str) -> int:
    s = requests.Session()
    s.auth = (u, p)
    s.headers["User-Agent"] = "Mozilla/5.0 Chrome/120 Safari/537.36"
    try:
        r = s.request(
            "PROPFIND",
            "https://taskhub.digitalartifacts.studio/radicale/brett/",
            headers={"Depth": "1", "Content-Type": "application/xml"},
            data=(
                '<?xml version="1.0"?><propfind xmlns="DAV:" '
                'xmlns:C="urn:ietf:params:xml:ns:caldav"><prop><displayname/>'
                "<resourcetype/><C:supported-calendar-component-set/></prop></propfind>"
            ),
            timeout=40,
        )
        print(f"  {label:44} user={u!r:26} -> {r.status_code}")
        return r.status_code
    except Exception as exc:  # noqa: BLE001
        print(f"  {label:44} EXC {type(exc).__name__}")
        return 0


print("\n=== AUTH MATRIX against Radicale (public hostname) ===")
test("CalDAV user + CalDAV pw  (CORRECT)", acct_u, acct_p)
test("CalDAV user + web pw (what you typed)", acct_u, web_p)
test("web user + web pw", web_u, web_p)
test("brett email + web pw", "brett.gershon@gmail.com", web_p)
test("brett email + CalDAV pw", "brett.gershon@gmail.com", acct_p)
