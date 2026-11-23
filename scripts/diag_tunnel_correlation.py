"""Correlate tunnel log lines with the connection-reuse failures.

An earlier run of this correlation filtered out lines containing
"Unsolicited" -- which is exactly the line that matters, because the tunnel
log contains:

    Unsolicited response received on idle HTTP channel starting with "0\r\n\r\n"

That is Go's HTTP/2 transport reporting a chunked-transfer terminator
arriving on a stream it had already finished with. It is the signature of a
desynchronised pooled connection, and it is a cloudflared-side fault.

This captures EVERY new tunnel log line during a run of reused-connection
requests and correlates the failures against it.
"""

import subprocess
import time
from pathlib import Path

import requests

PW = subprocess.run(
    ["security", "find-generic-password", "-s", "openclaw-taskhub-caldav", "-a", "brett", "-w"],
    capture_output=True,
    text=True,
    timeout=60,
).stdout.strip()

LOG = Path("/Users/brettgershon/.openclaw/workspace/main/logs/taskhub-tunnel.err.log")
BASE = "https://taskhub.digitalartifacts.studio"


def log_size() -> int:
    try:
        return LOG.stat().st_size
    except OSError:
        return 0


def since(offset: int) -> str:
    try:
        with LOG.open("rb") as fh:
            fh.seek(offset)
            return fh.read().decode("utf-8", "replace")
    except OSError:
        return ""


def reused_request() -> str:
    """Two requests on ONE session -- the pattern that fails."""
    s = requests.Session()
    s.auth = ("brett", PW)
    s.headers["User-Agent"] = "Mozilla/5.0 Chrome/120 Safari/537.36"
    try:
        s.get(BASE + "/radicale/brett/tasks/", timeout=45)
    except Exception:  # noqa: BLE001
        return "first-FAIL"
    try:
        r = s.get(BASE + "/radicale/brett/tasks/", timeout=45)
        return f"second-{r.status_code}"
    except Exception as exc:  # noqa: BLE001
        return f"second-FAIL:{type(exc).__name__}"


ROUNDS = 12
print(f"=== {ROUNDS} rounds of: GET, then GET again on the SAME session ===\n")

fail_rounds = []
for i in range(ROUNDS):
    off = log_size()
    res = reused_request()
    time.sleep(0.5)
    new = since(off)
    lines = [ln for ln in new.splitlines() if ln.strip()]
    status = "FAIL" if "FAIL" in res else "ok"
    if status == "FAIL":
        fail_rounds.append((i, res, lines))
    print(f"  round {i + 1:>2}: {res:<24} tunnel-log-lines: {len(lines)}")
    for ln in lines:
        print(f"      | {ln}")

print(f"\n=== SUMMARY: {len(fail_rounds)}/{ROUNDS} rounds failed ===")
print("\n=== ALL tunnel lines logged during FAILED rounds ===")
if not fail_rounds:
    print("  (no failures this run)")
for i, res, lines in fail_rounds:
    print(f"\n  round {i + 1} ({res}):")
    if not lines:
        print("    (nothing logged -- the failure was NOT visible to cloudflared)")
    for ln in lines:
        print(f"    | {ln}")

print("\n=== does 'Unsolicited response' appear anywhere in the log? ===")
text = LOG.read_text(errors="replace") if LOG.exists() else ""
count = text.count("Unsolicited response")
print(f"  occurrences in the whole log: {count}")
if count:
    for ln in text.splitlines():
        if "Unsolicited response" in ln:
            print(f"    | {ln}")
            break
