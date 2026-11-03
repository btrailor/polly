#!/usr/bin/env python3
"""
The Loom — Story Tracker.

Reads a story project directory (characters/, settings/, outline/, scenes/,
research/, craft/) and assembles the current story state as context for a
writing session. Outputs a structured markdown summary that the
scene-dispatcher can consume, or that a human can read to see where the
story stands.

Usage:
    python3 story-tracker.py --project the-underlight
    python3 story-tracker.py --project the-underlight --json
    python3 story-tracker.py --project the-underlight --scene 3
    python3 story-tracker.py --dir ~/.openclaw/workspace/projects/the-loom/stories/the-underlight

The tracker is read-only. It never modifies project files. It:
1. Scans all markdown files in the project directory.
2. Extracts character state, setting descriptions, outline beats, and scene list.
3. Identifies the current scene (next pending or specified --scene).
4. Assembles a context block with: characters in play, settings in play,
   arc position, prior scene summaries, and active craft lessons.
5. Outputs this as markdown (or JSON with --json).
"""

import argparse
import json
import re
import sys
from datetime import date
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


def extract_section(text: str, heading: str) -> str:
    """Extract the content under a markdown heading (## or ###) until the next heading.
    Matches heading as a prefix — 'Scene list' matches '## Scene list (partial)'."""
    escaped = re.escape(heading)
    pattern = r'^#{1,3}\s*' + escaped + r'[^\n]*\n(.*?)(?=\n^#{1,3}\s|\Z)'
    m = re.search(pattern, text, re.M | re.S)
    return m.group(1).strip() if m else ""


def parse_character(path: Path) -> dict:
    text = read_md(path)
    name = path.stem.replace("-", " ").title()

    # Try to get name from first heading
    m = re.search(r"^#\s+(.+)$", text, re.M)
    if m:
        name = m.group(1).strip()

    def field(label):
        m = re.search(rf"\*\*{re.escape(label)}\*\*\s*:?\s*(.+)$", text, re.M)
        return m.group(1).strip() if m else ""

    def section(label):
        return extract_section(text, label)

    return {
        "file": str(path),
        "name": name,
        "age": field("Age"),
        "role": field("Role"),
        "want": section("Want") or field("Want"),
        "need": section("Need") or field("Need"),
        "flaw": section("Flaw") or field("Flaw"),
        "voice": section("Voice"),
        "background": section("Background"),
        "arc": section("Arc"),
        "state_tracking": section("State tracking"),
        "relationships": section("Relationships"),
        "raw_text": text,
    }


def parse_setting(path: Path) -> dict:
    text = read_md(path)
    name = path.stem.replace("-", " ").title()
    m = re.search(r"^#\s+(.+)$", text, re.M)
    if m:
        name = m.group(1).strip()

    return {
        "file": str(path),
        "name": name,
        "type": extract_section(text, "Type"),
        "description": extract_section(text, "Description"),
        "atmosphere": extract_section(text, "Atmosphere"),
        "rules": extract_section(text, "Rules"),
        "sensory": extract_section(text, "Sensory palette"),
        "raw_text": text,
    }


def parse_scene(path: Path) -> dict:
    text = read_md(path)
    name = path.stem

    # Extract frontmatter
    frontmatter = {}
    fm_match = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if fm_match:
        for line in fm_match.group(1).splitlines():
            if ":" in line:
                key, val = line.split(":", 1)
                frontmatter[key.strip()] = val.strip().strip('"').strip("'")

    body = re.sub(r"^---\n.*?\n---\n", "", text, flags=re.S).strip()
    word_count = len(re.findall(r"\b\w+\b", body))

    # Extract scene number from filename (NN-slug.md)
    m = re.match(r"^(\d+)-", path.name)
    scene_num = int(m.group(1)) if m else 0

    return {
        "file": str(path),
        "scene_num": scene_num,
        "name": name,
        "title": frontmatter.get("title", name),
        "status": frontmatter.get("status", "draft"),
        "pov": frontmatter.get("pov", ""),
        "setting": frontmatter.get("setting", ""),
        "arc_beat": frontmatter.get("arc_beat", ""),
        "word_count": word_count,
        "body": body,
        "frontmatter": frontmatter,
    }


