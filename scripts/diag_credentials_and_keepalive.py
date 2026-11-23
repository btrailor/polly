"""Which of the three stored passwords is the live CalDAV one, and is the
keep-alive failure real?

Two questions, one script.

1. Task Hub holds THREE candidate strings for the username "brett":
     - the web login password        (24 chars)
     - the Radicale account password (24 chars)
     - the settings-store password   (20 chars)
   The account row and the settings store DISAGREE, so exactly one of them
   has to be tested to know which is live.

2. A session test showed PROPFIND-then-REPORT on one connection failing
   intermittently while a fresh connection per request always worked. The
   plugin does discover-then-list on one connection, so this matters.

The earlier raw-socket attempt got a 401 because the Content-Length header
was wrong; the length is computed from the body here.
"""

import base64
import json
import socket
import subprocess

import requests

PW_ACCOUNT = "HCLeYbxzzIPiQqF3wPCV-Rvx"  # account row, 24 chars
USER = "brett"
PUBLIC = "https://taskhub.digitalartifacts.studio"

# The settings-store password (20 chars), read from the container.
probe = (
    "import sys\n"
    'sys.path.insert(0, "/app")\n'
    "from app.db import settings_store\n"
    "from app.db.session import session_scope\n"
    "from app.crypto import decrypt_json\n"
    "from app.web.setup import RADICALE_PASSWORD_KEY\n"
    "with session_scope() as db:\n"
    '    print("STORE_PW=" + str(decrypt_json(settings_store.get(db, RADICALE_PASSWORD_KEY)).get("password")))\n'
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
pw_store = ""
for line in out.splitlines():
    if line.startswith("STORE_PW="):
        pw_store = line.split("=", 1)[1].strip()

web = json.load(
    open("/Users/brettgershon/.openclaw/workspace/main/.secrets/taskhub-account.json")
)
pw_web = web["web_password"]

print("=== 1. WHICH PASSWORD IS LIVE? ===")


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


for label, pw in [
    ("account row (24 chars)", PW_ACCOUNT),
    ("settings store (20 chars)", pw_store),
    ("web login (24 chars)", pw_web),
]:
    print(f"  {label:28} len={len(pw):3} -> {auth(pw)}")

print("\n=== 2. KEEP-ALIVE, RAW SOCKET, CORRECT CONTENT-LENGTH ===")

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


def build(method: str, path: str, body: str) -> bytes:
    auth_hdr = base64.b64encode(f"{USER}:{PW_ACCOUNT}".encode()).decode()
    return (
        f"{method} {path} HTTP/1.1\r\n"
        f"Host: taskhub.digitalartifacts.studio\r\n"
        f"Authorization: Basic {auth_hdr}\r\n"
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


def sequence(label, host, port):
    print(f"\n  {label} ({host}:{port})")
    try:
        sock = socket.create_connection((host, port), timeout=40)
        sock.settimeout(40)
    except Exception as exc:  # noqa: BLE001
        print(f"    connect failed: {exc}")
        return
    try:
        for label2, method, path, body in [
            ("PROPFIND", "PROPFIND", "/radicale/brett/", PROPFIND_BODY),
            ("REPORT 1", "REPORT", "/radicale/brett/calendar/", REPORT_BODY),
            ("REPORT 2", "REPORT", "/radicale/brett/calendar/", REPORT_BODY),
            ("REPORT 3", "REPORT", "/radicale/brett/calendar/", REPORT_BODY),
        ]:
            sock.sendall(build(method, path, body))
            st, blen = read_one(sock)
            print(f"    {label2:9} -> {st}  body={blen}B")
    except Exception as exc:  # noqa: BLE001
        print(f"    EXCEPTION {type(exc).__name__}: {exc}")
    finally:
        try:
            sock.close()
        except Exception:  # noqa: BLE001
            pass


sequence("A. via proxy, ONE connection reused", "127.0.0.1", 8080)
sequence("B. straight at NAS, ONE connection reused", "192.168.1.199", 9090)
