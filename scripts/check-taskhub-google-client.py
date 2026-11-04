#!/usr/bin/env python3
"""Check whether a Google OAuth client is ready for Task Hub.

Three independent checks, each with a control so a "pass" cannot be a false
positive:

1. Does the client ID + secret pair work?  A correct pair returns
   `invalid_grant` (the fake auth code is rejected, the credentials are not).
   A wrong pair returns `invalid_client`.  A bogus client ID returns
   `invalid_client` too, which is why the control matters.

2. Is the redirect URI registered on the client?  Google answers the authorize
   endpoint with `redirect_uri_mismatch` when the URI is not authorised, and
   `invalid_client` when the client itself does not exist.  The two are
   distinguishable, so this check is meaningful on its own.

3. Is the client reachable at all (vs a made-up ID)?

Usage:
    python3 check-taskhub-google-client.py [--client-id ID] [--redirect-uri URI]
"""

from __future__ import annotations

import argparse
import json
import pathlib
import urllib.error
import urllib.parse
import urllib.request

SECRET_FILE = pathlib.Path(
    "/Users/brettgershon/.openclaw/workspace/main/.secrets/google-client-secret.txt"
)
BOGUS_ID = "111111111111-bogusbogusbogusbogusbogusbogus.apps.googleusercontent.com"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/120 Safari/537.36"


def token_probe(client_id: str, secret: str, redirect_uri: str) -> str:
    """Return Google's error string for a fake auth-code exchange."""
    data = urllib.parse.urlencode(
        {
            "client_id": client_id,
            "client_secret": secret,
            "code": "fake_probe_code",
            "redirect_uri": redirect_uri,
            "grant_type": "authorization_code",
        }
    ).encode()
    req = urllib.request.Request(
        "https://oauth2.googleapis.com/token", data=data, method="POST"
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode()).get("error", "ok")
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", "replace")
        try:
            return json.loads(body).get("error", body[:80])
        except json.JSONDecodeError:
            return body[:80]


def authorize_probe(client_id: str, redirect_uri: str) -> str:
    """Return Google's error string for an authorize request with a URI."""
    url = (
        "https://accounts.google.com/o/oauth2/v2/auth?"
        + urllib.parse.urlencode(
            {
                "client_id": client_id,
                "redirect_uri": redirect_uri,
                "response_type": "code",
                "scope": "openid",
            }
        )
    )
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", "replace")
    if "redirect_uri_mismatch" in body:
        return "redirect_uri_mismatch"
    if "invalid_client" in body:
        return "invalid_client"
    return "ACCEPTED (reaches sign-in)"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--client-id", default="218050693630-go56tlr3plaa8r987g04a1280ljrhu1l.apps.googleusercontent.com")
    ap.add_argument(
        "--redirect-uri",
        default="https://taskhub.digitalartifacts.studio/oauth/google/callback",
    )
    ap.add_argument("--secret-file", default=str(SECRET_FILE))
    args = ap.parse_args()

    secret = pathlib.Path(args.secret_file).read_text().strip()

    print("1. credential pair")
    err = token_probe(args.client_id, secret, args.redirect_uri)
    verdict = "VALID PAIR" if err == "invalid_grant" else "INVALID PAIR"
    print(f"   client id + secret -> {err}  => {verdict}")
    if err == "invalid_grant":
        print("   (invalid_grant = credentials accepted, only the fake code rejected)")

    print("\n2. control: bogus client id")
    print(f"   bogus id          -> {token_probe(BOGUS_ID, secret, args.redirect_uri)}")
    print(f"   bogus id authorize -> {authorize_probe(BOGUS_ID, args.redirect_uri)}")

    print("\n3. redirect URI registration")
    for uri in (
        args.redirect_uri,
        "http://localhost:8080/oauth/google/callback",
    ):
        r = authorize_probe(args.client_id, uri)
        flag = "  <-- REGISTERED" if r.startswith("ACCEPTED") else ""
        print(f"   {uri}\n      {r}{flag}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
