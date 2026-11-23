"""Which request detail triggers the dropped second request?

With the trust store fixed, the picture is now clean:

  cloudflare.com  (Cloudflare's edge, NOT my tunnel)  -> reused connection OK
  example.com     (other CDN)                          -> reused connection OK
  taskhub / taskhub-site / gateway / obsidian-livesync
                   (MY tunnels)                         -> reused connection DROPS

So the fault is in the tunnel leg, and it is specific to the hostnames this
machine serves through a tunnel.

The remaining question is whether anything a client sends makes it worse or
better, because that decides whether the Supernote (React Native fetch) is
affected. Node's https agent sent no Accept-Encoding and passed 10/10;
Python's requests sends "Accept-Encoding: gzip, deflate" by default and
fails.

This matrix varies one header at a time on a reused session.
"""

import requests

URL = "https://taskhub.digitalartifacts.studio/login"
ROUNDS = 10

VARIANTS = [
    ("requests defaults", {}),
    ("Accept-Encoding: identity", {"Accept-Encoding": "identity"}),
    ("Accept-Encoding: gzip, deflate", {"Accept-Encoding": "gzip, deflate"}),
    ("Accept-Encoding: gzip, deflate, br", {"Accept-Encoding": "gzip, deflate, br"}),
    ("Connection: close", {"Connection": "close"}),
    ("Connection: keep-alive", {"Connection": "keep-alive"}),
    ("Accept: */*", {"Accept": "*/*"}),
    ("no User-Agent (python default)", {"User-Agent": None}),
    ("curl-like UA", {"User-Agent": "curl/8.7.1"}),
    ("browser-ish headers", {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
                      "(KHTML, like Gecko) Chrome/120 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
    }),
]


def trial(label, extra):
    ok = fail = 0
    errors = set()
    for _ in range(ROUNDS):
        s = requests.Session()
        hdrs = {"User-Agent": "Mozilla/5.0 Chrome/120 Safari/537.36"}
        for k, v in extra.items():
            if v is None:
                hdrs.pop(k, None)
            else:
                hdrs[k] = v
        s.headers.update(hdrs)
        try:
            s.get(URL, timeout=30)
            s.get(URL, timeout=30)
            ok += 1
        except Exception as exc:  # noqa: BLE001
            fail += 1
            errors.add(type(exc).__name__)
    rate = 100 * fail / ROUNDS
    print(f"  {label:38} ok={ok:2} fail={fail:2}  ({rate:3.0f}% drop)  {sorted(errors) if errors else ''}")


print("=== reused session, second request ===")
for label, extra in VARIANTS:
    trial(label, extra)
