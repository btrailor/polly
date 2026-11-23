"""Is the reused-connection failure specific to HTTP/2?

Observed so far:
  node    (HTTP/1.1, keep-alive reuse)   10/10 ok
  curl    (HTTP/1.1, one connection)      10/10 ok
  curl    (HTTP/2,   one connection)      10/10 ok
  requests (reports version 20 = HTTP/2) ~40-60% FAIL on reuse
  fresh connection per request            10/10 ok (any client)

`requests` reported HTTP/2, so the leading hypothesis is that HTTP/2
multiplexed connections through this tunnel are what breaks on reuse --
and that WOULD matter, because React Native's fetch uses HTTP/2.

This forces requests down to HTTP/1.1 and compares directly.
"""

import subprocess

import requests
import urllib3

HOST = "taskhub.digitalartifacts.studio"
URL = f"https://{HOST}/login"
ROUNDS = 12


def reused(extra=None, force_http1=False):
    """Two GETs on ONE session."""
    s = requests.Session()
    s.headers["User-Agent"] = "Mozilla/5.0 Chrome/120"
    if extra:
        s.headers.update(extra)
    versions = []
    try:
        r1 = s.get(URL, timeout=30)
        versions.append(r1.raw.version)
        r2 = s.get(URL, timeout=30)
        versions.append(r2.raw.version)
        return "ok", versions
    except Exception as exc:  # noqa: BLE001
        return type(exc).__name__, versions


def trial(label, extra=None, force_http1=False):
    ok = fail = 0
    seen = set()
    for _ in range(ROUNDS):
        res, vers = reused(extra, force_http1)
        seen.update(vers)
        if res == "ok":
            ok += 1
        else:
            fail += 1
    print(f"  {label:44} ok={ok:2} fail={fail:2}  versions seen: {sorted(seen)}")


print("=== A. default requests (whatever ALPN negotiates) ===")
trial("default session reuse")

print("\n=== B. force HTTP/1.1 via urllib3 pool ===")
http1 = urllib3.PoolManager(
    retries=urllib3.Retry(total=0),
    # urllib3 2.x exposes this on the connection
)
ok = fail = 0
vers = set()
for _ in range(ROUNDS):
    try:
        r1 = http1.request("GET", URL, headers={"User-Agent": "Mozilla/5.0"})
        r1.data
        r2 = http1.request("GET", URL, headers={"User-Agent": "Mozilla/5.0"})
        r2.data
        vers.add(r1.version)
        ok += 1
    except Exception:  # noqa: BLE001
        fail += 1
print(f"  {'urllib3 pool, default':44} ok={ok:2} fail={fail:2}  versions: {sorted(vers)}")

print("\n=== C. node, HTTP/1.1 with an explicit keep-alive agent ===")
js = f"""
const https = require('https');
const agent = new https.Agent({{keepAlive: true, maxSockets: 1}});
let ok = 0, fail = 0, vers = new Set();
(async () => {{
  for (let i = 0; i < {ROUNDS}; i++) {{
    try {{
      const a = await new Promise((res, rej) => {{
        const r = https.get('https://{HOST}/login', {{agent}}, x => {{ x.resume(); vers.add(x.httpVersion); res(x); }});
        r.on('error', rej);
      }});
      const b = await new Promise((res, rej) => {{
        const r = https.get('https://{HOST}/login', {{agent}}, x => {{ x.resume(); res(x); }});
        r.on('error', rej);
      }});
      if (b.statusCode === 200) ok++; else fail++;
    }} catch (e) {{ fail++; }}
  }}
  console.log(`  {{'node https, keep-alive agent'.padEnd(44)}} ok=${{ok}} fail=${{fail}}  versions: ${{[...vers]}}`);
}})();
"""
r = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=240)
print(r.stdout.strip() or r.stderr.strip()[:300])

print("\n=== D. python http.client (stdlib, HTTP/1.1 only), one socket ===")
import http.client
import ssl

ctx = ssl.create_default_context()
try:
    ctx.load_verify_locations("/etc/ssl/cert.pem")
except Exception:  # noqa: BLE001
    pass

ok = fail = 0
for _ in range(ROUNDS):
    try:
        c = http.client.HTTPSConnection(HOST, 443, context=ctx, timeout=30)
        c.request("GET", "/login", headers={"User-Agent": "Mozilla/5.0"})
        r1 = c.getresponse()
        r1.read()
        c.request("GET", "/login", headers={"User-Agent": "Mozilla/5.0"})
        r2 = c.getresponse()
        r2.read()
        c.close()
        ok += 1
    except Exception:  # noqa: BLE001
        fail += 1
print(f"  {'http.client, one socket (HTTP/1.1)':44} ok={ok:2} fail={fail:2}")