def parse_outline(path: Path) -> dict:
    text = read_md(path)
    return {
        "file": str(path),
        "premise": extract_section(text, "Premise"),
        "central_question": extract_section(text, "Central question"),
        "act1": extract_section(text, "Act I — Setup"),
        "act2": extract_section(text, "Act II — Confrontation"),
        "act3": extract_section(text, "Act III — Resolution"),
        "thematic_throughline": extract_section(text, "Thematic throughline"),
        "scene_list_raw": extract_section(text, "Scene list"),
        "raw_text": text,
    }


def parse_scene_list_table(outline_text: str) -> list[dict]:
    """Parse the scene list table from outline/arc.md."""
    rows = []
    in_table = False
    for line in outline_text.splitlines():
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


def discover_world_bible_dir(project_dir: Path) -> Optional[Path]:
    """Find the world bible directory for a story project.

    Search order:
    0. A parent directory containing a `world-bible.md` index file
       (e.g. Stories/Underlight/Quarry/ → parent Stories/Underlight/)
    1. A `world-bible/` subdirectory inside the story project
    2. A `world-bible/` symlink inside the story project
    3. A sibling directory containing a `world-bible.md` index file
       (e.g. Stories/Underlight/ alongside Stories/Quarry/)

    Returns the Path if found, None otherwise. Backward-compatible — if no
    world bible is found, story-tracker works exactly as before.
    """
    # 0. Parent directory containing world-bible.md (e.g. Underlight/Quarry → Underlight/)
    parent = project_dir.parent
    if parent.exists() and (parent / "world-bible.md").exists():
        return parent

    # 1. world-bible/ subdirectory inside project
    wb_subdir = project_dir / "world-bible"
    if wb_subdir.is_dir():
        return wb_subdir

    # 2. world-bible/ symlink inside project
    if wb_subdir.is_symlink():
        target = wb_subdir.resolve()
        if target.is_dir():
            return target

    # 3. Sibling directory with world-bible.md index
    if parent.exists():
        for sibling in parent.iterdir():
            if not sibling.is_dir() or sibling == project_dir:
                continue
            if (sibling / "world-bible.md").exists():
                return sibling
            wb = sibling / "world-bible"
            if wb.is_dir():
                return wb

    return None


def parse_world_bible_file(path: Path) -> dict:
    """Parse a single world bible markdown file.

    Extracts frontmatter (especially the `domain:` field) and content.
    """
    text = read_md(path)
    if not text:
        return {"file": str(path), "name": path.stem, "domain": "", "text": "", "summary": ""}

    # Extract frontmatter
    frontmatter = {}
    fm_match = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if fm_match:
        for line in fm_match.group(1).splitlines():
            if ":" in line:
                key, val = line.split(":", 1)
                frontmatter[key.strip()] = val.strip().strip('"').strip("'")

    body = re.sub(r"^---\n.*?\n---\n", "", text, flags=re.S).strip()

    # Extract title from frontmatter or first heading
    name = frontmatter.get("title", path.stem.replace("-", " ").title())
    m = re.search(r"^#\s+(.+)$", body, re.M)
    if m and not frontmatter.get("title"):
        name = m.group(1).strip()

    # Build a short summary: first 200 chars of body, stripped of markdown
    summary = re.sub(r"[#*\[\]()`>|-]", "", body[:300]).strip()
    summary = re.sub(r"\s+", " ", summary)[:200]

    return {
        "file": str(path),
        "name": name,
        "domain": frontmatter.get("domain", ""),
        "text": text,
        "body": body,
        "summary": summary,
    }


