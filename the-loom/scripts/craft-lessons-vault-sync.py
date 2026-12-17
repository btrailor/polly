#!/usr/bin/env python3
"""
The Loom — Craft Lessons Vault Sync.

Syncs pending craft lesson candidates and active lessons to the Obsidian vault
so Brett can review and approve them in Obsidian via LiveSync.

Two outputs:
1. Pending review file: vault/Projects/The Loom/Craft Lessons - Pending Review.md
2. Active lessons file: vault/Projects/The Loom/Craft Lessons - Active.md

Brett edits the pending review file in Obsidian — changing `Status: pending` to
`Status: approved` or `Status: rejected`. The promotion script
(craft-lessons-promote.py) reads the vault file and applies changes.

Usage:
    python3 craft-lessons-vault-sync.py
    python3 craft-lessons-vault-sync.py --dry-run

Run as part of the gleaner cron, after glean.py.
"""

import re
import sys
from datetime import date, datetime
from pathlib import Path

from loom_config import load_config

_cfg = load_config()
PROJECT_DIR = Path.home() / ".openclaw" / "workspace" / "projects" / "the-loom"
PENDING_FILE = PROJECT_DIR / "pending" / "craft-lessons-pending.md"
FICTION_PENDING_FILE = PROJECT_DIR / "pending" / "fiction-exemplars-pending.md"
CRAFT_FILE = Path(_cfg.get("craft_lessons_file", str(PROJECT_DIR / "craft-lessons.md")))
FICTION_ACTIVE_FILE = PROJECT_DIR / "fiction-exemplars.md"
VAULT_BASE = Path(_cfg.get("stories_base", "")).parent  # .../Projects/The Loom/

VAULT_PENDING = VAULT_BASE / "Craft Lessons - Pending Review.md"
VAULT_ACTIVE = VAULT_BASE / "Craft Lessons - Active.md"
VAULT_FICTION_PENDING = VAULT_BASE / "Fiction Exemplars - Pending Review.md"
VAULT_FICTION_ACTIVE = VAULT_BASE / "Fiction Exemplars - Active.md"


def check_vault() -> bool:
    """Check if vault is accessible."""
    if not VAULT_BASE.exists():
        print(f"Error: vault path not accessible: {VAULT_BASE}", file=sys.stderr)
        return False
    return True


def parse_pending_entries(text: str) -> list[dict]:
    """Parse candidate entries from the pending file."""
    entries = []
    blocks = re.split(r"\n(?=###\s+)", text)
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
        # Craft lessons use Lesson/Application; fiction exemplars use
        # Why it works/How to apply. Accept either so one parser serves both.
        lesson = field("Lesson") or field("Why it works")
        application = field("Application") or field("How to apply")
        query = field("Extracted from query")
        status_match = re.search(r"\*\*Status\*\*:\s*(\w+)", block)
        status = status_match.group(1).strip() if status_match else "pending"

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


