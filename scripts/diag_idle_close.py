"""Is the dropped second request an IDLE CLOSE that clients retry around?

Node passed 10/10 on a reused connection while Python requests failed ~40%.
undici (Node's HTTP stack) automatically retries a request when a pooled
connection turns out to have been closed by the server; urllib3 does not
retry by default. That difference would explain everything -- the edge
closes idle keep-alive connections quickly, and the two clients differ only
in whether they retry.

This tests that directly:
  * urllib3 with retries enabled
  * the same request with a DELAY before the second request, which should
    make the failure WORSE if it is an idle timeout
  * whether the failure rate depends on how fast the second request follows

This matters for the tablet: React Native's fetch is built on OkHttp
(Android) and NSURLSession (iOS), and whether it retries determines if the
Supernote sees empty calendars.
"""

import time

import requests
import urllib3

URL = "https://taskhub.digitalartifacts.studio/login"
ROUNDS = 10

print("=== A. requests with NO retry (default) ===")
ok = fail = 0
for _ in range(ROUNDS):
    s = requests.Session()
    try:
        s.get(URL, timeout=30)
        s.get(URL, timeout=30)
        ok += 1
    except Exception:  # noqa: BLE001
        fail += 1
print(f"  ok={ok} fail={fail}")

print("\n=== B. urllib3 with retries=3 (what undici does automatically) ===")
http = urllib3.PoolManager(retries=urllib3.Retry(total=3, backoff_factor=0.1))
ok = fail = 0
for _ in range(ROUNDS):
    try:
        r = http.request("GET", URL, headers={"User-Agent": "Mozilla/5.0"})
        r.data
        r2 = http.request("GET", URL, headers={"User-Agent": "Mozilla/5.0"})
        r2.data
        ok += 1
    except Exception:  # noqa: BLE001
        fail += 1
print(f"  ok={ok} fail={fail}")

print("\n=== C. delay before the second request (idle-close test) ===")
for delay in (0.0, 0.25, 0.5, 1.0, 2.0, 5.0):
    ok = fail = 0
    for _ in range(ROUNDS):
        s = requests.Session()
        try:
            s.get(URL, timeout=30)
            time.sleep(delay)
            s.get(URL, timeout=30)
            ok += 1
        except Exception:  # noqa: BLE001
            fail += 1
    print(f"  delay={delay:4.2f}s  ok={ok:2} fail={fail:2}  ({100 * fail // ROUNDS:3d}% drop)")

print("\n=== D. many requests on one session (does it degrade?) ===")
s = requests.Session()
for i in range(8):
    try:
        r = s.get(URL, timeout=30)
        print(f"  request {i + 1}: {r.status_code}")
    except Exception as exc:  # noqa: BLE001
        print(f"  request {i + 1}: FAIL {type(exc).__name__}")
        s = requests.Session()  # recover so the run continues
