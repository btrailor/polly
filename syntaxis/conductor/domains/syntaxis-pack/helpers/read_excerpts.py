#!/usr/bin/env python3
"""
read_excerpts.py — Read bounded excerpts from the top-scored sessions.

Exports each session's trajectory via `openclaw sessions export-trajectory`,
extracts user and assistant text from the events, and writes a bounded
text block for the extraction step's model prompt.

Usage:
  read_excerpts.py

Environment:
  SYNTAXIS_PARAM_SESSIONS_FILE        — path to JSON array of scored sessions
  SYNTAXIS_PARAM_MAX_CHARS_PER_SESSION — max chars per session (default 4000)
  SYNTAXIS_PARAM_MAX_TOTAL_CHARS       — max total chars (default 24000)

Output (stdout): text block of excerpts separated by --- markers.
"""
import json
import os
import subprocess
import sys
import tempfile
import shutil


def export_trajectory(session_key: str, workspace: str) -> str:
    """Export a session's trajectory and return the output directory path."""
    try:
        result = subprocess.run(
            ["openclaw", "sessions", "export-trajectory",
             "--session-key", session_key, "--json",
             "--workspace", workspace],
            capture_output=True, text=True, timeout=60,
        )
        if result.returncode != 0:
            return ""
        info = json.loads(result.stdout)
        return info.get("outputDir", "")
    except Exception:
        return ""


def extract_text_from_events(events_path: str, max_chars: int) -> str:
    """Read events.jsonl and extract user/assistant text, bounded to max_chars."""
    if not os.path.exists(events_path):
        return ""
    parts = []
    total = 0
    with open(events_path) as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                evt = json.loads(line)
            except json.JSONDecodeError:
                continue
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
                pass  # already a string
            elif isinstance(content, list):
                # Extract text blocks (include text and thinking for excerpts)
                text_parts = []
                for block in content:
                    if isinstance(block, dict):
                        if block.get("type") == "text":
                            text_parts.append(block.get("text", ""))
                        elif block.get("type") == "thinking":
                            # Include thinking for context extraction
                            text_parts.append(block.get("thinking", ""))
                    elif isinstance(block, str):
                        text_parts.append(block)
                content = " \n".join(text_parts)
            else:
                continue
            if not isinstance(content, str) or not content.strip():
                continue
            # Truncate
            if total + len(content) > max_chars:
                remaining = max_chars - total
                if remaining > 100:
                    parts.append(content[:remaining])
                break
            parts.append(content)
            total += len(content)
    return "\n\n".join(parts)


def main() -> int:
    sessions_file = os.environ.get("SYNTAXIS_PARAM_SESSIONS_FILE", "")
    max_per = int(os.environ.get("SYNTAXIS_PARAM_MAX_CHARS_PER_SESSION", "4000"))
    max_total = int(os.environ.get("SYNTAXIS_PARAM_MAX_TOTAL_CHARS", "24000"))

    if not sessions_file or not os.path.exists(sessions_file):
        print("(no sessions to read)")
        return 1

    sessions = json.loads(open(sessions_file).read())
    if not sessions:
        print("(no sessions to read)")
        return 0

    tmpdir = tempfile.mkdtemp(prefix="lex-read-")
    try:
        excerpts = []
        total_chars = 0
        for s in sessions:
            key = s.get("key", "")
            if not key:
                continue
            output_dir = export_trajectory(key, tmpdir)
            if not output_dir:
                continue
            events_path = os.path.join(output_dir, "events.jsonl")
            text = extract_text_from_events(events_path, max_per)
            if not text.strip():
                continue
            header = f"### Session: {s.get('displayName', key)} ({s.get('agentId', '?')})\n"
            block = header + text
            if total_chars + len(block) > max_total:
                remaining = max_total - total_chars
                if remaining > 200:
                    excerpts.append(block[:remaining])
                break
            excerpts.append(block)
            total_chars += len(block)

        print("\n---\n".join(excerpts))
        return 0
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