def scan_world_bible(project_dir: Path) -> list[dict]:
    """Scan for and parse all world bible markdown files.

    Looks for a world bible directory (see discover_world_bible_dir), then
    recursively reads all .md files, extracting domain tags from frontmatter.

    Returns a list of {file, name, domain, text, body, summary} entries.
    Returns empty list if no world bible is found (backward-compatible).
    """
    wb_dir = discover_world_bible_dir(project_dir)
    if not wb_dir:
        return []

    entries = []
    for p in sorted(wb_dir.rglob("*.md")):
        # Skip README, templates, and index files
        if p.name == "README.md":
            continue
        if "template" in p.name.lower():
            continue
        if p.name == "world-bible.md":
            continue
        # Skip files inside the project directory — they are already
        # indexed separately as scenes, characters, settings, and outline.
        if p.resolve().is_relative_to(project_dir.resolve()):
            continue
        # Scene drafts are never world bible material.
        if "/scenes/" in str(p) or "\\scenes\\" in str(p):
            continue
        entries.append(parse_world_bible_file(p))

    return entries


def scan_project(project_dir: Path) -> dict:
    """Read all project files and assemble the story state."""
    chars_dir = project_dir / "characters"
    settings_dir = project_dir / "settings"
    outline_dir = project_dir / "outline"
    scenes_dir = project_dir / "scenes"
    craft_dir = project_dir / "craft"
    research_dir = project_dir / "research"

    # Characters
    characters = []
    if chars_dir.exists():
        for p in sorted(chars_dir.glob("*.md")):
            if p.name == "README.md":
                continue
            characters.append(parse_character(p))

    # Settings
    settings = []
    if settings_dir.exists():
        for p in sorted(settings_dir.glob("*.md")):
            if p.name == "README.md":
                continue
            settings.append(parse_setting(p))

    # Outline
    outline = None
    arc_path = outline_dir / "arc.md"
    if arc_path.exists():
        outline = parse_outline(arc_path)
        outline["scene_table"] = parse_scene_list_table(outline.get("scene_list_raw", ""))
    else:
        outline = {"scene_table": []}

    # Scenes
    scenes = []
    if scenes_dir.exists():
        for p in sorted(scenes_dir.glob("*.md")):
            if p.name == "README.md" or p.name.startswith("."):
                continue
            scenes.append(parse_scene(p))

    # Craft lessons
    craft_text = ""
    craft_path = craft_dir / "lessons-applied.md"
    if craft_path.exists():
        craft_text = read_md(craft_path)

    # Research
    research = []
    if research_dir.exists():
        for p in sorted(research_dir.glob("*.md")):
            if p.name == "README.md":
                continue
            research.append({"file": str(p), "name": p.stem, "text": read_md(p)[:2000]})

    # World bible (backward-compatible — empty list if not found)
    world_bible = scan_world_bible(project_dir)

    return {
        "project_dir": str(project_dir),
        "title": outline.get("raw_text", "") and re.search(r"^#\s+(.+)$", read_md(arc_path), re.M).group(1) if arc_path.exists() else project_dir.name,
        "characters": characters,
        "settings": settings,
        "outline": outline,
        "scenes": scenes,
        "craft": craft_text,
        "research": research,
        "world_bible": world_bible,
    }


def find_current_scene(story_state: dict, target_scene: Optional[int] = None) -> dict:
    """Identify the current scene to write or continue."""
    scene_table = story_state.get("outline", {}).get("scene_table", [])
    existing_scenes = {s["scene_num"]: s for s in story_state.get("scenes", [])}

    if target_scene is not None:
        # Find the target scene in the outline
        for row in scene_table:
            try:
                if int(row["num"]) == target_scene:
                    return {
                        "scene_num": target_scene,
                        "title": row["title"],
                        "pov": row["pov"],
                        "setting": row["setting"],
                        "arc_beat": row["arc_beat"],
                        "status": row["status"],
                        "exists": target_scene in existing_scenes,
                    }
            except (ValueError, KeyError):
                continue
        # Target not in outline — create a synthetic entry
        return {
            "scene_num": target_scene,
            "title": f"Scene {target_scene}",
            "pov": "",
            "setting": "",
            "arc_beat": "",
            "status": "pending",
            "exists": target_scene in existing_scenes,
        }

    # Find next pending scene
    for row in scene_table:
        if row["status"].lower() in ("pending", "todo", ""):
            try:
                num = int(row["num"])
            except ValueError:
                continue
            return {
                "scene_num": num,
                "title": row["title"],
                "pov": row["pov"],
                "setting": row["setting"],
                "arc_beat": row["arc_beat"],
                "status": row["status"],
                "exists": num in existing_scenes,
            }

    # No pending scenes — find next after last existing
    if existing_scenes:
        next_num = max(existing_scenes.keys()) + 1
        return {
            "scene_num": next_num,
            "title": f"Scene {next_num}",
            "pov": "",
            "setting": "",
            "arc_beat": "",
            "status": "pending",
            "exists": False,
        }

    return {
        "scene_num": 1,
        "title": "Scene 1",
        "pov": "",
        "setting": "",
        "arc_beat": "",
        "status": "pending",
        "exists": False,
    }


