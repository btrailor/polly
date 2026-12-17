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
FICTION_PENDING_FILE = PROJECT_DIR / "pending" / "fiction-exemplars-pending.md"
CRAFT_FILE = Path(_cfg.get("craft_lessons_file", str(PROJECT_DIR / "craft-lessons.md")))
FICTION_ACTIVE_FILE = PROJECT_DIR / "fiction-exemplars.md"
VAULT_BASE = Path(_cfg.get("stories_base", "")).parent

VAULT_PENDING = VAULT_BASE / "Craft Lessons - Pending Review.md"
VAULT_FICTION_PENDING = VAULT_BASE / "Fiction Exemplars - Pending Review.md"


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
        # Craft lessons use Lesson/Application; fiction exemplars use
        # Why it works/How to apply. Accept either.
        lesson = field("Lesson") or field("Why it works")
        application = field("Application") or field("How to apply")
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


def format_fiction_active_entry(entry: dict) -> str:
    """Format an approved fiction exemplar as an active entry."""
    return (
        f"## {entry['date']} — {entry['technique']}\n\n"
        f"- **Source**: {entry['source']}\n"
        f"- **Passage**: {entry['passage']}\n"
        f"- **Why it works**: {entry['lesson']}\n"
        f"- **How to apply**: {entry['application']}\n"
        f"- **First applied**: (not yet applied)\n"
        f"- **Status**: active\n"
    )


def promote_entries(approved: list[dict], craft_text: str, formatter=format_active_entry) -> str:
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
        new_blocks.append(formatter(entry))

    # Insert before Retired section
    if insert_idx < len(lines):
        lines = lines[:insert_idx] + [""] + new_blocks + [""] + lines[insert_idx:]
    else:
        lines = lines + [""] + new_blocks

    return "\n".join(lines)


def ensure_active_file(path: Path, heading: str, blurb: str) -> None:
    """Create an active-lessons file if it does not exist."""
    if path.exists():
        return
    path.write_text(
        f"# {heading}\n\n"
        f"> {blurb}\n\n"
        "## Active Lessons\n\n"
        "## Retired Lessons\n\n(none)\n",
        encoding="utf-8",
    )


def process_one_kind(
    label: str,
    vault_pending: Path,
    local_pending: Path,
    active_file: Path,
    formatter,
    active_heading: str,
    active_blurb: str,
    dry_run: bool,
) -> int:
    """Promote approvals for one lesson kind. Returns the number promoted."""
    if not vault_pending.exists():
        print(f"[{label}] Vault pending file not found: {vault_pending}", file=sys.stderr)
        return 0
    if not local_pending.exists():
        print(f"[{label}] Local pending file not found: {local_pending}", file=sys.stderr)
        return 0

    vault_text = vault_pending.read_text(encoding="utf-8")
    vault_entries = parse_vault_pending(vault_text)
    local_text = local_pending.read_text(encoding="utf-8")
    local_entries = parse_local_pending(local_text)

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
        print(f"[{label}] No status changes found.", file=sys.stderr)
        return 0

    print(f"[{label}] Found {len(approved)} approved and {len(rejected)} rejected.", file=sys.stderr)

    if dry_run:
        for entry in approved:
            print(f"[{label}] [approve] {entry['date']} — {entry['technique']}")
        for entry in rejected:
            print(f"[{label}] [reject] {entry['date']} — {entry['technique']}")
        return 0

    ensure_active_file(active_file, active_heading, active_blurb)

    if approved:
        craft_text = active_file.read_text(encoding="utf-8")
        existing_techniques = set()
        for m in re.finditer(r"^##\s+\d{4}-\d{2}-\d{2}\s+[-–—]\s+(.+)$", craft_text, re.M):
            existing_techniques.add(m.group(1).strip().lower())

        new_approved = []
        for entry in approved:
            if entry["technique"].lower() in existing_techniques:
                print(f"[{label}] [skip] already active: {entry['technique']}", file=sys.stderr)
            else:
                new_approved.append(entry)

        if new_approved:
            updated = promote_entries(new_approved, craft_text, formatter=formatter)
            active_file.write_text(updated, encoding="utf-8")
            print(f"[{label}] Promoted {len(new_approved)} to {active_file}", file=sys.stderr)

    # Reconcile the pending backlog against the active file.
    #
    # A lesson that is already active should not sit in the review queue
    # waiting to be approved a second time. On 2026-12-12 twelve lessons were
    # promoted by hand during the loop repair and were left marked "pending"
    # in the backlog -- which would have sent Brett to review them twice.
    # This marks any already-active lesson in the backlog as "approved".
    updated_pending = update_pending_file(changed, local_text)
    updated_pending = mark_already_active(updated_pending, active_file, label)
    local_pending.write_text(updated_pending, encoding="utf-8")
    print(f"[{label}] Updated {len(changed)} status changes in {local_pending}", file=sys.stderr)
    return len(approved)


def mark_already_active(pending_text: str, active_file: Path, label: str) -> str:
    """Mark pending entries whose technique is already active as 'approved'.

    Keeps the review queue honest: a lesson already in the active file does
    not need approving again.
    """
    if not active_file.exists():
        return pending_text
    active_text = active_file.read_text(encoding="utf-8")
    active_titles = {
        m.group(1).strip().lower()
        for m in re.finditer(r"^##\s+\d{4}-\d{2}-\d{2}\s+[-–—]\s+(.+)$", active_text, re.M)
    }
    if not active_titles:
        return pending_text

    count = 0
    out = pending_text
    for m in re.finditer(r"^###\s+(\d{4}-\d{2}-\d{2})\s*[-–—]\s*(.+?)\s*$", pending_text, re.M):
        title = m.group(2).strip()
        if title.lower() not in active_titles:
            continue
        # Find this block's Status line and mark it approved.
        start = m.start()
        nxt = re.search(r"^###\s+", pending_text[m.end():], re.M)
        end = m.end() + (nxt.start() if nxt else len(pending_text) - m.end())
        block = pending_text[start:end]
        if re.search(r"\*\*Status\*\*:\s*approved", block):
            continue
        new_block = re.sub(r"(\*\*Status\*\*:\s*)pending", r"\1approved", block, count=1)
        if new_block != block:
            out = out.replace(block, new_block, 1)
            count += 1

    if count:
        print(f"[{label}] Marked {count} already-active entries as approved in the backlog.", file=sys.stderr)
    return out


def main() -> int:
    import argparse
    parser = argparse.ArgumentParser(description="Promote approved craft lessons from vault to active file.")
    parser.add_argument("--dry-run", action="store_true", help="Show what would be promoted but don't write files.")
    args = parser.parse_args()

    if not check_vault():
        return 1

    # Craft lessons.
    process_one_kind(
        "craft",
        VAULT_PENDING,
        PENDING_FILE,
        CRAFT_FILE,
        format_active_entry,
        "Craft Lessons — The Loom",
        "Lessons extracted from the corpus that progressively improve creative output.",
        args.dry_run,
    )

    # Fiction exemplars.
    process_one_kind(
        "fiction",
        VAULT_FICTION_PENDING,
        FICTION_PENDING_FILE,
        FICTION_ACTIVE_FILE,
        format_fiction_active_entry,
        "Fiction Exemplars — The Loom",
        "Techniques DEMONSTRATED in real passages, injected into generation prompts as worked examples.",
        args.dry_run,
    )

    # Re-sync vault to reflect the changes.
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