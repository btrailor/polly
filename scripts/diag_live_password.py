"""Get the live CalDAV password unambiguously, then test keep-alive with it.

The earlier shell heredoc round-trip may have mangled a character, so the
password is now transferred base64-encoded, which survives any shell
quoting. Both stored candidates are retrieved that way and tested.

Then the keep-alive question is settled with the password that actually
authenticates.
"""

import base64
import json
import socket
import subprocess

import requests

USER = "brett"
PUBLIC = "https://taskhub.digitalartifacts.studio"

# --- retrieve both candidates, base64-encoded --------------------------------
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

print("=== CANDIDATE PASSWORDS (base64 round-trip, no shell mangling) ===")
print(f"  account row    len={len(acct_pw):3}")
print(f"  settings store len={len(store_pw):3}")
print(f"  web login      len={len(web_pw):3}")
print(f"  account == store ? {acct_pw == store_pw}")


def auth(pw: str) -> int:
    s = requests.Session()
    s.auth = (USER, pw)
    s.headers["User-Agent"] = "Mozilla/5.0 Chrome/120 Safari/537.36"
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


print("\n=== WHICH AUTHENTICATES? ===")
scores = {}
for label, pw in [
    ("account row", acct_pw),
    ("settings store", store_pw),
    ("web login", web_pw),
]:
    code = auth(pw)
    scores[label] = code
    print(f"  {label:18} -> {code}")

live = next(
    (pw for label, pw in [("account row", acct_pw), ("settings store", store_pw), ("web login", web_pw)]
     if scores[label] == 207),
    None,
)
if not live:
    print("\n  !! no candidate authenticated")
    raise SystemExit(1)
print(f"\n  LIVE CalDAV password found ({len(live)} chars)")

# --- keep-alive test with the live password --------------------------------
PROPFIND_BODY = (
    '<?xml version="1.0"?><propfind xmlns="DAV:" '
    'xmlns:C="urn:ietf:params:xml:ns:caldav"><prop><displayname/>'
    "<resourcetype/><C:supported-calendar-component-set/></prop></propfind>"
)
REPORT_BODY = (
    '<?xml version="1.0"?><C:calendar-query xmlns:D="DAV:" '
    'xmlns:C="urn:ietf:params:xml:ns:caldav"><D:prop><D:getetag/>'
    "<C:calendar-data/></D:prop><C:filter><C:comp-filter name=\"VCALENDAR\">"
    '<C:comp-filter name="VEVENT"/></C:comp-filter></C:filter></C:calendar-query>'
)
AUTH_HEADER = base64.b64encode(f"{USER}:{live}".encode()).decode()


def build(method: str, path: str, body: str) -> bytes:
    return (
        f"{method} {path} HTTP/1.1\r\n"
        "Host: taskhub.digitalartifacts.studio\r\n"
        f"Authorization: Basic {AUTH_HEADER}\r\n"
        "Depth: 1\r\n"
        "Content-Type: application/xml; charset=utf-8\r\n"
        f"Content-Length: {len(body.encode())}\r\n"
        "Connection: keep-alive\r\n"
        "\r\n"
        + body
    ).encode()


def read_one(sock):
    buf = b""
    while b"\r\n\r\n" not in buf:
        chunk = sock.recv(65536)
        if not chunk:
            return "<closed before headers>", 0
        buf += chunk
    head, _, rest = buf.partition(b"\r\n\r\n")
    status = head.split(b"\r\n")[0].decode("latin1")
    clen = None
    chunked = False
    for line in head.decode("latin1").split("\r\n")[1:]:
        low = line.lower()
        if low.startswith("content-length:"):
            clen = int(line.split(":", 1)[1].strip())
        if low.startswith("transfer-encoding:") and "chunked" in low:
            chunked = True
    body = rest
    if clen is not None:
        while len(body) < clen:
            chunk = sock.recv(65536)
            if not chunk:
                break
            body += chunk
    elif chunked:
        while not body.endswith(b"0\r\n\r\n"):
            chunk = sock.recv(65536)
            if not chunk:
                break
            body += chunk
    return status, len(body)


print("\n=== KEEP-ALIVE with the LIVE password ===")


def sequence(label, host, port, steps):
    print(f"\n  {label} ({host}:{port})")
    try:
        sock = socket.create_connection((host, port), timeout=40)
        sock.settimeout(40)
    except Exception as exc:  # noqa: BLE001
        print(f"    connect failed: {exc}")
        return
    try:
        for name, method, path, body in steps:
            sock.sendall(build(method, path, body))
            st, blen = read_one(sock)
            print(f"    {name:10} -> {st}  body={blen}B")
    except Exception as exc:  # noqa: BLE001
        print(f"    EXCEPTION {type(exc).__name__}: {exc}")
    finally:
        try:
            sock.close()
        except Exception:  # noqa: BLE001
            pass


steps = [
    ("PROPFIND", "PROPFIND", "/radicale/brett/", PROPFIND_BODY),
    ("REPORT 1", "REPORT", "/radicale/brett/calendar/", REPORT_BODY),
    ("REPORT 2", "REPORT", "/radicale/brett/calendar/", REPORT_BODY),
    ("REPORT 3", "REPORT", "/radicale/brett/calendar/", REPORT_BODY),
]
sequence("A. via proxy, ONE connection reused", "127.0.0.1", 8080, steps)
sequence("B. straight at NAS, ONE connection reused", "192.168.1.199", 9090, steps)
