"""Environment shim for the OpenClaw secrets egress proxy.

When `secrets.egressProxy.enabled` is on, the proxy terminates TLS with its own
ephemeral CA. Python honours SSL_CERT_FILE, but that bundle REPLACES the system
trust store rather than extending it -- so hosts whose certificates are signed
by a public CA (pypi.org, iCloud, most of the web) fail with
CERTIFICATE_VERIFY_FAILED.

This shim builds a COMBINED trust store (system roots + the proxy CA) once per
process and installs it as the default SSL context, so every Python script in
the environment keeps working with or without the proxy.

It is a no-op when the proxy is not enabled.
"""
import os
import ssl
import sys
import tempfile

_BUNDLE_ENV = ("SSL_CERT_FILE", "CURL_CA_BUNDLE", "REQUESTS_CA_BUNDLE")
_SYSTEM_CA_CANDIDATES = (
    "/private/etc/ssl/cert.pem",
    "/etc/ssl/cert.pem",
    "/etc/ssl/certs/ca-certificates.crt",
)


def _proxy_ca_path():
    for var in _BUNDLE_ENV:
        p = os.environ.get(var)
        if p and os.path.exists(p):
            return p
    return None


def _system_ca_path():
    for p in _SYSTEM_CA_CANDIDATES:
        if os.path.exists(p):
            return p
    return None


def _install_combined_context():
    proxy_ca = _proxy_ca_path()
    if not proxy_ca:
        return  # proxy not enabled; leave Python's defaults alone
    sys_ca = _system_ca_path()
    if not sys_ca or sys_ca == proxy_ca:
        return
    try:
        cache = os.path.join(tempfile.gettempdir(), "openclaw-combined-ca.pem")
        if not os.path.exists(cache) or os.path.getmtime(cache) < min(
            os.path.getmtime(sys_ca), os.path.getmtime(proxy_ca)
        ):
            with open(cache, "wb") as out:
                for p in (sys_ca, proxy_ca):
                    with open(p, "rb") as fh:
                        out.write(fh.read())
        ctx = ssl.create_default_context(cafile=cache)
        ssl._create_default_https_context = lambda *a, **k: ctx
    except Exception:
        pass  # never break the interpreter


_install_combined_context()
