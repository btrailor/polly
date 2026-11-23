"""What does the proxy actually put on the wire for a REPORT?

The tunnel intermittently drops a connection that is REUSED after a large
response, while a fresh connection always works and the proxy on its own is
flawless. The proxy is HTTP/1.1 and reuses the client connection, so the
exact response bytes matter -- especially whether the body is framed with
Content-Length or chunked, and whether a stray chunk terminator follows a
response the tunnel has already finished reading.

This reads the raw bytes straight off the socket from the proxy, so nothing
is hidden by a client library.
"""

import base64
import socket
import subprocess

PW = subprocess.run(
    ["security", "find-generic-password", "-s", "openclaw-taskhub-caldav", "-a", "brett", "-w"],
    capture_output=True,
    text=True,
    timeout=60,
).stdout.strip()
AUTH = base64.b64encode(f"brett:{PW}".encode()).decode()

REPORT_BODY = (
    '<?xml version="1.0"?><C:calendar-query xmlns:D="DAV:" '
    'xmlns:C="urn:ietf:params:xml:ns:caldav"><D:prop><D:getetag/>'
    "<C:calendar-data/></D:prop><C:filter><C:comp-filter name=\"VCALENDAR\">"
    '<C:comp-filter name="VEVENT"/></C:comp-filter></C:filter></C:calendar-query>'
)


def build(method: str, path: str, body: str) -> bytes:
    return (
        f"{method} {path} HTTP/1.1\r\n"
        "Host: taskhub.digitalartifacts.studio\r\n"
        f"Authorization: Basic {AUTH}\r\n"
        "Depth: 1\r\n"
        "Content-Type: application/xml; charset=utf-8\r\n"
        f"Content-Length: {len(body.encode())}\r\n"
        "Connection: keep-alive\r\n"
        "\r\n"
        + body
    ).encode()


def read_all_available(sock, wait=1.5):
    """Drain whatever the server sends, including anything AFTER the body."""
    sock.settimeout(wait)
    buf = b""
    try:
        while True:
            chunk = sock.recv(65536)
            if not chunk:
                break
            buf += chunk
    except socket.timeout:
        pass
    return buf


sock = socket.create_connection(("127.0.0.1", 8080), timeout=30)
sock.settimeout(30)

print("=== REPORT via proxy, then keep reading for stray bytes ===")
sock.sendall(build("REPORT", "/radicale/brett/calendar/", REPORT_BODY))
data = read_all_available(sock, wait=3.0)

head, sep, body = data.partition(b"\r\n\r\n")
print("\n--- RESPONSE HEADERS ---")
print(head.decode("latin1"))
print(f"\n--- body bytes: {len(body)} ---")
print("first 200:", body[:200].decode("latin1", "replace"))
print("last 120:", body[-120:].decode("latin1", "replace"))

# Anything after the declared body is the smoking gun.
clen = None
chunked = False
for line in head.decode("latin1").split("\r\n"):
    low = line.lower()
    if low.startswith("content-length:"):
        clen = int(line.split(":", 1)[1].strip())
    if low.startswith("transfer-encoding:") and "chunked" in low:
        chunked = True

print(f"\n--- framing ---")
print(f"  Content-Length: {clen}")
print(f"  chunked:        {chunked}")
if clen is not None:
    extra = body[clen:]
    print(f"  body after declared length: {len(extra)} bytes -> {extra[:120]!r}")
    print("  STRAY BYTES AFTER BODY" if extra else "  clean: no trailing bytes")
elif chunked:
    terminator = b"0\r\n\r\n"
    ends_clean = body.endswith(terminator)
    print(f"  ends with chunk terminator: {ends_clean}")
    print(f"  tail: {body[-40:]!r}")

sock.close()
