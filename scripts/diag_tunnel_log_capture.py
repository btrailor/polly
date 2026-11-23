"""Correlate the tunnel's own error log with the connection-reuse failures.

The proxy emits perfectly clean HTTP/1.1 responses (verified byte for byte),
and a reused connection to the PROXY is flawless. The failures only happen
through the Cloudflare tunnel. This runs the failing pattern repeatedly
while capturing the tunnel log around it, so the tunnel's own diagnosis of
the drop can be read.

The tunnel log grows during the run, so only the new lines are shown.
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

REPORT_BODY = (
    '<?xml version="1.0"?><C:calendar-query xmlns:D="DAV:" '
    'xmlns:C="urn:ietf:params:xml:ns:caldav"><D:prop><D:getetag/>'
    "<C:calendar-data/></D:prop><C:filter><C:comp-filter name=\"VCALENDAR\">"
    '<C:comp-filter name="VEVENT"/></C:comp-filter></C:filter></C:calendar-query>'
)


def log_size() -> int:
    try:
        return LOG.stat().st_size
    except OSError:
        return 0


def new_log_text(since: int) -> str:
    try:
        with LOG.open("rb") as fh:
            fh.seek(since)
            return fh.read().decode("utf-8", "replace")
    except OSError:
        return ""


start = log_size()
print(f"tunnel log size at start: {start} bytes")

s = requests.Session()
s.auth = ("brett", PW)
s.headers["User-Agent"] = "Mozilla/5.0 Chrome/120 Safari/537.36"

failures = 0
for i in range(12):
    try:
        r = s.request(
            "REPORT",
            f"{BASE}/radicale/brett/calendar/",
            headers={"Depth": "1", "Content-Type": "application/xml"},
            data=REPORT_BODY.encode(),
            timeout=90,
        )
        status = f"{r.status_code} {len(r.content)}B"
    except Exception as exc:  # noqa: BLE001
        status = f"FAIL {type(exc).__name__}"
        failures += 1
    print(f"  run {i + 1}: {status}")

print(f"\nfailures: {failures}/12")

time.sleep(2)
new = new_log_text(start)
interesting = [
    ln
    for ln in new.splitlines()
    if ln.strip() and "Unsolicited" not in ln and "WRN" not in ln and "version" not in ln
]
print(f"\n=== TUNNEL LOG LINES ADDED DURING THIS RUN ({len(interesting)}) ===")
for ln in interesting[:40]:
    print("  " + ln)
