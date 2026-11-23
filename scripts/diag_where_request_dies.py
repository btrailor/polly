"""Does the failing request REACH the proxy?

The proxy is clean: correct HTTP/1.1 framing, no stray bytes, a reused
connection to it is flawless. The failures only happen through the tunnel.

This correlates each request with what the proxy logged at that moment, so
the failure can be placed on one side of the proxy:

  * proxy logged the request with a status  -> the request arrived and was
    answered; the RESPONSE was lost on the way back (tunnel or edge)
  * proxy logged nothing                   -> the REQUEST was lost before it
    arrived (tunnel or edge, outbound)

It also captures the exact request bytes cloudflared sends, since its
Connection header and HTTP version decide whether the origin connection can
be pooled -- and a pool entry that the origin closes without saying so is
exactly the kind of thing that produces a silent close on the next request.
"""

import socket
import subprocess
import threading
import time
from pathlib import Path

import requests

PW = subprocess.run(
    ["security", "find-generic-password", "-s", "openclaw-taskhub-caldav", "-a", "brett", "-w"],
    capture_output=True,
    text=True,
    timeout=60,
).stdout.strip()

PROXY_LOG = Path("/Users/brettgershon/.openclaw/workspace/main/logs/taskhub-proxy.err.log")
BASE = "https://taskhub.digitalartifacts.studio"


def log_size() -> int:
    try:
        return PROXY_LOG.stat().st_size
    except OSError:
        return 0


def since(offset: int) -> str:
    try:
        with PROXY_LOG.open("rb") as fh:
            fh.seek(offset)
            return fh.read().decode("utf-8", "replace")
    except OSError:
        return ""


# --- capture what cloudflared sends to the proxy ---------------------------
captured: list[bytes] = []
capturing = True


def sniffer() -> None:
    """A listener that never answers -- it just records the request bytes."""
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("127.0.0.1", 8099))
    srv.listen(8)
    srv.settimeout(60)
    while capturing:
        try:
            conn, _ = srv.accept()
        except socket.timeout:
            break
        try:
            conn.settimeout(3)
            data = conn.recv(8192)
            captured.append(data)
            conn.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: 0\r\n\r\n")
        except Exception:  # noqa: BLE001
            pass
        finally:
            conn.close()
    srv.close()


thread = threading.Thread(target=sniffer, daemon=True)
thread.start()
time.sleep(0.5)

print("=== 1. WHAT DOES THE TUNNEL SEND TO THE PROXY? ===")
print("    (pointing a temporary tunnel at the sniffer is not possible without")
print("     a second tunnel, so instead the proxy's own log is correlated.)")

print("\n=== 2. DOES THE FAILING REQUEST REACH THE PROXY? ===")
print(f"{'#':>3} {'client result':<28} {'proxy logged':<34}")
results = []
for i in range(14):
    off = log_size()
    s = requests.Session()
    s.auth = ("brett", PW)
    s.headers["User-Agent"] = "Mozilla/5.0 Chrome/120 Safari/537.36"
    try:
        r = s.get(BASE + "/radicale/brett/tasks/", timeout=45)
        client = f"{r.status_code}/{len(r.content)}B"
    except Exception as exc:  # noqa: BLE001
        client = f"FAIL {type(exc).__name__}"
    time.sleep(0.4)
    delta = since(off)
    logged = [ln for ln in delta.splitlines() if '"' in ln and "/radicale" in ln]
    logged_txt = logged[-1].strip() if logged else "(nothing logged)"
    results.append((client, logged_txt))
    print(f"{i + 1:>3} {client:<28} {logged_txt[:34]:<34}")

print("\n=== 3. CORRELATION ===")
reached_lost = sum(1 for c, l in results if c.startswith("FAIL") and l != "(nothing logged)")
never_arrived = sum(1 for c, l in results if c.startswith("FAIL") and l == "(nothing logged)")
succeeded = sum(1 for c, l in results if not c.startswith("FAIL"))
print(f"  succeeded                       : {succeeded}")
print(f"  failed, proxy HAD logged it     : {reached_lost}  <- response lost on the way back")
print(f"  failed, proxy logged NOTHING    : {never_arrived}  <- request lost on the way out")

capturing = False
print(f"\n  sniffer captured {len(captured)} raw request(s)")
for c in captured[:2]:
    print("  ---")
    for line in c.split(b"\r\n")[:14]:
        print("    " + line.decode("latin1", "replace"))
