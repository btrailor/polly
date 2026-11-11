"""Does forcing HTTP/1.1 fix the reused-connection failure for `requests`?

Everything else has been ruled out. The one remaining structural
difference is the protocol:

  requests  -> negotiates HTTP/2 (version 20/30) -> reused connection fails
  urllib3   -> also HTTP/2 in section B, but 12/12 clean (so not decisive)
  node      -> HTTP/1.1 -> 12/12 clean
  http.client (HTTP/1.1) -> 12/12 clean
  curl --http2 on one connection -> 10/10 clean

This forces `requests` down to HTTP/1.1 by restricting ALPN, and forces
urllib3 up to HTTP/2 if it can, so the protocol question is settled.

Why it matters: React Native's fetch uses HTTP/2 (OkHttp on Android,
NSURLSession on iOS) and retries stale pooled connections. If HTTP/2 reuse
is the trigger, the tablet needs a different answer than a desktop client.
"""

import ssl

import requests
import urllib3
from urllib3.util.ssl_ import create_urllib3_context

HOST = "taskhub.digitalartifacts.studio"
URL = f"https://{HOST}/login"
ROUNDS = 12


class HTTP1OnlyAdapter(requests.adapters.HTTPAdapter):
    """Restricts ALPN to http/1.1 so requests cannot negotiate HTTP/2."""

    def init_poolmanager(self, *args, **kwargs):
        ctx = create_urllib3_context()
        ctx.set_alpn_protocols(["http/1.1"])
        kwargs["ssl_context"] = ctx
        super().init_poolmanager(*args, **kwargs)


def trial_requests(label, adapter=None):
    ok = fail = 0
    versions = set()
    for _ in range(ROUNDS):
        s = requests.Session()
        s.headers["User-Agent"] = "Mozilla/5.0 Chrome/120"
        if adapter is not None:
            s.mount("https://", adapter)
        try:
            r1 = s.get(URL, timeout=30)
            versions.add(r1.raw.version)
            r2 = s.get(URL, timeout=30)
            versions.add(r2.raw.version)
            ok += 1
        except Exception:  # noqa: BLE001
            fail += 1
    print(f"  {label:44} ok={ok:2} fail={fail:2}  versions: {sorted(versions)}")


print("=== requests, protocol forced ===")
trial_requests("requests, default (ALPN h2 allowed)")
trial_requests("requests, ALPN forced to http/1.1", HTTP1OnlyAdapter())

print("\n=== urllib3 PoolManager, ALPN forced ===")
for label, protocols in [("urllib3, http/1.1 only", ["http/1.1"]), ("urllib3, http/2 only", ["h2", "http/1.1"])]:
    ctx = create_urllib3_context()
    ctx.set_alpn_protocols(protocols)
    pool = urllib3.PoolManager(ssl_context=ctx)
    ok = fail = 0
    versions = set()
    for _ in range(ROUNDS):
        try:
            r1 = pool.request("GET", URL, headers={"User-Agent": "Mozilla/5.0"})
            r1.data
            versions.add(r1.version)
            r2 = pool.request("GET", URL, headers={"User-Agent": "Mozilla/5.0"})
            r2.data
            ok += 1
        except Exception:  # noqa: BLE001
            fail += 1
    print(f"  {label:44} ok={ok:2} fail={fail:2}  versions: {sorted(versions)}")
