"""Localise the dropped-connection fault.

Every tunnel on this machine is affected, including ones that have nothing
to do with Task Hub, and neither a cloudflared upgrade nor switching the
tunnel from QUIC to HTTP/2 changed it. So the fault is not in the Task Hub
setup.

This separates the three remaining candidates by testing a reused connection
against hosts that differ in WHERE they are:

  example.com        a normal HTTPS site on someone else's CDN
  github.com         a normal HTTPS site on a different CDN
  cloudflare.com     Cloudflare's own site -- the edge, but NOT my tunnel
  taskhub...         Cloudflare's edge AND my tunnel

If the plain sites are fine and both Cloudflare hosts fail, the fault is at
Cloudflare's edge for connections coming from this machine.
"""

import requests

TARGETS = [
    ("example.com  (other CDN)", "https://example.com/"),
    ("github.com   (other CDN)", "https://github.com/"),
    ("cloudflare.com (CF edge, no tunnel)", "https://www.cloudflare.com/"),
    ("taskhub-site  (CF edge + my tunnel)", "https://taskhub-site.digitalartifacts.studio/"),
    ("taskhub       (CF edge + my tunnel)", "https://taskhub.digitalartifacts.studio/login"),
]

ROUNDS = 8


def trial(label, url):
    ok = fail = 0
    for _ in range(ROUNDS):
        s = requests.Session()
        s.headers["User-Agent"] = "Mozilla/5.0 Chrome/120 Safari/537.36"
        try:
            s.get(url, timeout=40)
            r = s.get(url, timeout=40)
            if r.status_code < 500:
                ok += 1
            else:
                fail += 1
        except Exception:  # noqa: BLE001
            fail += 1
    rate = 100 * fail / ROUNDS
    print(f"  {label:42} ok={ok} fail={fail}   (~{rate:.0f}% drop)")
    return fail


print("=== REUSED CONNECTION, per host ===")
for label, url in TARGETS:
    trial(label, url)

print("\n=== same hosts, but each request on a FRESH connection ===")
for label, url in TARGETS:
    ok = fail = 0
    for _ in range(ROUNDS):
        try:
            r = requests.get(url, timeout=40, headers={"User-Agent": "Mozilla/5.0 Chrome/120"})
            if r.status_code < 500:
                ok += 1
            else:
                fail += 1
        except Exception:  # noqa: BLE001
            fail += 1
    rate = 100 * fail / ROUNDS
    print(f"  {label:42} ok={ok} fail={fail}   (~{rate:.0f}% fail)")
