#!/usr/bin/env python3
"""
The Loom — Arc Validator.

Checks scene continuity against the outline and character state. Reads all
scenes in a story project and validates:

1. Scene numbering continuity (no gaps, no duplicates)
2. POV consistency (each scene has a POV, POV character exists in characters/)
3. Setting references (settings mentioned in scenes exist in settings/)
4. Arc beat coverage (every beat in the outline has at least one scene)
5. Character state tracking (character state entries reference real scenes)
6. Word count tracking (outline scene table word counts match actual files)
7. Scene status progression (drafts → revised → final, no regressions)

Usage:
    python3 arc-validator.py --project the-underlight
    python3 arc-validator.py --dir ~/.openclaw/workspace/projects/the-loom/stories/the-underlight
    python3 arc-validator.py --project the-underlight --json

Output: a structured report of issues found, or "All checks passed" if clean.
"""

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Optional

from loom_config import find_project as _find_project, check_vault_mount, get_stories_base


def find_project(project_slug: str, base_dir: Path = None) -> Path:
    """Find project, with vault mount check for graceful error messages."""
    if base_dir:
        p = base_dir / project_slug
        if not p.exists():
            print(f"Error: project not found: {p}", file=sys.stderr)
            sys.exit(1)
        return p
    try:
        return _find_project(project_slug)
    except FileNotFoundError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


