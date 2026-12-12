#!/usr/bin/env python3
"""
write_inbox.py — Append extracted candidates to the cross-agent inbox.

Receives candidates as a JSON string (from the infer step's output),
appends them to the cross-agent inbox, and updates the scan timestamp
in a SEPARATE file from the flow runner's state file.

Usage:
  write_inbox.py

Environment:
  SYNTAXIS_PARAM_CANDIDATES      — JSON array of candidate objects (or file path)
  SYNTAXIS_PARAM_INBOX_PATH      — path to cross-agent-inbox.md
  SYNTAXIS_PARAM_SCAN_STATE_PATH — path to scan timestamp JSON (NOT the flow
                                   runner's state file)
"""
import json
import os
import sys
from datetime import datetime, timezone


def main() -> int:
    candidates_raw = os.environ.get("SYNTAXIS_PARAM_CANDIDATES", "")
    inbox_path = os.environ.get("SYNTAXIS_PARAM_INBOX_PATH", "")
    scan_state_path = os.environ.get("SYNTAXIS_PARAM_SCAN_STATE_PATH", "")

    # Parse candidates — may be empty, "[]", a JSON array string, or a file path
    candidates = []
    if candidates_raw.strip():
        if os.path.exists(candidates_raw.strip()):
            try:
                candidates = json.loads(open(candidates_raw.strip()).read())
            except json.JSONDecodeError:
                pass
        else:
            try:
                candidates = json.loads(candidates_raw)
                if not isinstance(candidates, list):
                    candidates = []
            except json.JSONDecodeError:
                start = candidates_raw.find("[")
                end = candidates_raw.rfind("]")
                if start >= 0 and end > start:
                    try:
                        candidates = json.loads(candidates_raw[start:end + 1])
                    except json.JSONDecodeError:
                        candidates = []

    # Update scan state regardless of whether candidates were found
    _update_scan_state(scan_state_path)

    if not candidates:
        print("No candidates to write.")
        return 0

    now = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    new_entries = []
    for c in candidates:
        skill_area = c.get("skill_area", "unknown")
        wrong = c.get("what_was_wrong", "")
        right = c.get("what_is_right", "")
        confidence = c.get("confidence", "low")
        agent = c.get("agent", "unknown")
        evidence = c.get("evidence", {})
        if isinstance(evidence, dict):
            session_key = evidence.get("session_key", "")
        else:
            session_key = str(evidence)

        entry = (
            f"```\n"
            f"{now} | {agent} | {session_key} | {skill_area} | "
            f"{wrong} | {right} | {confidence} | 1\n"
            f"```\n"
        )
        new_entries.append(entry)

    if inbox_path and os.path.exists(inbox_path):
        inbox_text = open(inbox_path, encoding="utf-8").read()
        marker = "## Recurrence Summary"
        if marker in inbox_text:
            before = inbox_text[:inbox_text.index(marker)]
            after = inbox_text[inbox_text.index(marker):]
            inbox_text = before + "\n" + "\n".join(new_entries) + "\n" + after
        else:
            inbox_text = inbox_text + "\n" + "\n".join(new_entries)
        open(inbox_path, "w", encoding="utf-8").write(inbox_text)
    elif inbox_path:
        open(inbox_path, "w", encoding="utf-8").write("\n".join(new_entries))

    print(f"Wrote {len(candidates)} candidates to {inbox_path or '(no path)'}")
    return 0


def _update_scan_state(scan_state_path: str):
    """Update the scan timestamp file with the current time.

    This file is SEPARATE from the flow runner's state file
    (.{flowId}-state.json) to avoid the flow runner clobbering the
    lastScanTs that find_sessions.py depends on.
    """
    now_ts = int(datetime.now(timezone.utc).timestamp() * 1000)
    state = {}
    if scan_state_path and os.path.exists(scan_state_path):
        try:
            state = json.loads(open(scan_state_path).read())
        except Exception:
            pass
    state["lastScanTs"] = now_ts
    state["lastScanDate"] = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    if scan_state_path:
        d = os.path.dirname(scan_state_path)
        if d and not os.path.exists(d):
            os.makedirs(d)
        open(scan_state_path, "w").write(json.dumps(state, indent=2))


if __name__ == "__main__":
    sys.exit(main())
