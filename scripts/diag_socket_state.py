"""What EXACTLY differs between a working and a failing second request?

Facts:
  * fresh session per request      -> 10/10 ok
  * reused session                 -> ~40-80% fail
  * client sending Connection: close -> still fails (8/10)
  * urllib3 with retries           -> 10/10 ok
  * node/undici                    -> 10/10 ok
  * example.com / cloudflare.com reused -> 10/10 ok

"Connection: close" failing while "fresh session" works is the strange
part, and it points at one thing: requests REUSES a socket even when the
client asked for close, because urllib3 pools by (host, port) and a
`Connection: close` response just marks that socket as not reusable --
it does not stop the pool from handing out a DIFFERENT, already-idle
socket on the next call.

So the real variable is: which socket does the pool hand back, and is that
socket still good? The edge closes idle sockets after a short time; a
socket that sat idle between requests is stale.

This inspects the actual socket state: whether the server sent a
`Connection: close`, whether the pool reused the socket, and what the
second request's response headers say.
"""

import http.client
import ssl
import time

import requests
import urllib3

BASE_HOST = "taskhub.digitalartifacts.studio"
URL = f"https://{BASE_HOST}/login"

print("=== A. does the ORIGIN send Connection: close? ===")
for _ in range(3):
    r = requests.get(URL, timeout=30, headers={"User-Agent": "Mozilla/5.0"})
    print(f"  status={r.status_code}  connection={r.headers.get('Connection')!r}  "
          f"keep-alive={r.headers.get('Keep-Alive')!r}")

print("\n=== B. what does the EDGE send? ===")
for _ in range(3):
    r = requests.get(URL, timeout=30, headers={"User-Agent": "Mozilla/5.0"})
    interesting = {
        k: v
        for k, v in r.headers.items()
        if k.lower() in ("connection", "keep-alive", "transfer-encoding", "content-length", "server", "cf-ray")
    }
    print(f"  {interesting}")

print("\n=== C. low-level: two requests on ONE socket, reading raw ===")
ctx = ssl.create_default_context()
try:
    ctx.load_verify_locations("/etc/ssl/cert.pem")
except Exception:  # noqa: BLE001
    pass

for attempt in range(6):
    sock = socket = None
    try:
        raw = __import__("socket").create_connection((BASE_HOST, 443), timeout=20)
        sock = ctx.wrap_socket(raw, server_hostname=BASE_HOST)
        sock.settimeout(20)
        req = (
            f"GET /login HTTP/1.1\r\nHost: {BASE_HOST}\r\n"
            "User-Agent: Mozilla/5.0\r\nConnection: keep-alive\r\n\r\n"
        )
        sock.sendall(req.encode())
        buf = b""
        while b"\r\n\r\n" not in buf:
            c = sock.recv(65536)
            if not c:
                break
            buf += c
        head1 = buf.split(b"\r\n\r\n")[0].decode("latin1")
        clen = 0
        for line in head1.split("\r\n")[1:]:
            if line.lower().startswith("content-length:"):
                clen = int(line.split(":", 1)[1].strip())
        while len(buf.split(b"\r\n\r\n", 1)[1]) < clen:
            c = sock.recv(65536)
            if not c:
                break
            buf += c
        # second request on the SAME socket
        sock.sendall(req.encode())
        buf2 = b""
        while b"\r\n\r\n" not in buf2:
            c = sock.recv(65536)
            if not c:
                break
            buf2 += c
        status2 = buf2.split(b"\r\n")[0].decode("latin1") if buf2 else "<CLOSED>"
        hdr2 = buf2.split(b"\r\n\r\n")[0].decode("latin1")
        conn_hdr = [ln for ln in hdr2.split("\r\n") if ln.lower().startswith("connection")]
        print(f"  attempt {attempt + 1}: second -> {status2!r} {conn_hdr}")
    except Exception as exc:  # noqa: BLE001
        print(f"  attempt {attempt + 1}: EXCEPTION {type(exc).__name__}: {str(exc)[:100]}")
    finally:
        if sock:
            try:
                sock.close()
            except Exception:  # noqa: BLE001
                pass

print("\n=== D. urllib3 pool: is the socket REUSED, and does it break? ===")
pool = urllib3.PoolManager()
for attempt in range(6):
    try:
        r1 = pool.request("GET", URL, headers={"User-Agent": "Mozilla/5.0"})
        r1.data
        sock_reused = pool.connection_from_host(BASE_HOST)._get_conn()
        r2 = pool.request("GET", URL, headers={"User-Agent": "Mozilla/5.0"})
        r2.data
        print(f"  attempt {attempt + 1}: first={r1.status} second={r2.status} (ok)")
    except Exception as exc:  # noqa: BLE001
        print(f"  attempt {attempt + 1}: first={r1.status if 'r1' in dir() else '?'} FAIL {type(exc).__name__}")
        pool.clear()
