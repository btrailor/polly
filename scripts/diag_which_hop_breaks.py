"""Which hop breaks a REUSED connection?

Discovery (PROPFIND) then listing (REPORT) on ONE connection fails through
the public hostname, while a fresh connection per request always works and
the same requests straight at the NAS always work. The Supernote plugin
does exactly discover-then-list, so this has to be pinned to a hop.

Four paths are compared, all reusing a single connection:

  1. requests  -> proxy direct      (127.0.0.1:8080, no tunnel)
  2. requests  -> public hostname   (tunnel + proxy)
  3. raw socket-> proxy direct
  4. raw socket-> public hostname   (tunnel + proxy)

A raw socket shows the exact bytes, so a mangled chunked terminator is
visible where a client library would just report "connection closed".
"""

import base64
import socket
import subprocess

import requests

PW = subprocess.run(
    ["security", "find-generic-password", "-s", "openclaw-taskhub-caldav", "-a", "brett", "-w"],
    capture_output=True,
    text=True,
    timeout=60,
).stdout.strip()

USER = "brett"
AUTH = base64.b64encode(f"{USER}:{PW}".encode()).decode()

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


def build(method: str, path: str, body: str, host: str) -> bytes:
    return (
        f"{method} {path} HTTP/1.1\r\n"
        f"Host: {host}\r\n"
        f"Authorization: Basic {AUTH}\r\n"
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
            return "<closed before headers>", 0, ""
        buf += chunk
    head, _, rest = buf.partition(b"\r\n\r\n")
    status = head.split(b"\r\n")[0].decode("latin1")
    headers = head.decode("latin1")
    clen = None
    chunked = False
    for line in headers.split("\r\n")[1:]:
        low = line.lower()
        if low.startswith("content-length:"):
            clen = int(line.split(":", 1)[1].strip())
        if low.startswith("transfer-encoding:") and "chunked" in low:
            chunked = True
    body = rest
    if clen is not None:
        while len(body) < clen:
            c = sock.recv(65536)
            if not c:
                break
            body += c
        body = body[:clen]
    elif chunked:
        while not body.endswith(b"0\r\n\r\n"):
            c = sock.recv(65536)
            if not c:
                break
            body += c
    interesting = [ln for ln in headers.split("\r\n") if ln.lower().startswith(("content-length", "transfer-encoding", "connection"))]
    return status, len(body), " | ".join(interesting)


def raw_sequence(label, host, port, url_host):
    print(f"\n  {label}")
    try:
        sock = socket.create_connection((host, port), timeout=40)
        sock.settimeout(40)
    except Exception as exc:  # noqa: BLE001
        print(f"    connect failed: {exc}")
        return
    try:
        for name, method, path, body in [
            ("PROPFIND", "PROPFIND", "/radicale/brett/", PROPFIND_BODY),
            ("REPORT 1", "REPORT", "/radicale/brett/calendar/", REPORT_BODY),
            ("REPORT 2", "REPORT", "/radicale/brett/calendar/", REPORT_BODY),
        ]:
            sock.sendall(build(method, path, body, url_host))
            st, blen, hdrs = read_one(sock)
            print(f"    {name:9} -> {st}  body={blen}B  [{hdrs}]")
    except Exception as exc:  # noqa: BLE001
        print(f"    EXCEPTION {type(exc).__name__}: {exc}")
    finally:
        try:
            sock.close()
        except Exception:  # noqa: BLE001
            pass


def requests_sequence(label, url):
    print(f"\n  {label}")
    s = requests.Session()
    s.auth = (USER, PW)
    s.headers["User-Agent"] = "Mozilla/5.0 Chrome/120 Safari/537.36"
    for name, method, path, body in [
        ("PROPFIND", "PROPFIND", "/radicale/brett/", PROPFIND_BODY),
        ("REPORT 1", "REPORT", "/radicale/brett/calendar/", REPORT_BODY),
        ("REPORT 2", "REPORT", "/radicale/brett/calendar/", REPORT_BODY),
    ]:
        try:
            r = s.request(
                method,
                url + path,
                headers={"Depth": "1", "Content-Type": "application/xml"},
                data=body.encode(),
                timeout=90,
            )
            hdr = r.headers.get("Content-Length") or r.headers.get("Transfer-Encoding")
            print(f"    {name:9} -> {r.status_code}  body={len(r.content)}B  [{hdr}]")
        except Exception as exc:  # noqa: BLE001
            print(f"    {name:9} -> FAIL {type(exc).__name__}: {str(exc)[:70]}")


PUBLIC = "https://taskhub.digitalartifacts.studio"
PROXY = "http://127.0.0.1:8080"

print("=== REUSING ONE CONNECTION THROUGHOUT ===")
requests_sequence("1. requests -> proxy direct (no tunnel)", PROXY)
requests_sequence("2. requests -> public hostname (tunnel + proxy)", PUBLIC)
raw_sequence("3. raw socket -> proxy direct", "127.0.0.1", 8080, "taskhub.digitalartifacts.studio")
raw_sequence("4. raw socket -> public hostname", "taskhub.digitalartifacts.studio", 443, "taskhub.digitalartifacts.studio")
