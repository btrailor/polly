"""Raw-socket test of a REUSED keep-alive connection through the proxy.

A session test showed this pattern over the public hostname:

    PROPFIND discovery  -> 207
    REPORT on same session -> connection closed, no response at all

while a FRESH connection for each request worked every time, and the same
requests straight at the NAS worked every time.

That is exactly the plugin's flow -- discover, then list on the same
connection -- so it has to be understood before the tablet can be trusted.

This speaks HTTP/1.1 over a raw socket so the exact bytes can be read,
rather than going through a client library that retries and hides the fault.
"""

import socket
import sys

PROXY = ("127.0.0.1", 8080)
NAS = ("192.168.1.199", 9090)
PUBLIC_HOST = "taskhub.digitalartifacts.studio"

USER = "brett"
PW = "HCLeYbxzzIPiQqF3wPCV-Rvx"

import base64

AUTH = base64.b64encode(f"{USER}:{PW}".encode()).decode()

PROPFIND_REQ = (
    f"PROPFIND /radicale/brett/ HTTP/1.1\r\n"
    f"Host: {PUBLIC_HOST}\r\n"
    f"Authorization: Basic {AUTH}\r\n"
    "Depth: 1\r\n"
    "Content-Type: application/xml; charset=utf-8\r\n"
    "Content-Length: 200\r\n"
    "Connection: keep-alive\r\n"
    "\r\n"
    '<?xml version="1.0"?><propfind xmlns="DAV:" xmlns:C="urn:ietf:params:xml:ns:caldav"><prop><displayname/><resourcetype/><C:supported-calendar-component-set/></prop></propfind>'
)

REPORT_BODY = (
    '<?xml version="1.0"?><C:calendar-query xmlns:D="DAV:" '
    'xmlns:C="urn:ietf:params:xml:ns:caldav"><D:prop><D:getetag/>'
    "<C:calendar-data/></D:prop><C:filter><C:comp-filter name=\"VCALENDAR\">"
    '<C:comp-filter name="VEVENT"/></C:comp-filter></C:filter></C:calendar-query>'
)

REPORT_REQ = (
    f"REPORT /radicale/brett/calendar/ HTTP/1.1\r\n"
    f"Host: {PUBLIC_HOST}\r\n"
    f"Authorization: Basic {AUTH}\r\n"
    "Depth: 1\r\n"
    "Content-Type: application/xml; charset=utf-8\r\n"
    f"Content-Length: {len(REPORT_BODY)}\r\n"
    "Connection: keep-alive\r\n"
    "\r\n"
    + REPORT_BODY
)


def read_response(sock) -> tuple[str, int, int]:
    """Read one HTTP response; return (status_line, header_bytes, body_bytes)."""
    buf = b""
    while b"\r\n\r\n" not in buf:
        chunk = sock.recv(65536)
        if not chunk:
            return ("<closed before headers>", len(buf), 0)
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
            chunk = sock.recv(65536)
            if not chunk:
                break
            body += chunk
        body = body[:clen]
    elif chunked:
        # read until the terminating zero chunk
        while not body.endswith(b"0\r\n\r\n"):
            chunk = sock.recv(65536)
            if not chunk:
                break
            body += chunk
    return (status, len(headers), len(body))


def run(label, host, port, path_host=None):
    print(f"\n{'=' * 66}\n{label}  ({host}:{port})\n{'=' * 66}")
    try:
        sock = socket.create_connection((host, port), timeout=45)
    except Exception as exc:  # noqa: BLE001
        print(f"  connect failed: {exc}")
        return
    sock.settimeout(45)
    try:
        # ---- request 1 on the fresh connection
        sock.sendall(PROPFIND_REQ.encode())
        st, hb, bb = read_response(sock)
        print(f"  req1 PROPFIND : {st}  headers={hb}B body={bb}B")

        # ---- request 2 on the SAME connection
        sock.sendall(REPORT_REQ.encode())
        st, hb, bb = read_response(sock)
        print(f"  req2 REPORT   : {st}  headers={hb}B body={bb}B")

        # ---- request 3 on the SAME connection again
        sock.sendall(REPORT_REQ.encode())
        st, hb, bb = read_response(sock)
        print(f"  req3 REPORT   : {st}  headers={hb}B body={bb}B")
    except Exception as exc:  # noqa: BLE001
        print(f"  EXCEPTION {type(exc).__name__}: {exc}")
    finally:
        try:
            sock.close()
        except Exception:  # noqa: BLE001
            pass


def run_fresh(label, host, port):
    print(f"\n{label}: fresh connection per request")
    for i in range(3):
        try:
            sock = socket.create_connection((host, port), timeout=45)
            sock.settimeout(45)
            sock.sendall(REPORT_REQ.encode())
            st, hb, bb = read_response(sock)
            print(f"  run {i + 1}: {st}  headers={hb}B body={bb}B")
            sock.close()
        except Exception as exc:  # noqa: BLE001
            print(f"  run {i + 1}: EXCEPTION {type(exc).__name__}: {exc}")


run("A. through the PROXY, reusing the connection", *PROXY)
run("B. straight at the NAS, reusing the connection", *NAS)
run_fresh("C. through the PROXY, fresh connection each time", *PROXY)
