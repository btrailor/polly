#!/usr/bin/env python3
"""Borrow print-disabled books from the Internet Archive and pull their OCR text.

The Internet Archive's lending collection already contains full OCR text for
most of its books ("print-disabled" items). Anonymous downloads are blocked;
a free IA account plus a 1-hour loan unlocks the text.

This script:
  1. Logs in to archive.org with an email + password.
  2. Borrows each requested identifier (one-hour loan).
  3. Fetches the OCR text via the loan's media URL.
  4. Saves the text to disk.

Credentials come from the environment by default: the OpenClaw secrets egress
proxy injects `IA_EMAIL` / `IA_PASSWORD` as opaque sentinels that the proxy
substitutes with the real values only at HTTPS egress to archive.org. The real
values never enter the agent's context or the shell.

A JSON file may be used instead via --creds (useful for running by hand).

Usage:
    /usr/bin/python3 ia-loan.py --identifier eslforactionprob00auer --outdir texts/

    /usr/bin/python3 ia-loan.py --creds ~/.openclaw/secrets/ia-creds.json \
        --identifier eslforactionprob00auer --outdir texts/

    /usr/bin/python3 ia-loan.py --list      # show current loans
"""
import argparse
import http.cookiejar
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36")
LOGIN_URL = "https://archive.org/account/login"
LOGIN_API = "https://archive.org/services/account/login/"
LOAN_URL = "https://archive.org/services/loans/loan/"


