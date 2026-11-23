"""Get the EXACT error on the second request of a reused session.

With a correct trust store (SSL_CERT_FILE=/etc/ssl/cert.pem) the single
requests succeed, but a reused session still fails for the Cloudflare hosts
while example.com is fine. The error type decides whether this is a TLS
trust problem (a local Python issue) or a real dropped connection (which
would affect the tablet too).
"""

import os
import sys

os.environ.setdefault("SSL_CERT_FILE", "/etc/ssl/cert.pem")

import requests

TARGETS = [
    ("taskhub (my tunnel)", "https://taskhub.digitalartifacts.studio/login"),
    ("cloudflare.com", "https://www.cloudflare.com/"),
    ("example.com", "https://example.com/"),
]

for label, url in TARGETS:
    s = requests.Session()
    s.headers["User-Agent"] = "Mozilla/5.0 Chrome/120 Safari/537.36"
    try:
        r1 = s.get(url, timeout=30)
        print(f"\n{label}")
        print(f"  request 1: {r1.status_code}  (tls ver {r1.raw.version})")
    except Exception as exc:  # noqa: BLE001
        print(f"\n{label}\n  request 1 FAILED: {type(exc).__name__}: {str(exc)[:200]}")
        continue
    try:
        r2 = s.get(url, timeout=30)
        print(f"  request 2: {r2.status_code}")
    except Exception as exc:  # noqa: BLE001
        print(f"  request 2 FAILED: {type(exc).__name__}")
        cause = exc.__cause__ or exc.__context__
        print(f"    cause: {type(cause).__name__ if cause else None}: {str(cause)[:300]}")
        print(f"    full : {str(exc)[:400]}")
        # dig for the underlying SSL error
        inner = cause
        depth = 0
        while inner is not None and depth < 5:
            print(f"      -> {type(inner).__name__}: {str(inner)[:250]}")
            inner = getattr(inner, "reason", None) or getattr(inner, "__cause__", None)
            depth += 1
