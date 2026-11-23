"""Isolate the ONE difference between a working and failing client.

Both of these speak HTTP/2 (version 20/30) to Cloudflare's edge, yet:
  requests.Session      -> 3/12 ok
  urllib3 PoolManager  -> 12/12 ok

So it is not the protocol. The difference is in what they SEND.

requests.Session sends, by default:
  Accept-Encoding: gzip, deflate
  Accept: */*
  Connection: keep-alive
  User-Agent: <whatever was set>

urllib3's PoolManager sends:
  Accept-Encoding: identity   (urllib3's own default)
  User-Agent: Python-urllib3/x
  Host

This bisects the headers one at a time against the urllib3 pool, which is
the reliable baseline, to find which one flips it.
"""

import urllib3

HOST = "taskhub.digitalartifacts.studio"
URL = f"https://{HOST}/login"
ROUNDS = 12

BASE_HDRS = {"User-Agent": "Mozilla/5.0 Chrome/120"}


def trial(label, extra):
    pool = urllib3.PoolManager()
    ok = fail = 0
    for _ in range(ROUNDS):
        try:
            r1 = pool.request("GET", URL, headers={**BASE_HDRS, **extra})
            r1.data
            r2 = pool.request("GET", URL, headers={**BASE_HDRS, **extra})
            r2.data
            ok += 1
        except Exception:  # noqa: BLE001
            fail += 1
    print(f"  {label:46} ok={ok:2} fail={fail:2}")


print("=== urllib3 pool, varying one header at a time ===")
trial("urllib3 defaults only", {})
trial("+ Accept-Encoding: gzip, deflate", {"Accept-Encoding": "gzip, deflate"})
trial("+ Accept-Encoding: identity", {"Accept-Encoding": "identity"})
trial("+ Accept: */*", {"Accept": "*/*"})
trial("+ Connection: keep-alive", {"Connection": "keep-alive"})
trial("+ all three (what requests sends)", {
    "Accept-Encoding": "gzip, deflate",
    "Accept": "*/*",
    "Connection": "keep-alive",
})

print("\n=== and the requests.Session equivalent for comparison ===")
import requests

for label, extra in [
    ("requests defaults", {}),
    ("requests, Accept-Encoding: identity", {"Accept-Encoding": "identity"}),
    ("requests, no Accept-Encoding", {"Accept-Encoding": None}),
]:
    ok = fail = 0
    for _ in range(ROUNDS):
        s = requests.Session()
        s.headers.update(BASE_HDRS)
        for k, v in extra.items():
            if v is None:
                s.headers.pop(k, None)
            else:
                s.headers[k] = v
        try:
            s.get(URL, timeout=30)
            s.get(URL, timeout=30)
            ok += 1
        except Exception:  # noqa: BLE001
            fail += 1
    print(f"  {label:46} ok={ok:2} fail={fail:2}")
