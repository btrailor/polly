"""The real question: is the fault in urllib3, or in the server path?

Results so far are confusing because the CLIENT differs between tests:

  python http.client   10/10 ok
  node fetch (undici)  10/10 ok
  python requests      ~40-60% fail
  curl (my test)       broken test, ignore

`requests` is http.client + urllib3's connection pool on top. So the
difference between "http.client ok" and "requests fails" is urllib3's
pooling, not the server.

This isolates urllib3 by using it DIRECTLY with explicit connection
control, and by comparing against http.client on the SAME host and the
SAME URL. If urllib3 fails where http.client succeeds on the same URL at
the same moment, the fault is in the client library's use of the
connection, not in Task Hub or Cloudflare.

It also tests the specific urllib3 behaviour that differs: urllib3 sends
`Connection: keep-alive` and reuses the socket; http.client above also
does, but sends the requests with different header ORDER and without
urllib3's default `Accept-Encoding: identity, gzip, deflate`.
"""

import http.client
import ssl
import urllib3

HOST = "taskhub.digitalartifacts.studio"
PATH = "/login"
ROUNDS = 12

ctx = ssl.create_default_context()
try:
    ctx.load_verify_locations("/etc/ssl/cert.pem")
except Exception:  # noqa: BLE001
    pass

print("=== A. urllib3 default pool (requests-style) ===")
http = urllib3.PoolManager()
ok = fail = 0
for _ in range(ROUNDS):
    try:
        r1 = http.request("GET", f"https://{HOST}{PATH}", headers={"User-Agent": "Mozilla/5.0"})
        r1.data
        r2 = http.request("GET", f"https://{HOST}{PATH}", headers={"User-Agent": "Mozilla/5.0"})
        r2.data
        ok += 1
    except Exception:  # noqa: BLE001
        fail += 1
print(f"  ok={ok} fail={fail}")

print("\n=== B. urllib3 with explicit Connection: close ===")
http2 = urllib3.PoolManager(headers={"Connection": "close"})
ok = fail = 0
for _ in range(ROUNDS):
    try:
        r = http2.request("GET", f"https://{HOST}{PATH}", headers={"User-Agent": "Mozilla/5.0"})
        r.data
        ok += 1
    except Exception:  # noqa: BLE001
        fail += 1
print(f"  ok={ok} fail={fail}")

print("\n=== C. urllib3 retrying pool ===")
http3 = urllib3.PoolManager(retries=urllib3.Retry(total=3, backoff_factor=0.2))
ok = fail = 0
for _ in range(ROUNDS):
    try:
        r = http3.request("GET", f"https://{HOST}{PATH}", headers={"User-Agent": "Mozilla/5.0"})
        r.data
        ok += 1
    except Exception:  # noqa: BLE001
        fail += 1
print(f"  ok={ok} fail={fail}")

print("\n=== D. http.client, SAME url, interleaved with urllib3 ===")
conn_ok = conn_fail = 0
pool = urllib3.PoolManager()
urllib_fail = 0
for _ in range(ROUNDS):
    # urllib3 first
    try:
        rr = pool.request("GET", f"https://{HOST}{PATH}", headers={"User-Agent": "Mozilla/5.0"})
        rr.data
    except Exception:  # noqa: BLE001
        urllib_fail += 1
    # then http.client on its own connection
    try:
        c = http.client.HTTPSConnection(HOST, 443, context=ctx, timeout=30)
        c.request("GET", PATH, headers={"User-Agent": "Mozilla/5.0"})
        resp = c.getresponse()
        resp.read()
        c.close()
        conn_ok += 1
    except Exception:  # noqa: BLE001
        conn_fail += 1
print(f"  urllib3 failures : {urllib_fail}/{ROUNDS}")
print(f"  http.client      : ok={conn_ok} fail={conn_fail}")

print("\n=== E. does requests fail on cloudflare.com too (not just my tunnel)? ===")
import requests

for label, url in [
    ("taskhub (my tunnel)", f"https://{HOST}{PATH}"),
    ("cloudflare.com (no tunnel)", "https://www.cloudflare.com/"),
    ("example.com (other CDN)", "https://example.com/"),
]:
    ok = fail = 0
    for _ in range(ROUNDS):
        s = requests.Session()
        try:
            s.get(url, timeout=30, headers={"User-Agent": "Mozilla/5.0"})
            s.get(url, timeout=30, headers={"User-Agent": "Mozilla/5.0"})
            ok += 1
        except Exception:  # noqa: BLE001
            fail += 1
    print(f"  {label:30} ok={ok} fail={fail}")