def format_vault_pending(entries: list[dict]) -> str:
    """Format pending entries as a vault review file."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    # Count by status
    pending = [e for e in entries if e["status"] == "pending"]
    approved = [e for e in entries if e["status"] == "approved"]
    rejected = [e for e in entries if e["status"] == "rejected"]

    lines = [
        "---",
        'title: "Craft Lessons - Pending Review"',
        f"created: 2026-07-26",
        f"updated: {date.today().isoformat()}",
        "domain: scrolls",
        "stage: project",
        "tags:",
        "  - loom",
        "  - craft-lessons",
        "  - review",
        "---",
        "",
        "# Craft Lessons — Pending Review",
        "",
        f"> Synced from the Loom gleaner at {now}.",
        "> Edit Status lines below to approve or reject candidates.",
        "> Run `craft-lessons-promote.py` to apply changes to the active lessons file.",
        "",
        f"**Summary**: {len(pending)} pending | {len(approved)} approved | {len(rejected)} rejected | {len(entries)} total",
        "",
        "## How to Review",
        "",
        "1. Read each candidate below.",
        "2. Change `**Status**: pending` to `**Status**: approved` or `**Status**: rejected`.",
        "3. Run `craft-lessons-promote.py` (or the cron will run it automatically).",
        "4. Approved lessons will be promoted to [[Craft Lessons - Active]] and start being applied to scene generation.",
        "",
        "## Candidates",
        "",
    ]

    for e in entries:
        lines.append(e["raw_block"])
        lines.append("")

    return "\n".join(lines)


def format_vault_active(text: str) -> str:
    """Format active lessons as a vault file, adding frontmatter."""
    # Strip any existing frontmatter
    body = re.sub(r"^---\n.*?\n---\n", "", text, flags=re.S).strip()

    lines = [
        "---",
        'title: "Craft Lessons - Active"',
        f"created: 2026-07-26",
        f"updated: {date.today().isoformat()}",
        "domain: scrolls",
        "stage: knowledge",
        "tags:",
        "  - loom",
        "  - craft-lessons",
        "  - active",
        "---",
        "",
        body,
        "",
        "## Related",
        "",
        "- [[Craft Lessons - Pending Review]] — candidates awaiting approval",
        "- [[The Loom]] — the Loom system",
        "",
        "*Domain: [[00_Scrolls Hub]]*",
    ]
    return "\n".join(lines)


def format_vault_fiction_pending(entries: list[dict]) -> str:
    """Format fiction exemplars as a vault review file."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    pending = [e for e in entries if e["status"] == "pending"]
    approved = [e for e in entries if e["status"] == "approved"]
    rejected = [e for e in entries if e["status"] == "rejected"]

    lines = [
        "---",
        'title: "Fiction Exemplars - Pending Review"',
        "created: 2026-11-15",
        f"updated: {date.today().isoformat()}",
        "domain: scrolls",
        "stage: project",
        "tags:",
        "  - loom",
        "  - craft-lessons",
        "  - fiction-exemplars",
        "  - review",
        "---",
        "",
        "# Fiction Exemplars — Pending Review",
        "",
        f"> Synced from the Loom gleaner at {now}.",
        "> Each entry is a technique DEMONSTRATED in a real passage, not defined.",
        "> Edit Status lines below to approve or reject candidates.",
        "",
        f"**Summary**: {len(pending)} pending | {len(approved)} approved | {len(rejected)} rejected | {len(entries)} total",
        "",
        "## How to Review",
        "",
        "1. Read each candidate below.",
        "2. Change `**Status**: pending` to `**Status**: approved` or `**Status**: rejected`.",
        "3. The gleaner cron runs the promotion step automatically.",
        "4. Approved exemplars are injected into scene generation as demonstrated technique references.",
        "",
        "## Candidates",
        "",
    ]

    for e in entries:
        lines.append(e["raw_block"])
        lines.append("")

    return "\n".join(lines)


def format_vault_fiction_active(text: str) -> str:
    """Format active fiction exemplars as a vault file, adding frontmatter."""
    body = re.sub(r"^---\n.*?\n---\n", "", text, flags=re.S).strip()

    lines = [
        "---",
        'title: "Fiction Exemplars - Active"',
        "created: 2026-11-15",
        f"updated: {date.today().isoformat()}",
        "domain: scrolls",
        "stage: knowledge",
        "tags:",
        "  - loom",
        "  - craft-lessons",
        "  - fiction-exemplars",
        "  - active",
        "---",
        "",
        body,
        "",
        "## Related",
        "",
        "- [[Fiction Exemplars - Pending Review]] — candidates awaiting approval",
        "- [[Craft Lessons - Active]] — the abstract craft lessons",
        "",
        "*Domain: [[00_Scrolls Hub]]*",
    ]
    return "\n".join(lines)


