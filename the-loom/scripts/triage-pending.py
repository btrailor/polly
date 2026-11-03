#!/usr/bin/env python3
"""
The Loom — Weekly Triage of Pending Craft Lesson Candidates.

Scans pending/craft-lessons-pending.md and pending/fiction-exemplars-pending.md
for backlog growth, detects obvious duplicates and restatements of active
lessons, auto-rejects clear duplicates, and writes a triage report for Brett's
review.

Usage:
    python3 scripts/triage-pending.py           # triage + write report
    python3 scripts/triage-pending.py --dry-run # report only, no auto-rejection
    python3 scripts/triage-pending.py --report  # just print the report

Designed to run weekly (Sundays) via OpenClaw cron.
"""

import argparse
import re
import sys
from collections import Counter, defaultdict
from datetime import date, datetime
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
CRAFT_FILE = PROJECT_DIR / "craft-lessons.md"
PENDING_FILE = PROJECT_DIR / "pending" / "craft-lessons-pending.md"
FICTION_PENDING_FILE = PROJECT_DIR / "pending" / "fiction-exemplars-pending.md"
REPORT_FILE = PROJECT_DIR / "pending" / "triage-report.md"


def parse_entries(text: str) -> list[dict]:
    """Parse candidate entries from a pending or active file."""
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
        status = field("Status") or "pending"

        entries.append({
            "date": entry_date,
            "technique": technique,
            "source": source,
            "chunk": chunk,
            "status": status,
            "raw": block,
        })
    return entries


