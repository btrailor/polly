"""Which client-side factor triggers the dropped connection?

Established:
  * the proxy is clean (correct framing, no stray bytes, flawless when
    talked to directly)
  * cloudflared logs nothing at the moment of failure
  * the OTHER hostname on the same tunnel fails the same way, so this is not
    about Task Hub
  * curl --http1.1 was 100% clean while requests.Session failed ~40%

The last two disagree on protocol version, so the variables are separated
here: HTTP/1.1 vs HTTP/2, and the presence of an explicit
`Connection: keep-alive` request header.

The practical answer matters because the Supernote plugin uses React
Native's fetch, and whether it is affected depends on which of these
factors it inherits.
"""

import subprocess

BASE = "https://taskhub.digitalartifacts.studio"
URL = f"{BASE}/login"
ROUNDS = 8


def curl_trial(label, extra_args):
    ok = fail = 0
    for _ in range(ROUNDS):
        r = subprocess.run(
            ["curl", "-s", "-o", "/dev/null", "-w", "%{http_code}", "-m", "40", *extra_args, URL, URL],
            capture_output=True,
            text=True,
            timeout=120,
        )
        codes = [c for c in r.stdout.split() if c]
        if len(codes) >= 2 and all(c == "200" for c in codes):
            ok += 1
        else:
            fail += 1
    print(f"  {label:56} ok={ok} fail={fail}")
    return ok, fail


print("=== CURL: protocol version and Connection header ===")
curl_trial("HTTP/1.1 (default for curl)", ["--http1.1"])
curl_trial("HTTP/1.1 + explicit Connection: keep-alive", ["--http1.1", "-H", "Connection: keep-alive"])
curl_trial("HTTP/2", ["--http2"])
curl_trial("HTTP/2 + explicit Connection: keep-alive", ["--http2", "-H", "Connection: keep-alive"])

print("\n=== REQUESTS: same connection, with and without keep-alive header ===")


def requests_trial(label, headers, url=URL):
    import requests

    ok = fail = 0
    for _ in range(ROUNDS):
        s = requests.Session()
        s.headers.update(headers)
        try:
            s.get(url, timeout=40)
            r = s.get(url, timeout=40)
            if r.status_code == 200:
                ok += 1
            else:
                fail += 1
        except Exception:  # noqa: BLE001
            fail += 1
    print(f"  {label:56} ok={ok} fail={fail}")


requests_trial("default requests headers", {"User-Agent": "Mozilla/5.0 Chrome/120"})
requests_trial(
    "requests with Connection: close",
    {"User-Agent": "Mozilla/5.0 Chrome/120", "Connection": "close"},
)
requests_trial(
    "requests, Accept-Encoding: identity",
    {"User-Agent": "Mozilla/5.0 Chrome/120", "Accept-Encoding": "identity"},
)
