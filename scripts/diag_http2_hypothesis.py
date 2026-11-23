"""Compare HTTP/1.1 vs HTTP/2 properly, with curl reusing one connection.

The previous attempt passed two URLs but only one -o /dev/null, so the
second response body was written to stdout and corrupted the parsing.
Using --output with two files fixes that.

The interesting question: node negotiates HTTP/1.1 and passes 10/10, while
Python requests (also HTTP/1.1... or is it?) failed. requests reported
version 20, which is http.client's code for HTTP/2 -- so requests IS using
HTTP/2 via ALPN, and node is using HTTP/1.1.

That inverts the hypothesis. If node (HTTP/1.1) is reliable and requests
(HTTP/2) is flaky, then the problem is with HTTP/2 multiplexed connections
through this tunnel, not HTTP/1.1.
"""

import subprocess

HOST = "taskhub.digitalartifacts.studio"
URL = f"https://{HOST}/login"
ROUNDS = 10


def curl_trial(label, extra):
    ok = fail = 0
    versions = set()
    for _ in range(ROUNDS):
        r = subprocess.run(
            ["curl", "-s", "-o", "/dev/null", "-o", "/dev/null",
             "-w", "%{http_code} %{http_version}\n",
             "-m", "40", *extra, URL, URL],
            capture_output=True, text=True, timeout=120,
        )
        lines = [ln for ln in r.stdout.splitlines() if ln.strip()]
        parts = [ln.split() for ln in lines if ln.split()]
        codes = [p[0] for p in parts if p[0].isdigit()]
        versions.update(p[1] for p in parts if len(p) > 1 and p[1].isdigit())
        if len(codes) >= 2 and all(c == "200" for c in codes[:2]):
            ok += 1
        else:
            fail += 1
    print(f"  {label:30} ok={ok:2} fail={fail:2}   versions: {sorted(versions)}")


print("=== curl: two requests on ONE connection ===")
curl_trial("HTTP/1.1", ["--http1.1"])
curl_trial("HTTP/2", ["--http2"])

print("\n=== curl: one request per connection (no reuse) ===")
ok = fail = 0
for _ in range(ROUNDS):
    r = subprocess.run(
        ["curl", "-s", "-o", "/dev/null", "-w", "%{http_code}\n", "-m", "30", URL],
        capture_output=True, text=True, timeout=60,
    )
    if r.stdout.strip() == "200":
        ok += 1
    else:
        fail += 1
print(f"  fresh connection each      ok={ok:2} fail={fail:2}")
