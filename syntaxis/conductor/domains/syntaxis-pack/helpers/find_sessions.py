#!/usr/bin/env python3
"""
find_sessions.py — Find gateway sessions updated since the last scan.

Runs as the FIRST script step of the lexicographer-scan flow.
Uses `openclaw sessions list --json` to enumerate sessions across all agents,
then filters by agent allowlist and recency.

Usage:
  find_sessions.py

Environment:
  SYNTAXIS_PARAM_AGENTS     — comma-separated agent ids to include
  SYNTAXIS_PARAM_SINCE_FILE — path to file with last-scan timestamp (separate
                              from the flow runner's state file)
  SYNTAXIS_PARAM_LIMIT      — max sessions to return (default 50)

Output (stdout): JSON array of {key, agentId, displayName, updatedAt, model}
"""
import json
import os
import subprocess
import sys

DEFAULT_AGENTS = [
    "main", "media-engineer", "code-architect", "design-engineer",
    "infra-eng", "ops-coordinator", "the-writer", "career-coach",
]

# Session kinds to exclude (system automation, not user work)
EXCLUDE_KINDS = {"cron"}

# Fallback paths for the openclaw CLI — the cron's isolated session may
# not have it on PATH, so we try these locations in order.
OPENCLAW_FALLBACK_PATHS = [
    "/Users/brettgershon/.openclaw/tmp/agent-cli/openclaw",
    os.path.expanduser("~/.openclaw/tmp/agent-cli/openclaw"),
]


def find_openclaw():
    """Find the openclaw CLI binary."""
    # Try PATH first
    import shutil
    path = shutil.which("openclaw")
    if path:
        return path
    # Fall back to known locations
    for p in OPENCLAW_FALLBACK_PATHS:
        if os.path.isfile(p) and os.access(p, os.X_OK):
            return p
    return None


def main() -> int:
    agents_str = os.environ.get("SYNTAXIS_PARAM_AGENTS", "")
    agents = [a.strip() for a in agents_str.split(",") if a.strip()] or DEFAULT_AGENTS
    agents_set = set(agents)
    since_file = os.environ.get("SYNTAXIS_PARAM_SINCE_FILE", "")
    limit = int(os.environ.get("SYNTAXIS_PARAM_LIMIT", "50"))

    # Determine the "since" timestamp (epoch ms)
    since_ts = 0
    if since_file and os.path.exists(since_file):
        try:
            state = json.loads(open(since_file).read())
            since_ts = state.get("lastScanTs", 0)
        except Exception:
            pass

    # Find the openclaw CLI
    openclaw = find_openclaw()
    if not openclaw:
        print("[]", end="")
        print("ERROR: openclaw CLI not found on PATH or in fallback locations", file=sys.stderr)
        return 1

    # Query sessions via openclaw CLI
    try:
        result = subprocess.run(
            [openclaw, "sessions", "list", "--all-agents", "--json", "--limit", "all"],
            capture_output=True, text=True, timeout=90,
        )
        if result.returncode != 0:
            print("[]", end="")
            print(f"WARNING: openclaw sessions list failed (exit {result.returncode}): {result.stderr[:200]}", file=sys.stderr)
            return 0
        data = json.loads(result.stdout)
    except Exception as e:
        print("[]", end="")
        print(f"WARNING: could not run openclaw sessions list: {e}", file=sys.stderr)
        return 0

    sessions = data.get("sessions", [])

    # Filter by agent, recency, and kind
    candidates = []
    for s in sessions:
        key = s.get("key", "")
        # Parse agent from key: "agent:<agentId>:..."
        parts = key.split(":")
        if len(parts) < 2:
            continue
        agent_id = parts[1]
        if agent_id not in agents_set:
            continue
        if s.get("kind", "") in EXCLUDE_KINDS:
            continue
        if s.get("archived", False):
            continue
        updated = s.get("updatedAt", 0)
        if updated < since_ts:
            continue
        candidates.append({
            "key": key,
            "agentId": agent_id,
            "displayName": s.get("displayName", ""),
            "updatedAt": updated,
            "model": s.get("model", ""),
            "totalTokens": s.get("totalTokens", 0),
        })

    # Sort by recency (most recent first) and apply limit
    candidates.sort(key=lambda c: c["updatedAt"], reverse=True)
    if limit > 0:
        candidates = candidates[:limit]

    print(json.dumps(candidates, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
