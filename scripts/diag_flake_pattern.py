"""Characterise the intermittent dropped connection precisely.

Observations so far:
  * the proxy's wire bytes are clean (verified byte for byte)
  * a reused connection to the PROXY direct is flawless
  * a reused connection through the TUNNEL drops intermittently
  * the earlier failing pattern was: PROPFIND (small) then REPORT (large)
  * but a later run of 12 large REPORTs in a row was clean

So the trigger is not simply "large body". This runs the exact failing
sequence many times and correlates each failure with what the proxy and the
tunnel logged at that moment.

Sequences compared:
  P  PROPFIND then REPORT      (the plugin's discover-then-list flow)
  R  REPORT then REPORT        (large body twice)
  Q  REPORT                    (single large body)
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

PROXY_LOG = Path("/Users/brettgershon/.openclaw/workspace/main/logs/taskhub-proxy.err.log")
TUNNEL_LOG = Path("/Users/brettgershon/.openclaw/workspace/main/logs/taskhub-tunnel.err.log")
BASE = "https://taskhub.digitalartifacts.studio"

PROPFIND_BODY = (
    '<?xml version="1.0"?><propfind xmlns="DAV:" '
    'xmlns:C="urn:ietf:params:xml:ns:caldav"><prop><displayname/>'
    "<resourcetype/><C:supported-calendar-component-set/></prop></propfind>"
)
REPORT_BODY = (
    '<?xml version="1.0"?><C:calendar-query xmlns:D="DAV:" '
    'xmlns:C="urn:ietf:params:xml:ns:caldav"><D:prop><D:getetag/>'
    "<C:calendar-data/></D:prop><C:filter><C:comp-filter name=\"VCALENDAR\">"
    '<C:comp-filter name="VEVENT"/></C:comp-filter></C:filter></C:calendar-query>'
)

ROUNDS = 8


def size(path: Path) -> int:
    try:
        return path.stat().st_size
    except OSError:
        return 0


def since(path: Path, offset: int) -> str:
    try:
        with path.open("rb") as fh:
            fh.seek(offset)
            return fh.read().decode("utf-8", "replace")
    except OSError:
        return ""


def session():
    s = requests.Session()
    s.auth = ("brett", PW)
    s.headers["User-Agent"] = "Mozilla/5.0 Chrome/120 Safari/537.36"
    return s


def do(s, method, path, body):
    try:
        r = s.request(
            method,
            BASE + path,
            headers={"Depth": "1", "Content-Type": "application/xml"},
            data=body.encode(),
            timeout=90,
        )
        return f"{r.status_code}/{len(r.content)}"
    except Exception as exc:  # noqa: BLE001
        return f"FAIL:{type(exc).__name__}"


def run_sequence(label, steps):
    proxy_off, tunnel_off = size(PROXY_LOG), size(TUNNEL_LOG)
    fails = []
    for i in range(ROUNDS):
        s = session()
        line = []
        for name, method, path, body in steps:
            res = do(s, method, path, body)
            line.append(f"{name}={res}")
            if res.startswith("FAIL"):
                fails.append((i, name, res))
        print(f"  round {i + 1}: " + "  ".join(line))
    time.sleep(1)
    print(f"  --> failures: {len(fails)}/{ROUNDS * len(steps)}")
    if fails:
        print("  --- proxy log delta ---")
        for ln in since(PROXY_LOG, proxy_off).splitlines():
            if "Broken" in ln or "Error" in ln or "Exception" in ln:
                print("    " + ln)
        print("  --- tunnel log delta ---")
        for ln in since(TUNNEL_LOG, tunnel_off).splitlines():
            if ln.strip() and "Unsolicited" not in ln and "WRN" not in ln:
                print("    " + ln)
    return len(fails)


print("=== P. PROPFIND then REPORT on one connection (the plugin's flow) ===")
p_fails = run_sequence(
    "P",
    [
        ("PROPFIND", "PROPFIND", "/radicale/brett/", PROPFIND_BODY),
        ("REPORT", "REPORT", "/radicale/brett/calendar/", REPORT_BODY),
    ],
)

print("\n=== R. REPORT then REPORT on one connection ===")
r_fails = run_sequence(
    "R",
    [
        ("REPORT1", "REPORT", "/radicale/brett/calendar/", REPORT_BODY),
        ("REPORT2", "REPORT", "/radicale/brett/calendar/", REPORT_BODY),
    ],
)

print("\n=== Q. single REPORT, fresh connection each time ===")
q_fails = run_sequence("Q", [("REPORT", "REPORT", "/radicale/brett/calendar/", REPORT_BODY)])

print(f"\n=== SUMMARY ===")
print(f"  P (propfind+report, reused): {p_fails} failures")
print(f"  R (report+report, reused)  : {r_fails} failures")
print(f"  Q (report, fresh conn)      : {q_fails} failures")
