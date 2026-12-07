#!/usr/bin/env python3
"""
search_signals.py — Score sessions by failure-signal density.

Takes the candidate_sessions from find_sessions, exports each session's
trajectory via `openclaw sessions export-trajectory`, scans the events
for failure-signal terms, and picks the top N by hit count.

Usage:
  search_signals.py

Environment:
  SYNTAXIS_PARAM_SESSIONS_FILE — path to JSON array of sessions
  SYNTAXIS_PARAM_MAX_SESSIONS  — max sessions to select (default 8)

Output (stdout): JSON array of {key, agentId, displayName, signalScore}
"""
import json
import os
import subprocess
import sys
import tempfile
import shutil

# Signal terms that indicate extractable failures or corrections
SIGNAL_TERMS = [
    "error", "traceback", "failed", "wrong", "fix", "bug", "unexpected",
    "DO NOT", "should not", "mistake", "crash",
    "404", "null", "undefined", "timeout",
    # Prose-specific (for the-writer, career-coach)
    "cliche", "passive voice", "telling not showing",
    "repetitive", "awkward", "clunky",
]


def export_trajectory(session_key: str, workspace: str) -> list:
    """Export a session's trajectory and return its events as a list of dicts."""
    try:
        result = subprocess.run(
            ["openclaw", "sessions", "export-trajectory",
             "--session-key", session_key, "--json",
             "--workspace", workspace],
            capture_output=True, text=True, timeout=60,
        )
        if result.returncode != 0:
            return []
        info = json.loads(result.stdout)
        events_path = os.path.join(info.get("outputDir", ""), "events.jsonl")
        if not os.path.exists(events_path):
            return []
        events = []
        with open(events_path) as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        events.append(json.loads(line))
                    except json.JSONDecodeError:
                        continue
        return events
    except Exception:
        return []


def count_signals(events: list) -> int:
    """Count signal term occurrences across all event text."""
    text_blob = ""
    for evt in events:
        evt_type = evt.get("type", "")
        if evt_type not in ("user.message", "assistant.message"):
            continue
        data = evt.get("data", {})
        if not isinstance(data, dict):
            continue
        # Trajectory export nests content under data.message.content
        msg = data.get("message", {})
        if not isinstance(msg, dict):
            continue
        content = msg.get("content", "")
        if isinstance(content, str):
            text_blob += " " + content
        elif isinstance(content, list):
            for block in content:
                if isinstance(block, dict):
                    # Extract text blocks (skip thinking blocks for signal scoring)
                    if block.get("type") == "text":
                        text_blob += " " + block.get("text", "")
                elif isinstance(block, str):
                    text_blob += " " + block
    hits = 0
    text_lower = text_blob.lower()
    for term in SIGNAL_TERMS:
        term_lower = term.lower()
        hits += text_lower.count(term_lower)
    return hits


def main() -> int:
    sessions_file = os.environ.get("SYNTAXIS_PARAM_SESSIONS_FILE", "")
    max_sessions = int(os.environ.get("SYNTAXIS_PARAM_MAX_SESSIONS", "8"))

    if not sessions_file or not os.path.exists(sessions_file):
        print("[]", end="")
        print("WARNING: no sessions file provided", file=sys.stderr)
        return 1

    sessions = json.loads(open(sessions_file).read())
    if not sessions:
        print("[]", end="")
        return 0

    # Use a temp workspace for trajectory exports
    tmpdir = tempfile.mkdtemp(prefix="lex-scan-")
    try:
        scored = []
        for s in sessions:
            key = s.get("key", "")
            if not key:
                continue
            events = export_trajectory(key, tmpdir)
            score = count_signals(events)
            scored.append({
                "key": key,
                "agentId": s.get("agentId", ""),
                "displayName": s.get("displayName", ""),
                "signalScore": score,
            })

        # Sort by signal score descending, take top N
        scored.sort(key=lambda c: c["signalScore"], reverse=True)
        top = scored[:max_sessions]
        print(json.dumps(top, separators=(",", ":")))
        return 0
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
