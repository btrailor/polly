#!/usr/bin/env python3
"""
The Loom — Craft Lesson Approval Helper.

Promotes approved candidate lessons from pending/craft-lessons-pending.md into
the active craft-lessons.md. This is the human-in-the-loop gate required by
SPEC.md Section 6.

Usage:
    # Interactive: list pending candidates and approve by number
    python3 scripts/approve-craft-lessons.py --interactive

    # Approve specific candidates by their pending index (1-based)
    python3 scripts/approve-craft-lessons.py --approve 1 3 5

    # Approve all currently pending candidates
    python3 scripts/approve-craft-lessons.py --approve-all

    # List pending candidates without changing anything
    python3 scripts/approve-craft-lessons.py --list
"""

import argparse
import re
import sys
from datetime import date
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
CRAFT_FILE = PROJECT_DIR / "craft-lessons.md"
PENDING_FILE = PROJECT_DIR / "pending" / "craft-lessons-pending.md"


class ApprovalError(Exception):
    pass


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
        lesson = field("Lesson")
        application = field("Application")

        entries.append(
            {
                "date": entry_date,
                "technique": technique,
                "source": source,
                "chunk": chunk,
                "passage": passage,
                "why": lesson,
                "apply": application,
                "raw": block,
            }
        )
    return entries


def format_active_entry(entry: dict) -> str:
    date_str = date.today().isoformat()
    passage = _unquote(entry.get("passage", ""))
    if passage and not passage.startswith('"'):
        passage = f'"{passage}"'
    lines = [
        f"## {date_str} — {entry['technique']}",
        "",
        f"- **Source**: {entry['source']}",
        f"- **Passage**: {passage}",
        f"- **Lesson**: {entry['why']}",
        f"- **Application**: {entry['apply']}",
        f"- **First applied**: (pending — will be filled on first use)",
        "- **Status**: active",
        "",
    ]
    return "\n".join(lines)


def ensure_active_file() -> None:
    if not CRAFT_FILE.exists():
        CRAFT_FILE.write_text(
            "# Craft Lessons — The Loom\n\n"
            "> Lessons extracted from the corpus that progressively improve creative output.\n"
            "> System drafts lessons as it reads; Brett reviews and approves.\n\n"
            "## Active Lessons\n\n"
            "## Retired Lessons\n\n(none)\n",
            encoding="utf-8",
        )


def insert_active_entry(entry: dict) -> None:
    """Insert the approved entry under the '## Active Lessons' heading."""
    ensure_active_file()
    text = CRAFT_FILE.read_text(encoding="utf-8")
    match = re.search(r"^(##\s*Active Lessons\s*)\n", text, re.M | re.I)
    if not match:
        raise ApprovalError("Could not find '## Active Lessons' heading in craft-lessons.md")

    insert_pos = match.end()
    new_text = text[:insert_pos] + format_active_entry(entry) + "\n" + text[insert_pos:]
    CRAFT_FILE.write_text(new_text, encoding="utf-8")


def remove_pending_entries(indices: list[int], entries: list[dict]) -> None:
    """Rewrite pending file, keeping only entries whose 1-based index is not approved."""
    to_remove = {i - 1 for i in indices}
    kept_blocks = []
    for i, entry in enumerate(entries):
        if i not in to_remove:
            kept_blocks.append(entry["raw"])

    # Preserve header text before the first ### entry.
    full_text = PENDING_FILE.read_text(encoding="utf-8")
    header_match = re.search(r"^(.*?)(?=\n###\s+)", full_text, re.S)
    header = header_match.group(1) if header_match else ""
    new_text = header + "\n".join(kept_blocks)
    PENDING_FILE.write_text(new_text, encoding="utf-8")


def list_pending(entries: list[dict]) -> None:
    if not entries:
        print("No pending craft-lesson candidates.")
        return
    for i, e in enumerate(entries, 1):
        print(f"[{i}] {e['date']} — {e['technique']}")
        print(f"    Source: {e['source']}")
        print(f"    Why: {e['why'][:120]}{'...' if len(e['why']) > 120 else ''}")
        print()


def interactive_approve(entries: list[dict]) -> list[int]:
    if not entries:
        print("No pending candidates to approve.")
        return []
    list_pending(entries)
    print("Enter numbers to approve, separated by spaces, or 'all' for all, or 'none' to cancel.")
    response = input("Approve: ").strip().lower()
    if response in ("", "none", "n"):
        return []
    if response == "all":
        return list(range(1, len(entries) + 1))
    try:
        nums = [int(x) for x in response.split()]
        if any(n < 1 or n > len(entries) for n in nums):
            raise ValueError("out of range")
        return nums
    except ValueError as e:
        raise ApprovalError(f"Invalid selection: {e}")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Promote craft-lesson candidates from pending to active."
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument(
        "--interactive", "-i", action="store_true", help="List and approve interactively."
    )
    group.add_argument(
        "--approve",
        nargs="+",
        type=int,
        metavar="N",
        help="Approve candidates by their 1-based pending index.",
    )
    group.add_argument("--approve-all", action="store_true", help="Approve all pending candidates.")
    group.add_argument("--list", "-l", action="store_true", help="List pending candidates only.")
    args = parser.parse_args()

    if not PENDING_FILE.exists():
        print("No pending file yet. Run scripts/glean.py first.")
        return 0

    entries = parse_pending_entries(PENDING_FILE.read_text(encoding="utf-8"))

    if args.list:
        list_pending(entries)
        return 0

    if args.interactive:
        try:
            indices = interactive_approve(entries)
        except ApprovalError as e:
            print(f"Error: {e}", file=sys.stderr)
            return 1
    elif args.approve_all:
        indices = list(range(1, len(entries) + 1))
    else:
        indices = args.approve

    if not indices:
        print("Nothing approved.")
        return 0

    if any(n < 1 or n > len(entries) for n in indices):
        print(
            f"Error: index out of range (valid: 1–{len(entries)})", file=sys.stderr
        )
        return 1

    approved = [entries[n - 1] for n in sorted(set(indices))]
    for entry in approved:
        insert_active_entry(entry)
        print(f"Approved: {entry['technique']} ({entry['source']})")

    remove_pending_entries(sorted(set(indices)), entries)
    print(f"Promoted {len(approved)} candidate(s) to {CRAFT_FILE.relative_to(PROJECT_DIR)}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
