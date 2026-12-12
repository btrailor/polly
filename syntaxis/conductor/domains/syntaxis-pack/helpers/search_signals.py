#!/usr/bin/env python3
"""
search_signals.py — Score sessions by failure-signal density.

Takes the candidate_sessions from find_sessions, exports each session's
trajectory via `openclaw sessions export-trajectory`, scans the events
for failure-signal terms, and picks the top N by hit count.

Capped at max_sessions to avoid timeouts — each trajectory export takes
5-10s, so scoring 8 sessions takes ~60-80s. The flow runner step timeout
should be set to at least 300s to accommodate this.

Usage:
  search_signals.py

Environment:
  SYNTAXIS_PARAM_SESSIONS_FILE — path to JSON array of sessions (or inline JSON)
  SYNTAXIS_PARAM_MAX_SESSIONS  — max sessions to select (default 8)

Output (stdout): JSON array of {key, agentId, displayName, signalScore}
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

# Signal terms that indicate extractable failures or corrections
SIGNAL_TERMS = [
    "error", "traceback", "failed", "wrong", "fix", "bug", "unexpected",
    "DO NOT", "should not", "mistake", "crash",
    "404", "null", "undefined", "timeout",
    # Prose-specific (for the-writer, career-coach)
    "cliche", "passive voice", "telling not showing",
    "repetitive", "awkward", "clunky",
]

OPENCLAW_FALLBACK_PATHS = [
    "/Users/brettgershon/.openclaw/tmp/agent-cli/openclaw",
    os.path.expanduser("~/.openclaw/tmp/agent-cli/openclaw"),
]


def find_openclaw():
    """Find the openclaw CLI binary."""
    path = shutil.which("openclaw")
    if path:
        return path
    for p in OPENCLAW_FALLBACK_PATHS:
        if os.path.isfile(p) and os.access(p, os.X_OK):
            return p
    return None


def export_trajectory(session_key: str, workspace: str, openclaw_bin: str) -> list:
    """Export a session's trajectory and return its events as a list of dicts."""
    try:
        result = subprocess.run(
            [openclaw_bin, "sessions", "export-trajectory",
             "--session-key", session_key, "--json",
             "--workspace", workspace],
            capture_output=True, text=True, timeout=45,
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
    """Count signal term occurrences in user and assistant message text."""
    text_blob = ""
    for evt in events:
        evt_type = evt.get("type", "")
        if evt_type not in ("user.message", "assistant.message"):
            continue
        data = evt.get("data", {})
        if not isinstance(data, dict):
            continue
        msg = data.get("message", {})
        if not isinstance(msg, dict):
            continue
        content = msg.get("content", "")
        if isinstance(content, str):
            text_blob += " " + content
        elif isinstance(content, list):
            for block in content:
                if isinstance(block, dict):
                    if block.get("type") == "text":
                        text_blob += " " + block.get("text", "")
                elif isinstance(block, str):
                    text_blob += " " + block
    hits = 0
    text_lower = text_blob.lower()
    for term in SIGNAL_TERMS:
        hits += text_lower.count(term.lower())
    return hits


def main() -> int:
    sessions_file = os.environ.get("SYNTAXIS_PARAM_SESSIONS_FILE", "")
    max_sessions = int(os.environ.get("SYNTAXIS_PARAM_MAX_SESSIONS", "8"))

    if not sessions_file:
        print("[]", end="")
        print("WARNING: no sessions file provided", file=sys.stderr)
        return 1

    # Accept either a file path or inline JSON content
    if os.path.exists(sessions_file):
        sessions = json.loads(open(sessions_file).read())
    else:
        try:
            sessions = json.loads(sessions_file)
        except json.JSONDecodeError:
            print("[]", end="")
            print(f"WARNING: could not parse sessions: {sessions_file[:100]}", file=sys.stderr)
            return 1

    if not sessions:
        print("[]", end="")
        return 0

    openclaw_bin = find_openclaw()
    if not openclaw_bin:
        print("[]", end="")
        print("ERROR: openclaw CLI not found", file=sys.stderr)
        return 1

    tmpdir = tempfile.mkdtemp(prefix="lex-scan-")
    try:
        scored = []
        for s in sessions:
            key = s.get("key", "")
            if not key:
                continue
            events = export_trajectory(key, tmpdir, openclaw_bin)
            score = count_signals(events)
            scored.append({
                "key": key,
                "agentId": s.get("agentId", ""),
                "displayName": s.get("displayName", ""),
                "signalScore": score,
            })

        scored.sort(key=lambda c: c["signalScore"], reverse=True)
        top = scored[:max_sessions]
        print(json.dumps(top, separators=(",", ":")))
        return 0
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
