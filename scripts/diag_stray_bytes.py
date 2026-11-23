"""Does the proxy leave STRAY BYTES on a connection after a response?

The tunnel's log showed errors of the form:

    Unsolicited response received on idle HTTP channel starting with "0\r\n\r\n"

That is a chunked-transfer terminator arriving on a connection the tunnel had
already finished with. If the proxy writes one of those after a response
whose body was empty (a 304 or a 204), the tunnel's pooled origin connection
desyncs -- and the NEXT client request that lands on that poisoned
connection fails with "connection closed without response".

That matches the symptom exactly: first request fine, second request on a
reused connection fails, a fresh connection always works.

This reads the raw socket, and after reading each response waits to see
whether ANY further bytes arrive on that connection.
"""

import socket
import subprocess
import time

PW = subprocess.run(
    ["security", "find-generic-password", "-s", "openclaw-taskhub-caldav", "-a", "brett", "-w"],
    capture_output=True,
    text=True,
    timeout=60,
).stdout.strip()

import base64

AUTH = base64.b64encode(f"brett:{PW}".encode()).decode()

PROPFIND_BODY = (
    '<?xml version="1.0"?><propfind xmlns="DAV:" '
    'xmlns:C="urn:ietf:params:xml:ns:caldav"><prop><displayname/>'
    "<resourcetype/><C:supported-calendar-component-set/></prop></propfind>"
)


def build(method, path, body="", extra=""):
    head = (
        f"{method} {path} HTTP/1.1\r\n"
        "Host: taskhub.digitalartifacts.studio\r\n"
        f"Authorization: Basic {AUTH}\r\n"
        "Depth: 1\r\n"
        "Content-Type: application/xml; charset=utf-8\r\n"
    )
    if body:
        head += f"Content-Length: {len(body.encode())}\r\n"
    else:
        head += "Content-Length: 0\r\n"
    head += "Connection: keep-alive\r\n" + extra + "\r\n" + body
    return head.encode()


def read_response(sock):
    """Read one response. Returns (status, headers, body_len, trailing_bytes)."""
    buf = b""
    while b"\r\n\r\n" not in buf:
        chunk = sock.recv(65536)
        if not chunk:
            return "<closed>", b"", 0, b""
        buf += chunk
    head, _, rest = buf.partition(b"\r\n\r\n")
    status = head.split(b"\r\n")[0].decode("latin1")
    headers = head.decode("latin1")
    clen = None
    chunked = "chunked" in headers.lower() and "transfer-encoding" in headers.lower()
    bodyless = any(
        f" {code} " in status for code in ("204", "304")
    )
    for line in headers.split("\r\n")[1:]:
        if line.lower().startswith("content-length:"):
            clen = int(line.split(":", 1)[1].strip())
    body = rest
    if clen is not None:
        while len(body) < clen:
            c = sock.recv(65536)
            if not c:
                break
            body += c
        trailing = body[clen:]
    elif chunked and not bodyless:
        while not body.endswith(b"0\r\n\r\n"):
            c = sock.recv(65536)
            if not c:
                break
            body += c
        # strip the terminator and anything after it
        idx = body.rfind(b"0\r\n\r\n")
        trailing = body[idx + 5:] if idx != -1 else b""
        body = body[: idx + 5] if idx != -1 else body
    else:
        trailing = b""
    return status, headers, len(body), trailing


def check(label, method, path, body="", extra=""):
    sock = socket.create_connection(("127.0.0.1", 8080), timeout=20)
    sock.settimeout(20)
    try:
        sock.sendall(build(method, path, body, extra))
        status, headers, blen, trailing = read_response(sock)
        # wait to see whether the server writes anything more
        sock.settimeout(3.0)
        extra_bytes = b""
        try:
            while True:
                c = sock.recv(65536)
                if not c:
                    extra_bytes += b"<EOF>"
                    break
                extra_bytes += c
        except socket.timeout:
            pass
        te = [ln for ln in headers.split("\r\n") if ln.lower().startswith("transfer-encoding")]
        print(f"\n  {label}")
        print(f"    status      : {status}")
        print(f"    framing     : {te or ['content-length']}")
        print(f"    body        : {blen}B   trailing-in-read: {trailing!r}")
        print(f"    AFTER RESPONSE, further bytes on the socket: {extra_bytes[:80]!r}")
        if extra_bytes:
            print("    *** STRAY BYTES AFTER THE RESPONSE ***")
    except Exception as exc:  # noqa: BLE001
        print(f"\n  {label}\n    EXCEPTION {type(exc).__name__}: {exc}")
    finally:
        sock.close()


print("=== responses that should have NO body ===")
check("304 Not Modified (If-None-Match)", "GET", "/radicale/brett/tasks/", extra="If-None-Match: W/\"x\"\r\n")
check("204-style empty body", "PROPFIND", "/radicale/brett/", PROPFIND_BODY)

print("\n=== normal responses ===")
check("GET collection ics", "GET", "/radicale/brett/tasks/")
check("PROPFIND discovery", "PROPFIND", "/radicale/brett/", PROPFIND_BODY)