def main() -> int:
    import argparse
    parser = argparse.ArgumentParser(description="Sync craft lessons to the Obsidian vault.")
    parser.add_argument("--dry-run", action="store_true", help="Print what would be written but don't write files.")
    args = parser.parse_args()

    if not check_vault():
        return 1

    # Sync pending review file
    if PENDING_FILE.exists():
        text = PENDING_FILE.read_text(encoding="utf-8")
        entries = parse_pending_entries(text)
        vault_content = format_vault_pending(entries)
        if args.dry_run:
            print(f"[dry-run] Would write {len(entries)} entries to {VAULT_PENDING}")
        else:
            VAULT_PENDING.write_text(vault_content, encoding="utf-8")
            pending_count = sum(1 for e in entries if e["status"] == "pending")
            approved_count = sum(1 for e in entries if e["status"] == "approved")
            rejected_count = sum(1 for e in entries if e["status"] == "rejected")
            print(f"Synced {len(entries)} pending entries to vault ({pending_count} pending, {approved_count} approved, {rejected_count} rejected)")
    else:
        print(f"No pending file found at {PENDING_FILE}", file=sys.stderr)

    # Sync active lessons file
    if CRAFT_FILE.exists():
        text = CRAFT_FILE.read_text(encoding="utf-8")
        vault_active = format_vault_active(text)
        if args.dry_run:
            print(f"[dry-run] Would write active lessons to {VAULT_ACTIVE}")
        else:
            VAULT_ACTIVE.write_text(vault_active, encoding="utf-8")
            # Count active lessons
            active_count = len(re.findall(r"^##\s+\d{4}-", text, re.M))
            print(f"Synced {active_count} active lessons to vault")
    else:
        print(f"No active lessons file found at {CRAFT_FILE}", file=sys.stderr)

    # Sync fiction exemplars pending review file.
    # Before this, fiction exemplars were written to a pending file that was
    # never synced to the vault and never read by any generator -- a dead end.
    if FICTION_PENDING_FILE.exists():
        text = FICTION_PENDING_FILE.read_text(encoding="utf-8")
        entries = parse_pending_entries(text)
        vault_content = format_vault_fiction_pending(entries)
        if args.dry_run:
            print(f"[dry-run] Would write {len(entries)} fiction exemplars to {VAULT_FICTION_PENDING}")
        else:
            VAULT_FICTION_PENDING.write_text(vault_content, encoding="utf-8")
            pending_count = sum(1 for e in entries if e["status"] == "pending")
            approved_count = sum(1 for e in entries if e["status"] == "approved")
            rejected_count = sum(1 for e in entries if e["status"] == "rejected")
            print(f"Synced {len(entries)} fiction exemplars to vault ({pending_count} pending, {approved_count} approved, {rejected_count} rejected)")
    else:
        print(f"No fiction exemplars pending file found at {FICTION_PENDING_FILE}", file=sys.stderr)

    # Sync active fiction exemplars file.
    if not FICTION_ACTIVE_FILE.exists():
        FICTION_ACTIVE_FILE.write_text(
            "# Fiction Exemplars — The Loom\n\n"
            "> Techniques DEMONSTRATED in real passages, not defined.\n\n"
            "## Active Lessons\n\n"
            "## Retired Lessons\n\n(none)\n",
            encoding="utf-8",
        )
    if FICTION_ACTIVE_FILE.exists():
        text = FICTION_ACTIVE_FILE.read_text(encoding="utf-8")
        vault_active = format_vault_fiction_active(text)
        if args.dry_run:
            print(f"[dry-run] Would write active fiction exemplars to {VAULT_FICTION_ACTIVE}")
        else:
            VAULT_FICTION_ACTIVE.write_text(vault_active, encoding="utf-8")
            active_count = len(re.findall(r"^##\s+\d{4}-", text, re.M))
            print(f"Synced {active_count} active fiction exemplars to vault")
    else:
        print(f"No active fiction exemplars file found at {FICTION_ACTIVE_FILE}", file=sys.stderr)

    return 0


if __name__ == "__main__":
    sys.exit(main())