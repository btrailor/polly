#!/usr/bin/env python3
"""Local reverse proxy: Mac 127.0.0.1:8080 -> NAS Task Hub 192.168.1.199:9090.

Why this exists
---------------
Google's OAuth server refuses a raw private IP as a redirect URI, and Task Hub's
own docs require the setup page to be opened at http://localhost:8080 so that
the registered redirect URI matches exactly.

An SSH tunnel would be the obvious way to get "localhost" in front of a NAS
service, but this NAS's sshd has `AllowTcpForwarding no`, so port forwarding is
unavailable. This proxy does the same job with no NAS-side config change.

The original Host header is rewritten to localhost:8080, because Task Hub
derives its own public address from the Host header ("it finds out its own
address from whatever address you open it on"). Keeping that consistent is what
makes the OAuth callback and generated absolute URLs land back on the proxy.

Usage:
    python3 taskhub-local-proxy.py [--port 8080] [--upstream 192.168.1.199:9090]
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import http.client
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

DEFAULT_PORT = 8080
DEFAULT_UPSTREAM = "192.168.1.199:9090"

#: Where the hashed-credential log is written. Only SHA-256 prefixes of the
#: Basic-auth value land here -- never the credential itself.
AUTH_LOG_PATH = "/Users/brettgershon/.openclaw/workspace/main/logs/taskhub-auth-hash.log"

# Headers that describe a single hop and must not be copied to the upstream.
HOP_BY_HOP = {
    "connection",
    "keep-alive",
    "proxy-authenticate",
    "proxy-authorization",
    "te",
    "trailer",
    "transfer-encoding",
    "upgrade",
}

READ_CHUNK = 65536


class ProxyHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "TaskHubLocalProxy/1.0"

    # Set by the server factory below.
    upstream_host = "127.0.0.1"
    upstream_port = 8080
    public_host = "localhost"
    public_port = 8080
    #: When true the incoming Host header is passed through unchanged, so the
    #: upstream application derives its own public address from it. That is what
    #: a public HTTPS tunnel needs: the OAuth redirect URI must be the address
    #: the browser actually used, not a rewritten loopback one.
    preserve_host = False

    def log_message(self, fmt: str, *args) -> None:  # noqa: A003
        sys.stderr.write("%s %s\n" % (self.address_string(), fmt % args))

    def _log_auth(self) -> None:
        """Log a HASH of the credential the caller presented, never the value.

        The Supernote plugin was rejecting good credentials, and the only way
        to tell "wrong password" from "right password sent wrongly" is to
        compare what arrived against what was expected. A SHA-256 prefix of
        the Basic-auth value answers that question without putting the
        secret in a log file, a transcript, or the proxy's stderr.

        Written to a separate file so it can be watched without the noise of
        the access log.
        """
        auth = self.headers.get("Authorization")
        if not auth:
            # NO credential at all is itself a finding: a client that has the
            # server URL but no password sends nothing, and the 401 it gets
            # back is indistinguishable from a wrong password unless this is
            # recorded explicitly.
            self._write_auth_line("user=<none> pw-sha=<no-header>")
            return
        digest = hashlib.sha256(auth.encode()).hexdigest()[:12]
        # The username is not a secret -- it is half of what the caller
        # believes it is sending, and seeing "brett" versus an email address
        # is often the whole answer.
        user = ""
        if auth.startswith("Basic "):
            try:
                user = base64.b64decode(auth.split(" ", 1)[1]).decode(
                    "utf-8", "replace"
                ).split(":", 1)[0]
            except Exception:  # noqa: BLE001
                user = "<undecodable>"
        self._write_auth_line(f"user={user} pw-sha={digest}")

    def _write_auth_line(self, detail: str) -> None:
        try:
            with open(AUTH_LOG_PATH, "a") as fh:
                fh.write(
                    "%s %s %s %s\n"
                    % (
                        time.strftime("%Y-%m-%d %H:%M:%S"),
                        self.command,
                        self.path,
                        detail,
                    )
                )
        except OSError:
            pass

    def _proxy(self) -> None:
        self._log_auth()
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            length = 0
        body = self.rfile.read(length) if length else None

        headers = {
            k: v
            for k, v in self.headers.items()
            if k.lower() not in HOP_BY_HOP and k.lower() != "host"
        }
        if self.preserve_host:
            headers["Host"] = self.headers.get("Host", self.headers.get("host", ""))
        else:
            headers["Host"] = "%s:%d" % (self.public_host, self.public_port)

        conn = None
        try:
            conn = http.client.HTTPConnection(
                self.upstream_host, self.upstream_port, timeout=180
            )
            conn.request(self.command, self.path, body=body, headers=headers)
            resp = conn.getresponse()
        except Exception as exc:  # noqa: BLE001
            self.send_error(502, "upstream error: %s" % exc)
            if conn:
                conn.close()
            return

        try:
            self.send_response(resp.status, resp.reason)
            for key, value in resp.getheaders():
                low = key.lower()
                if low in HOP_BY_HOP or low == "content-length":
                    continue
                # The proxy adds its own Date and Server below. Forwarding the
                # upstream ones as well produced two Date headers and two
                # Server headers in every response, which RFC 7230 forbids
                # ("a server MUST NOT generate more than one Date header").
                # Cloudflare's edge does reject such a response, and it did so
                # by dropping the connection -- which showed up as the SECOND
                # request on a reused connection failing about 40% of the time
                # while a fresh connection always worked.
                if low in ("date", "server"):
                    continue
                self.send_header(key, value)

            content_length = resp.getheader("Content-Length")
            if content_length is not None:
                self.send_header("Content-Length", content_length)
                # HTTP/1.1 keeps the connection open by default, but being
                # explicit stops an intermediary from guessing otherwise, and
                # the client needs to know whether to reuse it.
                self.send_header("Connection", "keep-alive")
                self.end_headers()
                while True:
                    chunk = resp.read(READ_CHUNK)
                    if not chunk:
                        break
                    self.wfile.write(chunk)
            else:
                # Unknown length (streaming / SSE): chunk it ourselves.
                self.send_header("Transfer-Encoding", "chunked")
                self.send_header("Connection", "keep-alive")
                self.end_headers()
                while True:
                    chunk = resp.read(READ_CHUNK)
                    if not chunk:
                        break
                    self.wfile.write(b"%X\r\n%s\r\n" % (len(chunk), chunk))
                    self.wfile.flush()
                self.wfile.write(b"0\r\n\r\n")
            self.wfile.flush()
        finally:
            conn.close()

    do_GET = _proxy
    do_POST = _proxy
    do_PUT = _proxy
    do_PATCH = _proxy
    do_DELETE = _proxy
    do_HEAD = _proxy
    do_OPTIONS = _proxy

    # CalDAV/WebDAV verbs.
    #
    # BaseHTTPRequestHandler answers any method without a do_<METHOD> handler
    # with "501 Unsupported method" -- it never reaches the upstream. Radicale
    # advertises PROPFIND, REPORT, MKCALENDAR, MKCOL, MOVE and PROPPATCH in
    # its OPTIONS response, so a client that trusts that advertisement and
    # then tries one of them gets a 501 from this proxy instead of the real
    # answer from the server.
    #
    # That broke two things on the Supernote Task Hub plugin:
    #   * "Find collections" issues PROPFIND, so discovery found nothing and
    #     the plugin reported "No task lists found".
    #   * Listing calendars issues REPORT, so a collection that was added by
    #     hand could be ticked but never populated.
    #
    # These are just the same tunnel with a different verb, so they reuse
    # _proxy unchanged.
    do_PROPFIND = _proxy
    do_REPORT = _proxy
    do_PROPPATCH = _proxy
    do_MKCOL = _proxy
    do_MKCALENDAR = _proxy
    do_MOVE = _proxy
    do_COPY = _proxy
    do_LOCK = _proxy
    do_UNLOCK = _proxy


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument("--upstream", default=DEFAULT_UPSTREAM)
    parser.add_argument(
        "--preserve-host",
        action="store_true",
        help="Pass the incoming Host header through instead of rewriting it to "
        "localhost. Required behind a public HTTPS tunnel, so the upstream "
        "application derives the public address the browser used.",
    )
    args = parser.parse_args()

    host, _, port = args.upstream.rpartition(":")
    ProxyHandler.upstream_host = host or "127.0.0.1"
    ProxyHandler.upstream_port = int(port)
    ProxyHandler.public_host = "localhost"
    ProxyHandler.public_port = args.port
    ProxyHandler.preserve_host = args.preserve_host

    server = ThreadingHTTPServer(("127.0.0.1", args.port), ProxyHandler)
    server.daemon_threads = True
    sys.stderr.write(
        "proxy: http://localhost:%d -> %s:%d (Host %s)\n"
        % (
            args.port,
            ProxyHandler.upstream_host,
            ProxyHandler.upstream_port,
            "preserved from the client" if args.preserve_host
            else "rewritten to localhost:%d" % args.port,
        )
    )
    sys.stderr.flush()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
