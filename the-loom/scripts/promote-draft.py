#!/usr/bin/env python3
"""
The Loom — Draft Promotion.

Promotes a draft from the workspace to the published vault folder, with a
frontmatter record of where it came from and what was applied to it.

The publishing workflow was designed in SPEC.md §7 from day one, but the
destination folder (`03-Scrolls/Loom/`) was never created, so nothing had
ever been publishable. This script is the missing last step.

Usage:
    # List drafts that have not yet been published.
    python3 scripts/promote-draft.py --list

    # Show what promoting a specific draft would do.
    python3 scripts/promote-draft.py --draft 2026-10-15 --dry-run

    # Publish it.
    python3 scripts/promote-draft.py --draft 2026-10-15

    # Publish several at once.
    python3 scripts/promote-draft.py --draft 2026-10-13 --draft 2026-10-14
"""

import argparse
import re
import sys
from datetime import date, datetime
from pathlib import Path

from loom_config import load_config

_cfg = load_config()
PROJECT_DIR = Path(__file__).resolve().parent.parent
DRAFTS_DIR = PROJECT_DIR / "drafts"

# Vault root: .../Projects/The Loom/ -> .../vault/
VAULT_PROJECTS = Path(_cfg.get("stories_base", "")).parent
VAULT_ROOT = VAULT_PROJECTS.parent
PUBLISH_ROOT = VAULT_ROOT / "03-Scrolls" / "Loom"


class PromoteError(Exception):
    pass


def parse_frontmatter(text: str) -> tuple[dict, str]:
    """Split a draft into (frontmatter dict, body)."""
    fm: dict = {}
    body = text
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if m:
        body = text[m.end():]
        for line in m.group(1).splitlines():
            if ":" in line and not line.startswith((" ", "\t", "-")):
                key, val = line.split(":", 1)
                fm[key.strip()] = val.strip().strip('"').strip("'")
    return fm, body


def find_drafts() -> list[Path]:
    """Return all draft files, newest first."""
    if not DRAFTS_DIR.exists():
        return []
    files: list[Path] = []
    for sub in ("daily", "weekly", "monthly"):
        d = DRAFTS_DIR / sub
        if d.exists():
            files.extend(sorted(d.glob("*.md"), reverse=True))
    return files


def cadence_of(path: Path) -> str:
    """Infer the cadence from the path, falling back to frontmatter."""
    for c in ("daily", "weekly", "monthly"):
        if c in path.parts:
            return c
    return "daily"


def publish_target(path: Path, cadence: str) -> Path:
    """Return the vault path a draft should be published to."""
    fm, _ = parse_frontmatter(path.read_text(encoding="utf-8"))
    date_str = fm.get("date") or path.stem

    if cadence == "weekly":
        # Weekly files are named YYYY-WXX.md.
        m = re.match(r"(\d{4})-W(\d{2})", date_str) or re.match(r"(\d{4})-W(\d{2})", path.stem)
        if m:
            year, week = m.group(1), m.group(2)
            return PUBLISH_ROOT / "weekly" / year / f"{year}-W{week}_weekly.md"
        return PUBLISH_ROOT / "weekly" / date_str[:4] / f"{date_str}_weekly.md"

    if cadence == "monthly":
        month = date_str[:7]
        return PUBLISH_ROOT / "monthly" / date_str[:4] / f"{month}_monthly.md"

    # Daily: YYYY/MM/YYYY-MM-DD_daily.md
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", date_str)
    if not m:
        raise PromoteError(f"Cannot parse a date from '{date_str}'")
    year, month, day = m.groups()
    return PUBLISH_ROOT / "daily" / year / month / f"{date_str}_daily.md"


def build_published_note(path: Path, cadence: str) -> tuple[str, Path]:
    """Build the published note text and its target path."""
    raw = path.read_text(encoding="utf-8")
    fm, body = parse_frontmatter(raw)
    target = publish_target(path, cadence)

    # Build the published frontmatter from the draft's, adding provenance.
    published = dict(fm)
    published["status"] = "published"
    published["published"] = date.today().isoformat()
    published["published_from"] = str(path)
    published["updated"] = date.today().isoformat()
    published.setdefault("domain", "scrolls")
    published.setdefault("stage", "essay")
    published["tags"] = "  - loom\n  - writing\n  - published"

    lines = ["---"]
    for key, val in published.items():
        if isinstance(val, list):
            lines.append(f"{key}:")
            for item in val:
                lines.append(f"  - {item}")
        else:
            lines.append(f"{key}: {val}")
    lines.append("---")
    lines.append("")
    lines.append(body.strip())
    lines.append("")
    lines.append("## Related")
    lines.append("")
    lines.append("- [[The Loom]] — the system that produced this work")
    lines.append("- [[00_Loom Hub]] — the index of published Loom works")
    lines.append("")
    lines.append("*Domain: [[00_Scrolls Hub]]*")

    return "\n".join(lines), target


def main() -> int:
    parser = argparse.ArgumentParser(description="Promote Loom drafts to the published vault folder.")
    parser.add_argument("--draft", action="append", default=[], metavar="NAME",
                        help="Draft file name or date to publish (repeatable).")
    parser.add_argument("--list", action="store_true", help="List unpublished drafts and exit.")
    parser.add_argument("--dry-run", action="store_true", help="Show what would happen; write nothing.")
    parser.add_argument("--all", action="store_true", help="Publish every unpublished draft.")
    args = parser.parse_args()

    drafts = find_drafts()
    if not drafts:
        print(f"No drafts found under {DRAFTS_DIR}", file=sys.stderr)
        return 0

    # Determine which drafts are already published.
    published_exists = lambda p: p.exists()

    if args.list:
        print("Unpublished drafts:\n")
        count = 0
        for d in drafts:
            cadence = cadence_of(d)
            try:
                target = publish_target(d, cadence)
            except PromoteError:
                target = None
            if target and not published_exists(target):
                count += 1
                print(f"  {d.name:<28} -> {target.relative_to(VAULT_ROOT)}")
        print(f"\n{count} unpublished of {len(drafts)} total.")
        return 0

    if args.all:
        targets = [d for d in drafts
                   if (lambda t: t and not published_exists(t))(publish_target(d, cadence_of(d)))]
    elif args.draft:
        targets = []
        for name in args.draft:
            match = [d for d in drafts if d.stem == name or d.name.startswith(name)]
            if not match:
                print(f"No draft matching '{name}'", file=sys.stderr)
                return 1
            targets.append(match[0])
    else:
        parser.error("One of --draft, --all, or --list is required.")
        return 1

    if not targets:
        print("Nothing to publish.")
        return 0

    written = 0
    for d in targets:
        cadence = cadence_of(d)
        try:
            note, target = build_published_note(d, cadence)
        except PromoteError as e:
            print(f"[skip] {d.name}: {e}", file=sys.stderr)
            continue

        if args.dry_run:
            print(f"[dry-run] {d.name} -> {target}")
            print("---")
            print(note[:400] + ("..." if len(note) > 400 else ""))
            print("===")
            continue

        if target.exists():
            print(f"[skip] already published: {target.name}", file=sys.stderr)
            continue

        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(note, encoding="utf-8")
        print(f"[published] {d.name} -> {target}")
        written += 1

    if not args.dry_run:
        print(f"\nPublished {written} work(s) to {PUBLISH_ROOT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
