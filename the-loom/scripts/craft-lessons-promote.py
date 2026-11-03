#!/usr/bin/env python3
"""
The Loom — Craft Lessons Promotion.

Reads the vault pending review file (Craft Lessons - Pending Review.md) and
promotes approved candidates to the active craft-lessons.md file. Also updates
the pending file to reflect status changes.

This is the Obsidian-based replacement for approve-craft-lessons.py. Brett
edits the vault file in Obsidian — changing `Status: pending` to
`Status: approved` or `Status: rejected` — and this script applies those
changes.

Usage:
    python3 craft-lessons-promote.py
    python3 craft-lessons-promote.py --dry-run

Run as part of the gleaner cron (after vault-sync), or manually.
"""

import re
import sys
from datetime import date
from pathlib import Path

from loom_config import load_config

_cfg = load_config()
PROJECT_DIR = Path.home() / ".openclaw" / "workspace" / "projects" / "the-loom"
PENDING_FILE = PROJECT_DIR / "pending" / "craft-lessons-pending.md"
CRAFT_FILE = Path(_cfg.get("craft_lessons_file", str(PROJECT_DIR / "craft-lessons.md")))
VAULT_BASE = Path(_cfg.get("stories_base", "")).parent

VAULT_PENDING = VAULT_BASE / "Craft Lessons - Pending Review.md"


class PromoteError(Exception):
    pass


def check_vault() -> bool:
    if not VAULT_BASE.exists():
        print(f"Error: vault path not accessible: {VAULT_BASE}", file=sys.stderr)
        return False
    return True


def parse_vault_pending(text: str) -> list[dict]:
    """Parse entries from the vault pending review file, preserving Status edits."""
    entries = []
    # Strip frontmatter
    body = re.sub(r"^---\n.*?\n---\n", "", text, flags=re.S)

    blocks = re.split(r"\n(?=###\s+)", body)
    for block in blocks:
        if not block.strip():
            continue
        title_match = re.search(r"^###\s+(\d{4}-\d{2}-\d{2})\s*[-–—]\s*(.+)$", block, re.M)
        if not title_match:
            continue
        entry_date = title_match.group(1)
        technique = title_match.group(2).strip()

        def field(label: str) -> str:
            m = re.search(rf"\*\*{label}\*\*:\s*(.+?)\n", block)
            return m.group(1).strip() if m else ""

        source = field("Source")
        chunk = field("Chunk").strip("`")
        passage = field("Passage")
        lesson = field("Lesson")
        application = field("Application")
        query = field("Extracted from query")
        status_match = re.search(r"\*\*Status\*\*:\s*(\w+)", block)
        status = status_match.group(1).strip().lower() if status_match else "pending"

        entries.append({
            "date": entry_date,
            "technique": technique,
            "source": source,
            "chunk": chunk,
            "passage": passage,
            "lesson": lesson,
            "application": application,
            "query": query,
            "status": status,
            "raw_block": block.strip(),
        })
    return entries


def parse_local_pending(text: str) -> list[dict]:
    """Parse entries from the local pending file (same format)."""
    return parse_vault_pending(text)


def format_active_entry(entry: dict) -> str:
    """Format an approved entry as an active lesson in craft-lessons.md."""
    return (
        f"## {entry['date']} — {entry['technique']}\n\n"
        f"- **Source**: {entry['source']}\n"
        f"- **Passage**: {entry['passage']}\n"
        f"- **Lesson**: {entry['lesson']}\n"
        f"- **Application**: {entry['application']}\n"
        f"- **First applied**: (not yet applied)\n"
        f"- **Status**: active\n"
    )


def update_pending_file(entries: list[dict], original_text: str) -> str:
    """Update the local pending file with status changes from the vault."""
    text = original_text
    for entry in entries:
        if entry["status"] == "pending":
            continue
        # Replace the status line in the original block
        old_status_pattern = r"(\*\*Status\*\*:\s*)pending"
        new_status = entry["status"]
        # Find the block by its heading
        heading = re.escape(f"### {entry['date']} — {entry['technique']}")
        pattern = rf"({heading}.*?)(\*\*Status\*\*:\s*)\w+(\s*\n)"
        replacement = rf"\1\2{new_status}\3"
        text = re.sub(pattern, replacement, text, flags=re.S, count=1)
    return text


