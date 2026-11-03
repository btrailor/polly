#!/Library/Frameworks/Python.framework/Versions/3.11/bin/python3
"""
The Loom — World Bible Index / Population Report.

Reports how populated a project's world bible is, per domain, and can refresh the
`world-bible.md` index. This is the read/verify workflow of the story-idea
pipeline: the conductor uses it to decide which domain to build next, or whether
the world bible is ready for scene drafting.

Usage:
    python3 world-bible-index.py --project quarry
    python3 world-bible-index.py --project quarry --json
    python3 world-bible-index.py --project quarry --write
    python3 world-bible-index.py --project quarry --min-words 200 --json

Exit codes: 0 success · 1 error
"""

import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path
from typing import Optional

from loom_config import find_project as _find_project, check_vault_mount

# Canonical 11 worldbuilding domains (mirrors worldbuild.py DOMAIN_DIRS and
# templates/world-domains/). Keep the three in sync.
DOMAIN_DIRS = [
    "genre", "geography", "societies", "culture", "history",
    "myth", "religion", "magic", "technology", "collapse", "tropes",
]

CHARACTERS_DIR = "characters"
INDEX_FILENAME = "world-bible.md"
DEFAULT_MIN_WORDS = 200


def log(msg: str):
    print(msg, file=sys.stderr)


def word_count(text: str) -> int:
    """Count words in a markdown body, ignoring frontmatter."""
    body = text
    if text.startswith("---"):
        end = text.find("---", 3)
        if end > 0:
            body = text[end + 3:]
    return len(re.findall(r"\b\w+\b", body))


def has_frontmatter(text: str) -> bool:
    return text.startswith("---") and text.find("---", 3) > 0


def discover_world_bible_dir(project_dir: Path, explicit: Optional[str] = None) -> Optional[Path]:
    """Find the world bible directory for a story project.

    Search order mirrors worldbuild.py:
      1. explicit path
      2. a parent directory containing a world-bible.md index
      3. a world-bible/ subdirectory inside the project
      4. a world-bible/ symlink inside the project
      5. a sibling directory containing a world-bible.md index
    """
    if explicit:
        p = Path(explicit).expanduser()
        if p.is_dir():
            return p
        log(f"[warning] --world-bible-dir {p} does not exist")
        return None

    parent = project_dir.parent
    if parent.exists() and (parent / INDEX_FILENAME).exists():
        return parent

    sub = project_dir / "world-bible"
    if sub.is_dir():
        return sub
    if sub.is_symlink() and sub.resolve().is_dir():
        return sub.resolve()

    if parent.exists():
        for sibling in parent.iterdir():
            if not sibling.is_dir() or sibling == project_dir:
                continue
            if (sibling / INDEX_FILENAME).exists():
                return sibling
            wb = sibling / "world-bible"
            if wb.is_dir():
                return wb
    return None


def scan_world_bible(wb_dir: Path, min_words: int) -> dict:
    """Scan a world bible directory and report per-domain population."""
    report: dict = {
        "world_bible_dir": str(wb_dir),
        "min_words": min_words,
        "domains": {},
        "total_files": 0,
        "populated_files": 0,
        "stub_files": 0,
        "wikilinks": 0,
        "complete": False,
    }

    all_populated: list[dict] = []
    all_stubs: list[str] = []

    for domain in DOMAIN_DIRS:
        d = wb_dir / domain
        entry = {
            "domain": domain,
            "exists": d.is_dir(),
            "file_count": 0,
            "populated": 0,
            "stubs": 0,
            "files": [],
        }
        if d.is_dir():
            for f in sorted(d.glob("*.md")):
                if f.name == "README.md" or "template" in f.name.lower():
                    continue
                entry["file_count"] += 1
                report["total_files"] += 1
                try:
                    text = f.read_text(encoding="utf-8", errors="replace")
                except OSError:
                    continue
                wc = word_count(text)
                fm_ok = has_frontmatter(text)
                rel = f"{domain}/{f.name}"
                if wc >= min_words and fm_ok:
                    entry["populated"] += 1
                    report["populated_files"] += 1
                    entry["files"].append({"file": rel, "words": wc, "frontmatter": True})
                    all_populated.append({"file": rel, "words": wc})
                else:
                    entry["stubs"] += 1
                    report["stub_files"] += 1
                    entry["files"].append({"file": rel, "words": wc, "frontmatter": fm_ok})
                    all_stubs.append(rel)
        report["domains"][domain] = entry

    # Characters
    chars_dir = wb_dir / CHARACTERS_DIR
    char_count = 0
    if chars_dir.is_dir():
        char_count = len([f for f in chars_dir.glob("*.md")
                          if f.name != "README.md" and "template" not in f.name.lower()])
    report["character_count"] = char_count

    # Wikilink count across all domain files
    link_count = 0
    for domain in DOMAIN_DIRS:
        d = wb_dir / domain
        if not d.is_dir():
            continue
        for f in d.glob("*.md"):
            try:
                link_count += len(re.findall(r"\[\[[^\]]+\]\]", f.read_text(encoding="utf-8", errors="replace")))
            except OSError:
                continue
    report["wikilinks"] = link_count

    # Complete when every domain has at least one populated file
    report["complete"] = all(
        report["domains"][d]["populated"] >= 1 for d in DOMAIN_DIRS
    )
    report["empty_domains"] = [d for d in DOMAIN_DIRS if report["domains"][d]["populated"] == 0]
    report["populated_file_list"] = all_populated
    report["stub_file_list"] = all_stubs
    return report


