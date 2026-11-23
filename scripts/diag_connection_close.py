"""Can the ORIGIN eliminate the stale-connection failure?

Established:
  * every request on a FRESH connection works 8/8 (524 and 240 events)
  * a REUSED connection drops ~40-80% of the time
  * the edge closes idle keep-alive connections quickly
  * clients that retry (undici, OkHttp, NSURLSession) ride through it

The origin controls one lever: whether it closes the connection after each
response. If the origin says `Connection: close`, the client cannot reuse
the socket, so every request starts on a fresh connection -- which is the
case that has never once failed.

This tests that lever before changing anything, using the client-side
header first (a client sending `Connection: close` forces the same thing):
if a client that asks for close always succeeds, an origin that closes will
too.
"""

import requests

BASE = "https://taskhub.digitalartifacts.studio"
ROUNDS = 10

print("=== A. client sends Connection: close (origin must close) ===")
ok = fail = 0
for _ in range(ROUNDS):
    s = requests.Session()
    s.headers["User-Agent"] = "Mozilla/5.0 Chrome/120 Safari/537.36"
    s.headers["Connection"] = "close"
    try:
        s.get(f"{BASE}/login", timeout=30)
        s.get(f"{BASE}/login", timeout=30)
        ok += 1
    except Exception:  # noqa: BLE001
        fail += 1
print(f"  ok={ok} fail={fail}")

print("\n=== B. baseline: client keeps the connection alive ===")
ok = fail = 0
for _ in range(ROUNDS):
    s = requests.Session()
    s.headers["User-Agent"] = "Mozilla/5.0 Chrome/120 Safari/537.36"
    try:
        s.get(f"{BASE}/login", timeout=30)
        s.get(f"{BASE}/login", timeout=30)
        ok += 1
    except Exception:  # noqa: BLE001
        fail += 1
print(f"  ok={ok} fail={fail}")

print("\n=== C. keep-alive, but a fresh session per request (always fresh conn) ===")
ok = fail = 0
for _ in range(ROUNDS):
    try:
        requests.get(f"{BASE}/login", timeout=30, headers={"User-Agent": "Mozilla/5.0"})
        requests.get(f"{BASE}/login", timeout=30, headers={"User-Agent": "Mozilla/5.0"})
        ok += 1
    except Exception:  # noqa: BLE001
        fail += 1
print(f"  ok={ok} fail={fail}")
