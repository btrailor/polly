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
  SYNTAXIS_PARAM_SINCE_FILE — path to state file with last-scan timestamp

Output (stdout): JSON array of {key, agentId, displayName, updatedAt, model}
"""
import json
import os
import subprocess
import sys
from datetime import datetime, timezone

DEFAULT_AGENTS = [
    "main", "media-engineer", "code-architect", "design-engineer",
    "infra-eng", "ops-coordinator", "the-writer", "career-coach",
]

# Session kinds to exclude (system automation, not user work)
EXCLUDE_KINDS = {"cron"}


def main() -> int:
    agents_str = os.environ.get("SYNTAXIS_PARAM_AGENTS", "")
    agents = [a.strip() for a in agents_str.split(",") if a.strip()] or DEFAULT_AGENTS
    agents_set = set(agents)
    since_file = os.environ.get("SYNTAXIS_PARAM_SINCE_FILE", "")

    # Determine the "since" timestamp (epoch ms)
    since_ts = 0
    if since_file and os.path.exists(since_file):
        try:
            state = json.loads(open(since_file).read())
            since_ts = state.get("lastScanTs", 0)
        except Exception:
            pass

    # Query sessions via openclaw CLI
    try:
        result = subprocess.run(
            ["openclaw", "sessions", "list", "--all-agents", "--json", "--limit", "all"],
            capture_output=True, text=True, timeout=60,
        )
        if result.returncode != 0:
            print("[]", end="")
            print(f"WARNING: openclaw sessions list failed: {result.stderr[:200]}", file=sys.stderr)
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
        # Skip archived sessions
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

    # Sort by recency (most recent first)
    candidates.sort(key=lambda c: c["updatedAt"], reverse=True)

    print(json.dumps(candidates, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
