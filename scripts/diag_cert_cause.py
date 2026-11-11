"""What is actually failing in urllib3 -- and does it affect the tablet?

The reused-connection failures were traced to a certificate verification
error inside urllib3: "unable to get local issuer certificate". That is a
LOCAL Python trust-store problem on this Mac, not a server fault and not a
connection being dropped.

That reframes everything: the "dropped connection" was urllib3 failing TLS
on the SECOND request of a reused session -- with the retry logic treating
the cert failure as a connection error.

This checks, for each client, whether the failure is a cert error or a real
network drop, and confirms the trust-store cause directly.
"""

import ssl
import subprocess
import sys

import urllib3

print("=== python ssl trust store ===")
print(f"  ssl.OPENSSL_VERSION : {ssl.OPENSSL_VERSION}")
print(f"  default verify paths: {ssl.get_default_verify_paths()}")
try:
    import certifi

    print(f"  certifi bundle      : {certifi.where()}")
except ImportError:
    print("  certifi             : not installed")

print("\n=== does the certifi bundle contain the needed roots? ===")
bundle = None
try:
    import certifi

    bundle = certifi.where()
except ImportError:
    pass

for probe in ["Google Trust Services", "GTS Root", "DigiCert", "ISRG"]:
    found = False
    if bundle:
        out = subprocess.run(
            ["openssl", "storeutl", "-noout", "-text", bundle],
            capture_output=True, text=True, timeout=120,
        ).stdout
        found = probe.lower() in out.lower()
    print(f"  {probe:26} in certifi bundle: {found}")

print("\n=== urllib3 against a host, with error TYPE reported ===")
for label, url in [
    ("example.com", "https://example.com/"),
    ("cloudflare.com", "https://www.cloudflare.com/"),
    ("taskhub (my tunnel)", "https://taskhub.digitalartifacts.studio/login"),
]:
    http = urllib3.PoolManager()
    try:
        r = http.request("GET", url, headers={"User-Agent": "Mozilla/5.0"})
        r.data
        print(f"  {label:22} OK ({r.status})")
    except Exception as exc:  # noqa: BLE001
        msg = str(exc)
        kind = "CERT-VERIFY" if "CERTIFICATE_VERIFY_FAILED" in msg or "issuer certificate" in msg else "OTHER"
        print(f"  {label:22} {kind}: {type(exc).__name__}")

print("\n=== urllib3 with the SYSTEM trust store (certifi disabled) ===")
try:
    import certifi

    original = certifi.where
    certifi.where = lambda: "/etc/ssl/cert.pem"
    http = urllib3.PoolManager(cert_reqs="CERT_REQUIRED")
    for label, url in [
        ("example.com", "https://example.com/"),
        ("cloudflare.com", "https://www.cloudflare.com/"),
        ("taskhub (my tunnel)", "https://taskhub.digitalartifacts.studio/login"),
    ]:
        try:
            r = http.request("GET", url, headers={"User-Agent": "Mozilla/5.0"})
            r.data
            print(f"  {label:22} OK ({r.status})")
        except Exception as exc:  # noqa: BLE001
            msg = str(exc)
            kind = "CERT-VERIFY" if "CERTIFICATE_VERIFY_FAILED" in msg or "issuer certificate" in msg else "OTHER"
            print(f"  {label:22} {kind}: {type(exc).__name__}")
    certifi.where = original
except ImportError:
    print("  (certifi not installed)")
