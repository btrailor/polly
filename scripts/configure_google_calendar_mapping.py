"""Wire the Google calendars into Task Hub's Calendar collection.

Brett's goal: the Supernote NATIVE Calendar app reads exactly one calendar --
the primary Google calendar ("Gershon Shared Calendar"). To see events from
every calendar there, the other calendars have to be aggregated INTO that
primary one. Task Hub is the aggregator; the native app stays untouched.

The mapping is set through Task Hub's own save route (POST
/sync/account/<id>/save) rather than by writing rows directly, so the real
code path runs: the Radicale anchor is created, the sync group is created, and
Task Hub's own rules (one collection may write to a list, anchor is always
read+write) are applied as designed.

Shape of the mapping, and why:

  * Every calendar is READ into the "Calendar" Radicale collection. Ticking a
    collection sets read+write on that row, but the write side is then forced
    off for read-only calendars by Task Hub's own guard:
        mapping.write_enabled = wanted["write"] and not (target and target.read_only)
    so the three reader calendars are pull-only and cannot be written to.

  * The PRIMARY calendar is a full member: read=True and write=True. It
    therefore receives the whole merged collection -- its own events plus
    everything pulled from the other calendars. That is the aggregation.

  * "Holidays in United States" is Google's default public holiday calendar,
    not Brett's calendar, so it is left out -- it would add a hundred-odd
    holiday events a year to the tablet. It can be added with one tick.

  * Google Tasks is left disabled (kind_enabled=["calendar"] only). Brett's
    Supernote To-Do sync is handled by the separate Python project; enabling
    Task Hub's Google Tasks path too would be a second, unrequested route.

  * "Sarah Lynne PERSONAL" and "Modern Day Martial Arts" are read-only
    sources Google exposed. Their events are copied into the primary.

Run:  python3 configure_google_calendar_mapping.py
"""

from __future__ import annotations

import json
import pathlib
import urllib.error
import urllib.parse
import urllib.request

BASE = "https://taskhub.digitalartifacts.studio"
UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120 Safari/537.36"
)
CREDS = pathlib.Path(
    "/Users/brettgershon/.openclaw/workspace/main/.secrets/taskhub-account.json"
)

# Discovered 2026-11-05 against Brett's Google account. remote_list ids are
# Task Hub's own row ids, which change if the account is disconnected and
# reconnected -- the script re-reads them from the database rather than trusting
# these numbers.
CALENDAR_COLLECTION_ID = 2  # radicale_collections.id for "Calendar"

INCLUDE = {
    "Sarah Lynne PERSONAL",
    "Modern Day Martial Arts",
    "Gershon Shared Calendar",  # the primary = the aggregation target
}
EXCLUDE = {
    "Holidays in United States",  # Google's default public holiday calendar
}


def remote_lists() -> list[dict]:
    """Read the discovered Google calendars straight from the database."""
    return taskhub_state()["lists"]


def taskhub_state() -> dict:
    """Run taskhub_state.py in the container and parse its JSON."""
    import subprocess

    proc = subprocess.run(
        [
            "ssh",
            "-o",
            "BatchMode=yes",
            "Brett.Gershon@192.168.1.199",
            "docker exec -i -e PYTHONPATH=/app -w /app taskhub python3 -",
        ],
        input=pathlib.Path(__file__).with_name("taskhub_state.py").read_text(),
        capture_output=True,
        text=True,
        timeout=120,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"remote command failed: {proc.stderr[-600:]}")
    for line in reversed(proc.stdout.splitlines()):
        line = line.strip()
        if line.startswith("{"):
            return json.loads(line)
    raise RuntimeError(f"no JSON in output: {proc.stdout[-400:]}")


def subprocess_capture(cmd: str) -> str:
    import subprocess

    proc = subprocess.run(
        ["ssh", "-o", "BatchMode=yes", "Brett.Gershon@192.168.1.199", cmd],
        capture_output=True,
        text=True,
        timeout=120,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"remote command failed: {proc.stderr[-500:]}")
    return proc.stdout.strip().splitlines()[-1]


def login() -> str:
    """Log in with curl, returning a cookie-jar path.

    urllib gets a 403 here: the request goes out through the Cloudflare
    tunnel, and Cloudflare's edge rejects the python-urllib User-Agent.
    curl with a browser UA is what has worked all along.
    """
    import subprocess

    creds = json.loads(CREDS.read_text())
    jar = "/tmp/taskhub_jar.txt"
    subprocess.run(["rm", "-f", jar], check=False)
    proc = subprocess.run(
        [
            "curl", "-s", "--max-time", "40", "-c", jar, "-o", "/dev/null",
            "-w", "%{http_code}", "-X", "POST", "-A", UA,
            "--data-urlencode", f"username={creds['web_username']}",
            "--data-urlencode", f"password={creds['web_password']}",
            "--data-urlencode", "next=/services/google",
            f"{BASE}/login",
        ],
        capture_output=True,
        text=True,
        timeout=90,
    )
    code = proc.stdout.strip()
    print(f"  login http {code}")
    if code not in ("200", "303"):
        raise SystemExit(f"  login failed (http {code})")
    return jar


def main() -> int:
    rows = remote_lists()
    calendars = [r for r in rows if r["kind"] == "calendar"]
    print("  discovered calendars:")
    for r in calendars:
        print(f"    id={r['id']} {r['name']!r} default={r['is_default']} read_only={r['read_only']}")

    chosen = [r for r in calendars if r["name"] in INCLUDE]
    missing = INCLUDE - {r["name"] for r in chosen}
    if missing:
        print(f"  WARNING: expected calendars not found: {missing}")

    # The account row id -- the form posts to /sync/account/<id>/save.
    state = taskhub_state()
    google = [a for a in state["accounts"] if a["service"] == "google"]
    if not google:
        raise SystemExit("  no Google account connected")
    account_id = google[0]["id"]
    print(f"  google account id: {account_id} (slot {google[0]['slot']})")

    jar = login()
    fields = {
        "row": [str(r["id"]) for r in chosen],
        "read": [f"{r['id']}:{CALENDAR_COLLECTION_ID}" for r in chosen],
        "writeout": [],
        "updatesonly": [],
        "kind_enabled": ["calendar"],
    }
    import subprocess

    args = [
        "curl", "-s", "--max-time", "60", "-b", jar, "-c", jar,
        "-o", "/tmp/taskhub_save.html", "-w", "%{http_code}",
        "-X", "POST", "-A", UA,
    ]
    for key, values in fields.items():
        for value in values:
            args += ["--data-urlencode", f"{key}={value}"]
    args.append(f"{BASE}/sync/account/{account_id}/save")
    proc = subprocess.run(args, capture_output=True, text=True, timeout=120)
    print(f"  POST /sync/account/{account_id}/save -> {proc.stdout.strip()}")

    # Pull the resulting mapping back out of the database.
    print("  resulting mappings:")
    for m in taskhub_state()["mappings"]:
        print(
            f"    {m['list']!r:30} group={m['group']!r} "
            f"read={m['read']} write={m['write']} "
            f"create_from_remote={m['create_from_remote']} "
            f"write_from={m['write_from']}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