def promote_entries(approved: list[dict], craft_text: str) -> str:
    """Add approved entries to the active lessons file."""
    # Find the "## Retired Lessons" section (or end of file) to insert before
    lines = craft_text.rstrip().split("\n")
    insert_idx = len(lines)
    for i, line in enumerate(lines):
        if line.strip().startswith("## Retired"):
            insert_idx = i
            break

    # Build new entries
    new_blocks = []
    for entry in approved:
        new_blocks.append(format_active_entry(entry))

    # Insert before Retired section
    if insert_idx < len(lines):
        lines = lines[:insert_idx] + [""] + new_blocks + [""] + lines[insert_idx:]
    else:
        lines = lines + [""] + new_blocks

    return "\n".join(lines)


def main() -> int:
    import argparse
    parser = argparse.ArgumentParser(description="Promote approved craft lessons from vault to active file.")
    parser.add_argument("--dry-run", action="store_true", help="Show what would be promoted but don't write files.")
    args = parser.parse_args()

    if not check_vault():
        return 1

    if not VAULT_PENDING.exists():
        print(f"Vault pending file not found: {VAULT_PENDING}", file=sys.stderr)
        return 1

    # Read vault pending file (has Brett's Status edits)
    vault_text = VAULT_PENDING.read_text(encoding="utf-8")
    vault_entries = parse_vault_pending(vault_text)

    # Read local pending file
    if not PENDING_FILE.exists():
        print(f"Local pending file not found: {PENDING_FILE}", file=sys.stderr)
        return 1
    local_text = PENDING_FILE.read_text(encoding="utf-8")
    local_entries = parse_local_pending(local_text)

    # Find entries that changed status
    vault_by_key = {(e["date"], e["technique"]): e for e in vault_entries}
    changed = []
    approved = []
    rejected = []

    for entry in local_entries:
        key = (entry["date"], entry["technique"])
        vault_entry = vault_by_key.get(key)
        if vault_entry and vault_entry["status"] != entry["status"]:
            if vault_entry["status"] == "approved":
                approved.append(vault_entry)
                changed.append(vault_entry)
            elif vault_entry["status"] == "rejected":
                rejected.append(vault_entry)
                changed.append(vault_entry)

    if not changed:
        print("No status changes found in vault review file.")
        return 0

    print(f"Found {len(approved)} approved and {len(rejected)} rejected entries.", file=sys.stderr)

    if args.dry_run:
        for entry in approved:
            print(f"[approve] {entry['date']} — {entry['technique']}")
        for entry in rejected:
            print(f"[reject] {entry['date']} — {entry['technique']}")
        return 0

    # 1. Promote approved entries to craft-lessons.md
    if approved:
        craft_text = CRAFT_FILE.read_text(encoding="utf-8")
        # Check for duplicates already in active file
        existing_techniques = set()
        for m in re.finditer(r"^##\s+\d{4}-\d{2}-\d{2}\s+[-–—]\s+(.+)$", craft_text, re.M):
            existing_techniques.add(m.group(1).strip().lower())

        new_approved = []
        for entry in approved:
            if entry["technique"].lower() in existing_techniques:
                print(f"[skip] already active: {entry['technique']}", file=sys.stderr)
            else:
                new_approved.append(entry)

        if new_approved:
            updated_craft = promote_entries(new_approved, craft_text)
            CRAFT_FILE.write_text(updated_craft, encoding="utf-8")
            print(f"Promoted {len(new_approved)} lessons to {CRAFT_FILE}", file=sys.stderr)

    # 2. Update local pending file with new statuses
    updated_pending = update_pending_file(changed, local_text)
    PENDING_FILE.write_text(updated_pending, encoding="utf-8")
    print(f"Updated {len(changed)} status changes in {PENDING_FILE}", file=sys.stderr)

    # 3. Re-sync vault to reflect the changes
    # (The cron will do this, but we do it here too for immediate consistency)
    try:
        sync_script = PROJECT_DIR / "scripts" / "craft-lessons-vault-sync.py"
        if sync_script.exists():
            import subprocess
            subprocess.run(
                ["/Library/Frameworks/Python.framework/Versions/3.11/bin/python3", str(sync_script)],
                capture_output=True, text=True, timeout=30
            )
            print("Re-synced vault files.", file=sys.stderr)
    except Exception as e:
        print(f"[warning] vault re-sync failed: {e}", file=sys.stderr)

    return 0


if __name__ == "__main__":
    sys.exit(main())