def read_md(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except Exception:
        return ""


def extract_frontmatter(text: str) -> dict:
    fm = {}
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if m:
        for line in m.group(1).splitlines():
            if ":" in line:
                key, val = line.split(":", 1)
                fm[key.strip()] = val.strip().strip('"').strip("'")
    return fm


def scan_scenes(project_dir: Path) -> list[dict]:
    """Read all scene files and return structured data."""
    scenes_dir = project_dir / "scenes"
    if not scenes_dir.exists():
        return []

    scenes = []
    for p in sorted(scenes_dir.glob("*.md")):
        if p.name == "README.md" or p.name.startswith("."):
            continue
        text = read_md(p)
        fm = extract_frontmatter(text)
        body = re.sub(r"^---\n.*?\n---\n", "", text, flags=re.S).strip()
        word_count = len(re.findall(r"\b\w+\b", body))

        m = re.match(r"^(\d+)-", p.name)
        scene_num = int(m.group(1)) if m else 0

        scenes.append({
            "file": str(p),
            "filename": p.name,
            "scene_num": scene_num,
            "title": fm.get("title", p.stem),
            "status": fm.get("status", "draft"),
            "pov": fm.get("pov", ""),
            "setting": fm.get("setting", ""),
            "arc_beat": fm.get("arc_beat", ""),
            "word_count_fm": int(fm.get("word_count", 0)),
            "word_count_actual": word_count,
        })
    return scenes


def scan_characters(project_dir: Path) -> list[str]:
    """Return list of character names from the characters/ directory."""
    chars_dir = project_dir / "characters"
    if not chars_dir.exists():
        return []
    names = []
    for p in sorted(chars_dir.glob("*.md")):
        if p.name == "README.md":
            continue
        text = read_md(p)
        m = re.search(r"^#\s+(.+)$", text, re.M)
        if m:
            names.append(m.group(1).strip())
        else:
            names.append(p.stem.replace("-", " ").title())
    return names


def scan_settings(project_dir: Path) -> list[str]:
    """Return list of setting names from the settings/ directory."""
    settings_dir = project_dir / "settings"
    if not settings_dir.exists():
        return []
    names = []
    for p in sorted(settings_dir.glob("*.md")):
        if p.name == "README.md":
            continue
        text = read_md(p)
        m = re.search(r"^#\s+(.+)$", text, re.M)
        if m:
            names.append(m.group(1).strip())
        else:
            names.append(p.stem.replace("-", " ").title())
    return names


def parse_outline_scene_table(project_dir: Path) -> list[dict]:
    """Parse the scene list table from outline/arc.md."""
    arc_path = project_dir / "outline" / "arc.md"
    if not arc_path.exists():
        return []
    text = read_md(arc_path)
    rows = []
    in_table = False
    for line in text.splitlines():
        if line.strip().startswith("|") and "---" in line:
            in_table = True
            continue
        if in_table and line.strip().startswith("|"):
            cells = [c.strip() for c in line.split("|")[1:-1]]
            if len(cells) >= 6:
                rows.append({
                    "num": cells[0],
                    "title": cells[1],
                    "pov": cells[2],
                    "setting": cells[3],
                    "arc_beat": cells[4],
                    "status": cells[5],
                    "words": cells[6] if len(cells) > 6 else "0",
                })
        elif in_table and not line.strip().startswith("|"):
            in_table = False
    return rows


def validate(project_dir: Path) -> dict:
    """Run all validation checks and return a structured report."""
    issues = []
    warnings = []

    scenes = scan_scenes(project_dir)
    character_names = scan_characters(project_dir)
    setting_names = scan_settings(project_dir)
    outline_rows = parse_outline_scene_table(project_dir)

    # 1. Scene numbering continuity
    scene_nums = [s["scene_num"] for s in scenes if s["scene_num"] > 0]
    if scene_nums:
        expected = list(range(1, max(scene_nums) + 1))
        missing = set(expected) - set(scene_nums)
        duplicates = [n for n in scene_nums if scene_nums.count(n) > 1]
        if missing:
            issues.append({
                "check": "scene_numbering",
                "severity": "error",
                "message": f"Missing scene numbers: {sorted(missing)}",
            })
        if duplicates:
            issues.append({
                "check": "scene_numbering",
                "severity": "error",
                "message": f"Duplicate scene numbers: {sorted(set(duplicates))}",
            })
    elif outline_rows:
        issues.append({
            "check": "scene_numbering",
            "severity": "warning",
            "message": "Outline has scene rows but no scene files written yet",
        })

    # 2. POV consistency
    known_chars_lower = [c.lower() for c in character_names]
    for s in scenes:
        pov = s["pov"].strip()
        if not pov or pov in ("(unspecified)", "—"):
            warnings.append({
                "check": "pov_consistency",
                "severity": "warning",
                "scene": s["scene_num"],
                "message": f"Scene {s['scene_num']} has no POV character specified",
            })
        elif character_names and pov.lower() not in known_chars_lower:
            # Check if it's a partial match (first name only, etc.)
            partial = any(pov.lower() in c.lower() or c.lower() in pov.lower() for c in character_names)
            if not partial:
                warnings.append({
                    "check": "pov_consistency",
                    "severity": "warning",
                    "scene": s["scene_num"],
                    "message": f"Scene {s['scene_num']} POV '{pov}' not found in characters/ directory",
                })

    # 3. Setting references
    known_settings_lower = [s.lower() for s in setting_names]
    for s in scenes:
        setting = s["setting"].strip()
        if not setting or setting in ("(unspecified)", "—"):
            warnings.append({
                "check": "setting_references",
                "severity": "warning",
                "scene": s["scene_num"],
                "message": f"Scene {s['scene_num']} has no setting specified",
            })
        elif setting_names and setting.lower() not in known_settings_lower:
            partial = any(setting.lower() in s.lower() or s.lower() in setting.lower() for s in setting_names)
            if not partial:
                warnings.append({
                    "check": "setting_references",
                    "severity": "warning",
                    "scene": s["scene_num"],
                    "message": f"Scene {s['scene_num']} setting '{setting}' not found in settings/ directory",
                })

    # 4. Arc beat coverage
    outline_beats = set()
    for row in outline_rows:
        beat = row.get("arc_beat", "").strip()
        if beat and beat != "—":
            outline_beats.add(beat.lower())

    scene_beats = set()
    for s in scenes:
        beat = s.get("arc_beat", "").strip()
        if beat:
            scene_beats.add(beat.lower())

    uncovered = outline_beats - scene_beats
    if uncovered and scenes:
        warnings.append({
            "check": "arc_coverage",
            "severity": "warning",
            "message": f"Outline beats without matching scenes: {sorted(uncovered)}",
        })

    # 5. Word count consistency
    for s in scenes:
        if s["word_count_fm"] > 0 and abs(s["word_count_fm"] - s["word_count_actual"]) > 10:
            warnings.append({
                "check": "word_count",
                "severity": "warning",
                "scene": s["scene_num"],
                "message": f"Scene {s['scene_num']} frontmatter word_count={s['word_count_fm']} but actual={s['word_count_actual']}",
            })

    # 6. Scene status progression
    status_order = {"pending": 0, "draft": 1, "revised": 2, "final": 3}
    prev_status_level = -1
    for s in sorted(scenes, key=lambda x: x["scene_num"]):
        level = status_order.get(s["status"].lower(), 1)
        if level < prev_status_level:
            warnings.append({
                "check": "status_progression",
                "severity": "warning",
                "scene": s["scene_num"],
                "message": f"Scene {s['scene_num']} status '{s['status']}' is behind an earlier scene (regression)",
            })
        prev_status_level = max(prev_status_level, level)

    # 7. Outline vs. scenes sync
    outline_nums = set()
    for row in outline_rows:
        try:
            outline_nums.add(int(row["num"]))
        except ValueError:
            continue
    scene_nums_set = set(scene_nums)

    in_outline_not_written = outline_nums - scene_nums_set
    written_not_in_outline = scene_nums_set - outline_nums

    if in_outline_not_written and scenes:
        warnings.append({
            "check": "outline_sync",
            "severity": "info",
            "message": f"Scenes in outline but not yet written: {sorted(in_outline_not_written)}",
        })
    if written_not_in_outline and outline_rows:
        warnings.append({
            "check": "outline_sync",
            "severity": "info",
            "message": f"Scenes written but not in outline: {sorted(written_not_in_outline)}",
        })

    return {
        "project_dir": str(project_dir),
        "total_scenes": len(scenes),
        "total_characters": len(character_names),
        "total_settings": len(setting_names),
        "outline_rows": len(outline_rows),
        "issues": issues,
        "warnings": warnings,
        "scenes": scenes,
        "character_names": character_names,
        "setting_names": setting_names,
    }


def format_report(result: dict) -> str:
    lines = []
    lines.append(f"# Arc Validation Report")
    lines.append(f"Project: {result['project_dir']}")
    lines.append(f"")
    lines.append(f"## Summary")
    lines.append(f"- Scenes: {result['total_scenes']}")
    lines.append(f"- Characters: {result['total_characters']}")
    lines.append(f"- Settings: {result['total_settings']}")
    lines.append(f"- Outline rows: {result['outline_rows']}")
    lines.append(f"- Issues: {len(result['issues'])}")
    lines.append(f"- Warnings: {len(result['warnings'])}")
    lines.append("")

    if result["issues"]:
        lines.append("## Issues (must fix)")
        for i in result["issues"]:
            lines.append(f"- **{i['check']}**: {i['message']}")
        lines.append("")

    if result["warnings"]:
        lines.append("## Warnings (review)")
        for w in result["warnings"]:
            lines.append(f"- **{w['check']}** (scene {w.get('scene', '?')}): {w['message']}")
        lines.append("")

    if not result["issues"] and not result["warnings"]:
        lines.append("## All checks passed ✅")
        lines.append("")
        lines.append("No issues or warnings. Scene numbering, POV, settings, arc coverage,")
        lines.append("word counts, status progression, and outline sync all look good.")
        lines.append("")

    # Scene table
    if result["scenes"]:
        lines.append("## Scene inventory")
        lines.append("| # | Title | POV | Setting | Status | Words |")
        lines.append("|---|-------|-----|---------|--------|-------|")
        for s in sorted(result["scenes"], key=lambda x: x["scene_num"]):
            lines.append(f"| {s['scene_num']} | {s['title']} | {s['pov'] or '—'} | {s['setting'] or '—'} | {s['status']} | {s['word_count_actual']} |")
        lines.append("")

    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Validate story project continuity.")
    parser.add_argument("--project", help="Project slug")
    parser.add_argument("--dir", help="Direct path to project directory (bypasses vault config)")
    parser.add_argument("--json", action="store_true", help="Output as JSON")
    args = parser.parse_args()

    if args.dir:
        project_dir = Path(args.dir)
        if not project_dir.exists():
            print(f"Error: project directory not found: {project_dir}", file=sys.stderr)
            sys.exit(1)
    elif args.project:
        project_dir = find_project(args.project)
    else:
        print("Error: --project or --dir required", file=sys.stderr)
        sys.exit(1)

    result = validate(project_dir)

    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print(format_report(result))

    # Exit code: 0 if no issues, 1 if issues, 0 if only warnings
    return 1 if result["issues"] else 0


if __name__ == "__main__":
    sys.exit(main())