def build_context(story_state: dict, current_scene: dict) -> str:
    """Build the markdown context block for a writing session."""
    lines = []
    lines.append(f"# Story Context — {story_state['title']}")
    lines.append(f"Generated: {date.today().isoformat()}")
    lines.append("")

    # Premise and arc
    outline = story_state.get("outline", {})
    if outline.get("premise"):
        lines.append("## Premise")
        lines.append(outline["premise"])
        lines.append("")
    if outline.get("central_question"):
        lines.append("## Central question")
        lines.append(outline["central_question"])
        lines.append("")
    if outline.get("thematic_throughline"):
        lines.append("## Thematic throughline")
        lines.append(outline["thematic_throughline"])
        lines.append("")

    # Current scene
    lines.append(f"## Current scene: #{current_scene['scene_num']} — {current_scene['title']}")
    lines.append(f"- **POV**: {current_scene['pov'] or '(unspecified)'}")
    lines.append(f"- **Setting**: {current_scene['setting'] or '(unspecified)'}")
    lines.append(f"- **Arc beat**: {current_scene['arc_beat'] or '(unspecified)'}")
    lines.append(f"- **Status**: {current_scene['status']}")
    lines.append(f"- **Already drafted**: {'yes' if current_scene['exists'] else 'no'}")
    lines.append("")

    # Characters in play
    lines.append("## Characters")
    for c in story_state["characters"]:
        lines.append(f"### {c['name']}")
        if c["role"]:
            lines.append(f"- **Role**: {c['role']}")
        if c["want"]:
            lines.append(f"- **Want**: {c['want']}")
        if c["need"]:
            lines.append(f"- **Need**: {c['need']}")
        if c["flaw"]:
            lines.append(f"- **Flaw**: {c['flaw']}")
        if c["voice"]:
            lines.append(f"- **Voice**: {c['voice']}")
        if c["state_tracking"]:
            lines.append(f"- **Current state**:")
            for sl in c["state_tracking"].splitlines():
                if sl.strip():
                    lines.append(f"  {sl.strip()}")
        if c["relationships"]:
            lines.append(f"- **Relationships**:")
            for sl in c["relationships"].splitlines():
                if sl.strip():
                    lines.append(f"  {sl.strip()}")
        lines.append("")

    # Settings in play
    lines.append("## Settings")
    for s in story_state["settings"]:
        lines.append(f"### {s['name']}")
        if s["atmosphere"]:
            lines.append(f"- **Atmosphere**: {s['atmosphere']}")
        if s["description"]:
            lines.append(f"- **Description**: {s['description'][:300]}")
        if s["sensory"]:
            lines.append(f"- **Sensory palette**: {s['sensory'][:300]}")
        lines.append("")

    # Character Arc Map (from outline/characters.md if present)
    arc_map_path = Path(story_state.get("project_dir", "")) / "outline" / "characters.md"
    if arc_map_path.exists():
        arc_map_text = read_md(arc_map_path)
        # Split into top-level (##) sections and include Arc intersections + state progression
        # We split on ## (not ###) so sub-sections under Arc intersections are preserved.
        sections = re.split(r'(?=^## )', arc_map_text, flags=re.M)
        arc_int_body = ""
        state_prog_body = ""
        for sec in sections:
            if sec.startswith('## Arc intersections'):
                arc_int_body = sec.strip()
            elif sec.startswith('## Character state progression'):
                state_prog_body = sec.strip()
        if arc_int_body or state_prog_body:
            lines.append("## Character Arc Map")
            if arc_int_body:
                lines.append(arc_int_body)
                lines.append("")
            if state_prog_body:
                lines.append(state_prog_body)
                lines.append("")

    # World Bible — compact summary of available domains
    world_bible = story_state.get("world_bible", [])
    if world_bible:
        lines.append("## World Bible")
        lines.append(f"({len(world_bible)} entries across {len(set(e['domain'] for e in world_bible if e['domain']))} domains)")
        lines.append("")
        # Group by domain
        by_domain = {}
        for e in world_bible:
            d = e.get("domain", "(uncategorised)")
            by_domain.setdefault(d, []).append(e)
        for domain in sorted(by_domain.keys()):
            entries = by_domain[domain]
            lines.append(f"### {domain.title()} ({len(entries)} files)")
            for e in entries:
                summary = e.get("summary", "")[:200]
                lines.append(f"- **{e['name']}** — {summary}")
            lines.append("")

    # Prior scenes — full text for recent, compressed summary for distant
    existing = [s for s in story_state["scenes"] if s["scene_num"] < current_scene["scene_num"]]
    if existing:
        lines.append("## Prior scenes")
        full_count = 2  # Number of most recent scenes to include in full
        for s in sorted(existing, key=lambda x: x["scene_num"]):
            is_recent = s["scene_num"] >= current_scene["scene_num"] - full_count
            if is_recent:
                # Full scene text for recent scenes (voice and style continuity)
                lines.append(f"### Scene {s['scene_num']} — {s['title']} ({s['word_count']} words, {s['status']}) [FULL]")
                lines.append(s["body"])
                lines.append("")
            else:
                # Compressed summary for distant scenes: metadata + first + last paragraph
                lines.append(f"### Scene {s['scene_num']} — {s['title']} ({s['word_count']} words, {s['status']}) [SUMMARY]")
                lines.append(f"- **POV**: {s['pov']}")
                lines.append(f"- **Setting**: {s['setting']}")
                lines.append(f"- **Arc beat**: {s['arc_beat']}")
                # First paragraph (opening image/voice)
                paragraphs = [p.strip() for p in s["body"].split("\n\n") if p.strip()]
                if paragraphs:
                    lines.append(f"- **Opens**: {paragraphs[0][:300]}")
                # Last paragraph (closing image/turn)
                if len(paragraphs) > 1:
                    lines.append(f"- **Ends**: {paragraphs[-1][:300]}")
                lines.append("")

        # Opening inventory — explicit list of prior openings to avoid repeating
        lines.append("## Prior scene openings — DO NOT repeat these techniques or phrasings")
        for s in sorted(existing, key=lambda x: x["scene_num"]):
            paragraphs = [p.strip() for p in s["body"].split("\n\n") if p.strip()]
            if paragraphs:
                opening_line = paragraphs[0][:200]
                pov = s.get("pov", "?")
                lines.append(f"- Scene {s['scene_num']} ({pov}): {opening_line}")
        lines.append("")

    # Craft lessons
    if story_state.get("craft"):
        lines.append("## Active craft lessons")
        lines.append(story_state["craft"][:1500])
        lines.append("")

    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Read story project state and output context for a writing session.")
    parser.add_argument("--project", help="Project slug (directory name in stories/)")
    parser.add_argument("--dir", help="Direct path to project directory (bypasses vault config)")
    parser.add_argument("--scene", type=int, default=None, help="Target scene number (default: next pending)")
    parser.add_argument("--json", action="store_true", help="Output as JSON instead of markdown")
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

    story_state = scan_project(project_dir)
    current_scene = find_current_scene(story_state, args.scene)
    context = build_context(story_state, current_scene)

    if args.json:
        output = {
            "project": story_state,
            "current_scene": current_scene,
            "context": context,
        }
        print(json.dumps(output, indent=2, ensure_ascii=False))
    else:
        print(context)


if __name__ == "__main__":
    main()