def normalize_technique(name: str) -> str:
    """Normalize a technique name for duplicate detection."""
    s = name.lower().strip()
    s = re.sub(r"[^\w\s]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def find_duplicates(pending: list[dict], active: list[dict]) -> list[dict]:
    """Find pending entries that duplicate active lessons or other pending entries.

    Returns a list of entries to auto-reject, each with a 'reject_reason' field.
    """
    rejections = []
    active_norms = {normalize_technique(e["technique"]) for e in active}
    seen_pending: dict[str, dict] = {}

    for entry in pending:
        if entry["status"] != "pending":
            continue
        norm = normalize_technique(entry["technique"])

        # Check against active lessons.
        if norm in active_norms:
            rejections.append({
                **entry,
                "reject_reason": f"Restates active lesson: '{entry['technique']}'",
            })
            continue

        # Check against other pending entries (keep first, reject later duplicates).
        if norm in seen_pending:
            rejections.append({
                **entry,
                "reject_reason": f"Duplicate of pending entry: '{seen_pending[norm]['technique']}' ({seen_pending[norm]['date']})",
            })
            continue

        seen_pending[norm] = entry

    return rejections


def group_by_technique_keyword(entries: list[dict]) -> dict[str, list[dict]]:
    """Group pending entries by their primary technique keyword for the report."""
    groups: dict[str, list[dict]] = defaultdict(list)
    for e in entries:
        if e["status"] != "pending":
            continue
        # Use first 2 words of normalized technique as group key.
        words = normalize_technique(e["technique"]).split()[:2]
        key = " ".join(words) if words else "other"
        groups[key].append(e)
    return groups


def write_triage_report(
    craft_pending: list[dict],
    fiction_pending: list[dict],
    auto_rejects: list[dict],
    active_count: int,
) -> str:
    """Write the triage report to pending/triage-report.md and return the text."""
    craft_pending_only = [e for e in craft_pending if e["status"] == "pending"]
    fiction_pending_only = [e for e in fiction_pending if e["status"] == "pending"]

    now = datetime.now().astimezone().strftime("%Y-%m-%d %H:%M %Z")

    lines = [
        "# Loom Triage Report",
        "",
        f"_Generated: {now}_",
        "",
        "## Summary",
        "",
        f"- **Active lessons**: {active_count}",
        f"- **Craft candidates pending**: {len(craft_pending_only)}",
        f"- **Fiction exemplars pending**: {len(fiction_pending_only)}",
        f"- **Auto-rejected duplicates**: {len(auto_rejects)}",
        f"- **Needs your review**: {len(craft_pending_only) + len(fiction_pending_only) - len(auto_rejects)}",
        "",
    ]

    if auto_rejects:
        lines.extend([
            "## Auto-rejected (clear duplicates)",
            "",
            "These entries duplicate active lessons or other pending entries. ",
            "They will be marked as rejected unless --dry-run was used.",
            "",
            "| Date | Technique | Reason |",
            "|------|-----------|--------|",
        ])
        for r in auto_rejects:
            lines.append(f"| {r['date']} | {r['technique'][:50]} | {r['reject_reason'][:60]} |")
        lines.append("")

    # Group remaining pending craft candidates by technique keyword.
    remaining_craft = [e for e in craft_pending_only
                       if not any(r["chunk"] == e["chunk"] and r["technique"] == e["technique"]
                                  for r in auto_rejects)]
    if remaining_craft:
        groups = group_by_technique_keyword(remaining_craft)
        lines.extend([
            "## Craft candidates — grouped for review",
            "",
            f"_{len(remaining_craft)} entries grouped by technique keyword._",
            "",
        ])
        for key in sorted(groups, key=lambda k: -len(groups[k])):
            entries = groups[key]
            lines.append(f"### {key} ({len(entries)} entries)")
            lines.append("")
            for e in entries:
                lines.append(f"- **{e['date']}** — {e['technique']}")
                lines.append(f"  - Source: {e['source'][:80]}")
            lines.append("")

    if fiction_pending_only:
        lines.extend([
            "## Fiction exemplars — pending",
            "",
            f"_{len(fiction_pending_only)} entries awaiting review._",
            "",
        ])
        for e in fiction_pending_only:
            lines.append(f"- **{e['date']}** — {e['technique']}")
            lines.append(f"  - Source: {e['source'][:80]}")
        lines.append("")

    lines.extend([
        "## Action required",
        "",
        "1. Review the craft candidates above.",
        "2. Run `scripts/approve-craft-lessons.py --approve N M ...` to promote.",
        "3. Auto-rejected entries are marked in the pending file — no action needed.",
        "",
    ])

    text = "\n".join(lines)
    REPORT_FILE.parent.mkdir(parents=True, exist_ok=True)
    REPORT_FILE.write_text(text, encoding="utf-8")
    return text


def mark_rejected(rejects: list[dict]) -> int:
    """Mark rejected entries in the pending file by changing their Status field."""
    if not PENDING_FILE.exists():
        return 0
    text = PENDING_FILE.read_text(encoding="utf-8")
    count = 0
    for r in rejects:
        # Find the entry block and change Status: pending → Status: auto-rejected
        old = f"- **Status**: pending"
        # We need to target the specific block. Use chunk_id for uniqueness.
        chunk = r.get("chunk", "")
        if not chunk:
            continue
        # Find the block containing this chunk and replace its status.
        pattern = rf"(\*\*Chunk\*\*:\s*`{re.escape(chunk)}`.*?\*\*Status\*\*:\s*)pending"
        replacement = r"\1auto-rejected"
        new_text = re.sub(pattern, replacement, text, flags=re.DOTALL)
        if new_text != text:
            text = new_text
            count += 1
    if count > 0:
        PENDING_FILE.write_text(text, encoding="utf-8")
    return count


def main() -> int:
    parser = argparse.ArgumentParser(description="Weekly triage of pending craft lesson candidates.")
    parser.add_argument("--dry-run", action="store_true", help="Report only — do not auto-reject duplicates.")
    parser.add_argument("--report", action="store_true", help="Print report and exit (no file write, no rejection).")
    args = parser.parse_args()

    # Load entries.
    craft_pending = []
    if PENDING_FILE.exists():
        craft_pending = parse_entries(PENDING_FILE.read_text(encoding="utf-8"))

    fiction_pending = []
    if FICTION_PENDING_FILE.exists():
        fiction_pending = parse_entries(FICTION_PENDING_FILE.read_text(encoding="utf-8"))

    active = []
    if CRAFT_FILE.exists():
        active = parse_entries(CRAFT_FILE.read_text(encoding="utf-8"))

    active_count = len([e for e in active if e["status"] == "active"])

    # Find duplicates.
    auto_rejects = find_duplicates(craft_pending, active)

    # Generate report.
    report = write_triage_report(craft_pending, fiction_pending, auto_rejects, active_count)

    if args.report:
        print(report)
        return 0

    # Auto-reject unless dry-run.
    rejected_count = 0
    if not args.dry_run:
        rejected_count = mark_rejected(auto_rejects)
        if rejected_count:
            print(f"[triage] Auto-rejected {rejected_count} duplicate entries in {PENDING_FILE.name}", file=sys.stderr)
        else:
            print("[triage] No duplicates to auto-reject.", file=sys.stderr)
    else:
        print("[triage] Dry run — no entries rejected.", file=sys.stderr)

    print(f"[triage] Report written to {REPORT_FILE}", file=sys.stderr)
    print(f"[triage] Summary: {len(craft_pending)} craft pending, {len(fiction_pending)} fiction pending, "
          f"{len(auto_rejects)} duplicates found, {active_count} active lessons.", file=sys.stderr)

    return 0


if __name__ == "__main__":
    sys.exit(main())