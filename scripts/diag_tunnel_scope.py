"""Is the dropped-connection fault specific to the taskhub tunnel, or edge-wide?

This machine runs three cloudflared tunnels. The other two serve:
  gateway.digitalartifacts.studio   -> the OpenClaw gateway
  obsidian-livesync                 -> the vault sync endpoint

If a reused connection over one of THOSE also drops, the fault is in
Cloudflare's edge or in cloudflared generally, and every tunnel on this
machine is affected. If only the taskhub tunnel drops, something about that
one tunnel's setup is at fault.

The taskhub tunnel is the one that matters for the Supernote, but knowing
the scope tells us whether upgrading cloudflared is the right remedy or
whether that tunnel's configuration has to change.
"""

import socket
import ssl
import subprocess

# The system CA bundle has the Google Trust Services root that Cloudflare's
# edge presents; the bundled certifi copy does not, so verify against the
# system store instead of failing the handshake.
CTX = ssl.create_default_context()
try:
    CTX.load_verify_locations("/etc/ssl/cert.pem")
except Exception:  # noqa: BLE001
    pass

HOSTS = [
    ("taskhub  (this Mac's proxy -> NAS)", "taskhub.digitalartifacts.studio", "/login"),
    ("taskhub-site (static server, same tunnel)", "taskhub-site.digitalartifacts.studio", "/"),
    ("gateway  (OpenClaw gateway)", "gateway.digitalartifacts.studio", "/"),
    ("obsidian-livesync", "livesync.digitalartifacts.studio", "/"),
]

ROUNDS = 8


def reused_https(host: str, path: str) -> tuple[str, str]:
    """Two requests on ONE TLS connection. Returns (first, second)."""
    ctx = CTX
    raw = socket.create_connection((host, 443), timeout=30)
    sock = ctx.wrap_socket(raw, server_hostname=host)
    sock.settimeout(30)
    try:
        for _ in range(2):
            req = (
                f"GET {path} HTTP/1.1\r\n"
                f"Host: {host}\r\n"
                "User-Agent: Mozilla/5.0 Chrome/120\r\n"
                "Accept: */*\r\n"
                "Connection: keep-alive\r\n"
                "\r\n"
            )
            sock.sendall(req.encode())
            buf = b""
            while b"\r\n\r\n" not in buf:
                chunk = sock.recv(65536)
                if not chunk:
                    return "<closed>", "-"
                buf += chunk
            head, _, rest = buf.partition(b"\r\n\r\n")
            status = head.split(b"\r\n")[0].decode("latin1")
            clen = None
            for line in head.decode("latin1").split("\r\n")[1:]:
                if line.lower().startswith("content-length:"):
                    clen = int(line.split(":", 1)[1].strip())
            if clen:
                while len(rest) < clen:
                    c = sock.recv(65536)
                    if not c:
                        break
                    rest += c
            if status.startswith("HTTP/2"):
                return "HTTP/2 (negotiated)", "-"
            if _ == 0:
                first = status
            else:
                return first, status
        return first, "?"
    except Exception as exc:  # noqa: BLE001
        return f"EXC:{type(exc).__name__}", "-"
    finally:
        try:
            sock.close()
        except Exception:  # noqa: BLE001
            pass


print("=== TWO REQUESTS ON ONE TLS CONNECTION, per host ===")
for label, host, path in HOSTS:
    first_fail = second_fail = second_ok = 0
    for _ in range(ROUNDS):
        first, second = reused_https(host, path)
        if "EXC" in first or "<closed>" == first:
            first_fail += 1
        elif "FAIL" in second or "<closed>" in second or "EXC" in second:
            second_fail += 1
        else:
            second_ok += 1
    total = first_fail + second_fail + second_ok
    rate = 100 * second_fail / total if total else 0
    print(
        f"  {label:44} first-fail={first_fail}  second-fail={second_fail}"
        f"  second-ok={second_ok}   (~{rate:.0f}% drop)"
    )