def write_index(wb_dir: Path, report: dict, title: str) -> Path:
    """Refresh the world-bible.md index from the current scan."""
    today = date.today().isoformat()
    lines = [
        "---",
        f"title: {title} — World Bible Index",
        "domain: scrolls",
        "stage: project",
        "maturity: seed",
        f"created: {today}",
        f"updated: {today}",
        "status: in-development",
        "---",
        "",
        f"# {title} — World Bible",
        "",
        f"Canonical reference for all world-specific details. Updated {today}.",
        "",
    ]

    for domain in DOMAIN_DIRS:
        entry = report["domains"][domain]
        lines.append(f"## {domain.title()}")
        lines.append("")
        if entry["populated"]:
            for f in entry["files"]:
                if f["words"] >= report["min_words"] and f.get("frontmatter"):
                    stem = Path(f["file"]).stem
                    lines.append(f"- [[{domain}/{stem}|{stem.replace('-', ' ').title()}]]")
        else:
            lines.append(f"_(not yet populated)_")
        lines.append("")

    if report["character_count"]:
        lines.append("## Characters")
        lines.append("")
        for f in sorted((wb_dir / CHARACTERS_DIR).glob("*.md")):
            if f.name == "README.md":
                continue
            lines.append(f"- [[{CHARACTERS_DIR}/{f.stem}|{f.stem.replace('-', ' ').title()}]]")
        lines.append("")

    lines.append("## Coverage")
    lines.append("")
    lines.append("| Domain | Files | Populated | Status |")
    lines.append("|---|---|---|---|")
    for domain in DOMAIN_DIRS:
        e = report["domains"][domain]
        status = "complete" if e["populated"] else "empty"
        lines.append(f"| {domain} | {e['file_count']} | {e['populated']} | {status} |")
    lines.append("")
    lines.append(f"**Complete:** {'yes' if report['complete'] else 'no'} — "
                 f"{sum(1 for d in DOMAIN_DIRS if report['domains'][d]['populated'])}/{len(DOMAIN_DIRS)} "
                 f"domains populated ({report['populated_files']} populated files), "
                 f"{report['wikilinks']} cross-domain wikilinks.")
    lines.append("")

    index_path = wb_dir / INDEX_FILENAME
    index_path.write_text("\n".join(lines), encoding="utf-8")
    return index_path


def main():
    parser = argparse.ArgumentParser(
        description="Report world bible population state for a story project.")
    parser.add_argument("--project", required=True, help="Story project slug (e.g. quarry)")
    parser.add_argument("--world-bible-dir", help="Explicit path to the world bible directory")
    parser.add_argument("--write", action="store_true",
                        help="Refresh the world-bible.md index (default: report only)")
    parser.add_argument("--json", action="store_true", help="Emit a machine-readable report")
    parser.add_argument("--min-words", type=int, default=DEFAULT_MIN_WORDS,
                        help=f"Per-file word threshold for 'populated' (default: {DEFAULT_MIN_WORDS})")
    args = parser.parse_args()

    ok, msg = check_vault_mount()
    if not ok:
        log(f"Warning: {msg}")

    try:
        project_dir = _find_project(args.project)
    except FileNotFoundError as e:
        log(f"Error: {e}")
        return 1

    wb_dir = discover_world_bible_dir(project_dir, args.world_bible_dir)
    if not wb_dir:
        report = {
            "project": args.project,
            "project_path": str(project_dir),
            "world_bible_dir": None,
            "error": "no world bible directory found",
            "complete": False,
        }
        if args.json:
            print(json.dumps(report, indent=2))
        else:
            print(f"No world bible directory found for project '{args.project}'.")
            print(f"Looked in: {project_dir}")
        return 1

    report = scan_world_bible(wb_dir, args.min_words)
    report["project"] = args.project
    report["project_path"] = str(project_dir)
    report["title"] = project_dir.name

    if args.write:
        index_path = write_index(wb_dir, report, project_dir.name)
        report["index_written"] = str(index_path)

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"World bible: {wb_dir}")
        print(f"Project: {args.project} ({project_dir})")
        print()
        print(f"{'Domain':<14} {'Files':>5} {'Populated':>9}  Status")
        print("-" * 40)
        for domain in DOMAIN_DIRS:
            e = report["domains"][domain]
            status = "complete" if e["populated"] else "empty"
            print(f"{domain:<14} {e['file_count']:>5} {e['populated']:>9}  {status}")
        print("-" * 40)
        print(f"Characters: {report['character_count']}")
        print(f"Wikilinks:  {report['wikilinks']}")
        populated_domains = sum(1 for d in DOMAIN_DIRS if report["domains"][d]["populated"])
        print(f"Complete:   {'yes' if report['complete'] else 'no'} "
              f"({populated_domains}/{len(DOMAIN_DIRS)} domains populated, "
              f"{report['populated_files']} populated files)")
        if report["empty_domains"]:
            print(f"Still empty: {', '.join(report['empty_domains'])}")
        if args.write and report.get("index_written"):
            print(f"Index written: {report['index_written']}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