class IAClient:
    def __init__(self, verbose=True):
        self.verbose = verbose
        self.cj = http.cookiejar.CookieJar()
        # An explicit ProxyHandler is required so the OpenClaw secrets egress
        # proxy (HTTPS_PROXY / HTTP_PROXY) is honoured. urllib's default
        # opener also honours it, but being explicit keeps this working if the
        # default opener changes. Proxy credentials embedded in the proxy URL
        # are turned into a Proxy-Authorization header by urllib itself.
        proxy_handler = urllib.request.ProxyHandler()
        self.opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(self.cj),
            proxy_handler,
        )
        self.csrf = None
        self._proxies = proxy_handler.proxies

    def log(self, msg):
        if self.verbose:
            print(msg, file=sys.stderr)

    def proxy_info(self):
        """Report which hosts are proxied (never the proxy password)."""
        out = {}
        for scheme, p in self._proxies.items():
            if not p:
                continue
            redacted = re.sub(r"//[^@/]+@", "//***@", p)
            out[scheme] = redacted
        return out

    def _open(self, req, timeout=45):
        return self.opener.open(req, timeout=timeout)

    def _post(self, url, data, headers=None, timeout=45):
        h = {"User-Agent": UA,
             "Content-Type": "application/x-www-form-urlencoded"}
        if headers:
            h.update(headers)
        req = urllib.request.Request(
            url, data=urllib.parse.urlencode(data).encode(), headers=h)
        return self._open(req, timeout=timeout)

    def login(self, email, password):
        """Log in. Returns (ok, message).

        The archive.org login form is a Lit web component that POSTs JSON to
        /services/account/login/ with {username, password, remember, t} where
        `t` is the CSRF JWT embedded in the page as window.CSRF_TOKEN.
        """
        # 1. GET the login page to obtain PHPSESSID and the CSRF JWT.
        # NOTE: a plain GET returns only a JavaScript shell with no token.
        # A POST to /account/login returns the server-rendered form, which
        # carries window.CSRF_TOKEN and the ia-csrf cookie. The body sent is
        # discarded -- the page renders the same form either way.
        req = urllib.request.Request(
            LOGIN_URL,
            data=urllib.parse.urlencode({"email": email, "password": ""}).encode(),
            headers={"User-Agent": UA,
                     "Content-Type": "application/x-www-form-urlencoded"})
        body = self._open(req).read().decode("utf-8", "replace")

        m = re.search(r"window\.CSRF_TOKEN\s*=\s*'([^']+)'", body)
        if not m:
            m = re.search(r'csrftoken="([^"]+)"', body)
        self.csrf = m.group(1) if m else None
        self.log("login: csrf token %s" % ("found" if self.csrf else "MISSING"))
        if not self.csrf:
            return False, "no CSRF token on login page"

        # 2. POST the credentials as JSON.
        payload = {
            "username": email,
            "password": password,
            "remember": "true",
            "t": self.csrf,
        }
        req = urllib.request.Request(
            LOGIN_API, data=json.dumps(payload).encode(),
            headers={
                "User-Agent": UA,
                "Content-Type": "application/json",
                "Referer": LOGIN_URL,
                "Origin": "https://archive.org",
                "X-Requested-With": "XMLHttpRequest",
                "Accept": "application/json",
            })
        try:
            resp = self._open(req)
            text = resp.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            try:
                j = json.loads(e.read().decode("utf-8", "replace"))
                return False, j.get("error") or ("HTTP %s" % e.code)
            except Exception:
                return False, "HTTP %s during login" % e.code
        except Exception as e:
            return False, "login failed: %s" % e

        try:
            j = json.loads(text)
        except Exception:
            j = {}
        if j.get("success") is False:
            return False, j.get("error") or j.get("value") or "login rejected"
        if j.get("error"):
            return False, j["error"]

        # 3. Verify by asking the loan service who we are.
        ok, msg = self.check_auth()
        if ok:
            return True, "logged in"
        return False, msg

    def check_auth(self):
        """Confirm the session is authenticated."""
        try:
            req = urllib.request.Request(
                "https://archive.org/services/loans/loan/?action=media_url"
                "&identifier=__probe__&format=bookreader",
                headers={"User-Agent": UA})
            self._open(req).read()
            return True, "authenticated"
        except urllib.error.HTTPError as e:
            if e.code in (401, 403):
                return False, "not logged in"
            return False, "auth probe HTTP %s" % e.code
        except Exception as e:
            return False, "auth probe failed: %s" % e

    def loans(self):
        """Return the current loan list as raw JSON."""
        req = urllib.request.Request(
            "https://archive.org/services/loans/loan/?action=loans",
            headers={"User-Agent": UA})
        return json.loads(self._open(req).read().decode("utf-8", "replace"))

    def borrow(self, identifier):
        """Borrow an item for one hour. Returns (ok, message)."""
        data = {"action": "borrow_book", "identifier": identifier}
        try:
            req = urllib.request.Request(
                LOAN_URL, data=urllib.parse.urlencode(data).encode(),
                headers={"User-Agent": UA,
                         "Content-Type": "application/x-www-form-urlencoded",
                         "Referer": "https://archive.org/details/" + identifier})
            body = self._open(req).read().decode("utf-8", "replace")
            try:
                j = json.loads(body)
            except Exception:
                return False, body[:200]
            if isinstance(j, dict):
                if j.get("error"):
                    return False, j.get("error")
                return True, j
            return True, j
        except urllib.error.HTTPError as e:
            try:
                j = json.loads(e.read().decode("utf-8", "replace"))
                return False, j.get("error") or ("HTTP %s" % e.code)
            except Exception:
                return False, "HTTP %s" % e.code
        except Exception as e:
            return False, "borrow failed: %s" % e

    def media_url(self, identifier, fmt="bookreader"):
        """Get the download URL for a borrowed item."""
        try:
            req = urllib.request.Request(
                LOAN_URL + "?action=media_url&identifier=" +
                urllib.parse.quote(identifier) + "&format=" + fmt,
                headers={"User-Agent": UA})
            body = self._open(req).read().decode("utf-8", "replace")
            j = json.loads(body)
            return j.get("url") or j.get("media_url") or body[:300]
        except urllib.error.HTTPError as e:
            return None, "HTTP %s" % e.code
        except Exception as e:
            return None, str(e)

    def fetch_text(self, identifier):
        """Download the OCR text for a borrowed item."""
        url = self.media_url(identifier, "bookreader")
        if isinstance(url, tuple):
            return None, url[1]
        # The bookreader media URL points at a BookReader JSON; the actual
        # text files are served from the item's own server.
        try:
            req = urllib.request.Request(
                url, headers={"User-Agent": UA})
            j = json.loads(self._open(req).read().decode("utf-8", "replace"))
        except Exception:
            j = None

        candidates = []
        if isinstance(j, dict):
            for key in ("text", "textUrl", "ocr", "djvu"):
                v = j.get(key)
                if isinstance(v, str):
                    candidates.append(v)
            # BookReader leaf info sometimes lists per-page text URLs.
            for leaf in (j.get("leafMap") or [])[:0]:
                candidates.append(str(leaf))
        for c in candidates:
            try:
                req = urllib.request.Request(c, headers={"User-Agent": UA})
                body = self._open(req, timeout=90).read().decode("utf-8", "replace")
                if len(body) > 2000:
                    return body, "ok"
            except Exception:
                continue
        return None, "no text URL resolved"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--creds", help="JSON file with email/password (optional; "
                                    "defaults to IA_EMAIL / IA_PASSWORD env vars)")
    ap.add_argument("--identifier", action="append", default=[])
    ap.add_argument("--identifiers", nargs="*", default=[])
    ap.add_argument("--outdir", default="texts")
    ap.add_argument("--list", action="store_true", help="list current loans and exit")
    ap.add_argument("--verbose", action="store_true", default=True)
    args = ap.parse_args()

    ids = list(args.identifier) + list(args.identifiers)
    if not ids and not args.list:
        ap.error("give at least one --identifier, or --list")

    if args.creds:
        with open(args.creds, "r", encoding="utf-8") as fh:
            creds = json.load(fh)
        email = creds.get("email") or creds.get("username")
        password = creds.get("password")
    else:
        email = os.environ.get("IA_EMAIL")
        password = os.environ.get("IA_PASSWORD")
    if not email or not password:
        print("no credentials: set IA_EMAIL / IA_PASSWORD in the environment, "
              "or pass --creds", file=sys.stderr)
        return 2

    client = IAClient(verbose=args.verbose)
    if client.proxy_info():
        client.log("proxy: %s" % client.proxy_info())
    ok, msg = client.login(email, password)
    if not ok:
        print("LOGIN FAILED: %s" % msg, file=sys.stderr)
        return 1
    print("logged in", file=sys.stderr)

    if args.list:
        try:
            print(json.dumps(client.loans(), indent=2)[:3000])
        except Exception as e:
            print("could not list loans: %s" % e, file=sys.stderr)
            return 1
        return 0

    os.makedirs(args.outdir, exist_ok=True)
    failures = 0
    for ident in ids:
        print("\n=== %s" % ident, file=sys.stderr)
        bok, bmsg = client.borrow(ident)
        if not bok:
            print("  BORROW FAILED: %s" % bmsg, file=sys.stderr)
            failures += 1
            continue
        print("  borrowed: %s" % (bmsg if isinstance(bmsg, str) else "ok"), file=sys.stderr)
        text, tmsg = client.fetch_text(ident)
        if not text:
            print("  TEXT FETCH FAILED: %s" % tmsg, file=sys.stderr)
            failures += 1
            continue
        out = os.path.join(args.outdir, ident + ".txt")
        with open(out, "w", encoding="utf-8") as fh:
            fh.write(text)
        print("  wrote %s (%d chars)" % (out, len(text)), file=sys.stderr)

    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
