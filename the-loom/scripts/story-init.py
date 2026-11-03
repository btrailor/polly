#!/Library/Frameworks/Python.framework/Versions/3.11/bin/python3
"""
The Loom — Story Project Scaffolder.

Creates the directory structure and template files for a new story project
(novel, novella, linked story collection). The structure is legible to both
human and agent: markdown files that either can read and edit.

Usage:
    python3 story-init.py --title "The Underlight" --form novel
    python3 story-init.py --title "Fragments of a City" --form novella --dir ~/.openclaw/workspace/projects/the-loom/stories/fragments-of-a-city
    python3 story-init.py --title "X" --slug x --from-idea x/idea/idea.json --world-bible --if-exists reuse
"""
import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path

from loom_config import get_stories_base, check_vault_mount, WORKSPACE_STORIES

# Canonical 11 worldbuilding domains per templates/worldbuilding-framework.md
DOMAIN_DIRS = [
    "genre", "geography", "societies", "culture", "history",
    "myth", "religion", "magic", "technology", "collapse", "tropes",
]


def slugify(title: str) -> str:
    s = title.lower().strip()
    s = re.sub(r"[^\w\s-]", "", s)
    s = re.sub(r"[\s_]+", "-", s)
    s = re.sub(r"-+", "-", s).strip("-")
    return s or "untitled"


def build_project_manifest(project_dir: Path, title: str, slug: str, form: str, premise: str = "") -> None:
    manifest_path = project_dir / "project.json"
    today = date.today().isoformat()
    manifest = {
        "title": title,
        "slug": slug,
        "form": form,
        "created": today,
        "premise": premise,
        "world_bible_dir": "world-bible",
    }
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


def build_world_bible_index(wb_dir: Path, title: str) -> None:
    today = date.today().isoformat()
    lines = [
        f"# World Bible — {title}",
        "",
        f"Generated: {today}",
        "",
        "## Overview",
        "",
        "This world bible is organised into eleven domains.",
        "",
        "## Domains",
        "",
    ]
    for d in DOMAIN_DIRS:
        lines.append(f"### {d.title()}")
        lines.append(f"- `[[{d}/]]`")
        lines.append("")
    lines.append("## Characters")
    lines.append("- `[[characters/]]`")
    lines.append("")
    lines.append("## Cross-domain links")
    lines.append("Use Obsidian-style wikilinks: `[[domain/file-slug|Display Name]]`.")
    lines.append("")
    index = wb_dir / "world-bible.md"
    index.write_text("\n".join(lines), encoding="utf-8")


PROJECT_TEMPLATE = {
    "README.md": '''# {title}

> {form} project — created {today}

## Structure

```
characters/     — one .md per character (name, background, voice, arc)
settings/       — one .md per setting (location, atmosphere, rules)
outline/        — arc outline, chapter plan, scene list
scenes/         — drafted scenes: NN-slug.md (NN = scene number)
research/       — corpus research, Loom passages, notes
craft/          — craft lessons applied, revision notes
world-bible/    — generated world bible content (when --world-bible used)
idea/           — captured premise brief (when --from-idea used)
```

## How to use

1. Edit files in `characters/` and `settings/` to define your world.
2. Edit `outline/arc.md` to plan the story's structure.
3. Run `story-tracker.py --project {slug}` to see current story state.
4. Run `worldbuild.py --project {slug} --domain <domain>` to populate world bible domains.
5. Run `scene-dispatcher.py --project {slug} --scene N` to draft a scene.
6. Run `arc-validator.py --project {slug}` to check continuity.
7. Human edits any file → agent picks up updated context immediately.

## Loom integration

- **story-tracker.py** reads this directory and outputs context for generation.
- **worldbuild.py** generates world bible content one domain at a time.
- **scene-dispatcher.py** assembles context + Loom corpus search + creative-prose pack patterns → writes scenes.
- **arc-validator.py** checks scene continuity against outline and character state.
''',

    "characters/.gitkeep": '',

    "characters/README.md": '''# Characters

One markdown file per character. Filename: `character-name.md`.

## Template

```markdown
# Character Name

## Identity
- **Name**:
- **Age**:
- **Role**: (protagonist, antagonist, supporting, etc.)
- **First appears**: scene N

## Background
(2-3 paragraphs of history, formative experiences, relationships)

## Voice
(How this character speaks, thinks, narrates. Diction, rhythm, verbal tics.)

## Arc
- **Want** (external goal):
- **Need** (internal growth):
- **Flaw** (what holds them back):
- **Ghost** (wound from the past):

## State tracking
- **Scene 1**: (emotional/physical state at entry)
- **Scene 2**: (update after scene events)

## Relationships
- **Character B**: (nature of relationship, tension, history)
```

Edit this file, then create one .md per character using the template.
''',

    "settings/.gitkeep": '',

    "settings/README.md": '''# Settings

One markdown file per setting/location. Filename: `location-name.md`.

## Template

```markdown
# Setting Name

## Type
(village, city, house, landscape, interior, etc.)

## Description
(2-3 paragraphs of physical description — what a camera sees)

## Atmosphere
(Emotional register of this place. What does it feel like to be here?)

## Rules
(What is true in this setting? Social rules, physical rules, magical rules.)

## Sensory palette
- **Sight**:
- **Sound**:
- **Smell**:
- **Touch**:
- **Taste**:

## Appearances
- **Scene N**: (how this setting is used)
```
''',

    "outline/.gitkeep": '',

    "outline/arc.md": '''# Story Arc — {title}

## Premise
(One sentence: who wants what and what stands in the way.)

## Central question
(The question the story asks. Not answered until the end.)

## Three-act structure

### Act I — Setup
- **Inciting incident**: (what disrupts the status quo?)
- **Plot point 1**: (what commits the protagonist to the story?)

### Act II — Confrontation
- **Rising action**: (list key obstacles and turns)
- **Midpoint**: (what reverses or reveals?)
- **Plot point 2**: (what forces the final confrontation?)

### Act III — Resolution
- **Climax**: (the final confrontation)
- **Resolution**: (what changes, what stays the same?)

## Thematic throughline
(What image, idea, or question runs through every act?)

## Scene list
| # | Title | POV | Setting | Arc beat | Status | Words |
|---|-------|-----|---------|----------|--------|-------|
| 1 | — | — | — | Inciting incident | pending | 0 |
''',

    "outline/characters.md": '''# Character Arc Map

| Character | Want | Need | Flaw | Arc begin | Arc end | Key scenes |
|-----------|------|------|------|-----------|---------|------------|
| — | — | — | — | — | — | — |
''',

    "outline/premise.md": '''# Premise — {title}

## One-sentence premise
{premise}

## Source
Captured from idea brief.
''',

    "scenes/.gitkeep": '',

    "research/.gitkeep": '',

    "craft/.gitkeep": '',

    "craft/lessons-applied.md": '''# Craft Lessons Applied — {title}

Track which craft techniques are consciously in play for this project.

## Active patterns (from creative-prose pack)

- [ ] narrative-voice — POV and distance
- [ ] scene-construction — want/obstacle/change
- [ ] prose-style — sentence rhythm and concrete imagery
- [ ] dialogue-craft — subtext and silence
- [ ] pacing-tension — tension curve and information release
- [ ] thematic-resonance — image patterns and symbol
- [ ] character-interiority — free indirect discourse

## Loom craft lessons

(Add lessons from `craft-lessons.md` as they become relevant)

## Revision notes

(Notes from revision passes — what to watch for, what to fix)
''',
}


def scaffold_project(project_dir: Path, title: str, slug: str, form: str, premise: str = "") -> None:
    today = date.today().isoformat()
    for rel_path, content in PROJECT_TEMPLATE.items():
        full = project_dir / rel_path
        full.parent.mkdir(parents=True, exist_ok=True)
        formatted = content.format(title=title, form=form, slug=slug, today=today, premise=premise)
        if not full.exists():
            full.write_text(formatted, encoding="utf-8")


def scaffold_world_bible(project_dir: Path) -> Path:
    wb_dir = project_dir / "world-bible"
    wb_dir.mkdir(parents=True, exist_ok=True)
    for d in DOMAIN_DIRS:
        (wb_dir / d).mkdir(parents=True, exist_ok=True)
    (wb_dir / "characters").mkdir(parents=True, exist_ok=True)
    if not (wb_dir / "world-bible.md").exists():
        build_world_bible_index(wb_dir, project_dir.name)
    return wb_dir


def load_idea(idea_path: Path) -> dict:
    with open(idea_path, "r", encoding="utf-8") as f:
        return json.load(f)


def create_project(base_dir: Path, slug: str, title: str, form: str, if_exists: str) -> Path:
    project_dir = base_dir / slug
    exists = project_dir.exists()

    if exists and if_exists == "error":
        print(f"Error: project directory already exists: {project_dir}", file=sys.stderr)
        sys.exit(1)

    if not exists:
        project_dir.mkdir(parents=True)

    return project_dir


def main():
    parser = argparse.ArgumentParser(description="Scaffold a new story project directory.")
    parser.add_argument("--title", required=True, help="Story title")
    parser.add_argument("--slug", default=None, help="Override title-derived slug")
    parser.add_argument("--form", default="novel",
                        help="Story form: novel, novella, short-story, collection (default: novel)")
    parser.add_argument("--from-idea", default=None,
                        help="Path to an idea.json to seed premise and form")
    parser.add_argument("--world-bible", action="store_true",
                        help="Scaffold a world-bible/ directory with 11 domains + characters")
    parser.add_argument("--if-exists", default="error", choices=["error", "reuse"],
                        help="When project exists: error (default) or reuse (fill gaps without clobbering)")
    parser.add_argument("--dir", default=None,
                        help="Base directory for story projects (default: vault path from loom-config.json)")
    args = parser.parse_args()

    slug = args.slug if args.slug else slugify(args.title)

    idea = None
    premise = ""
    if args.from_idea:
        idea_path = Path(args.from_idea)
        if not idea_path.exists():
            print(f"Error: --from-idea file not found: {idea_path}", file=sys.stderr)
            sys.exit(1)
        idea = load_idea(idea_path)
        if args.form == "novel" and idea.get("form"):
            args.form = idea.get("form")
        if not args.title:
            args.title = idea.get("title", args.title)
        premise = idea.get("premise", "")

    if args.dir:
        base = Path(args.dir)
    else:
        base = get_stories_base()
        # Check vault mount if using the configured path
        ok, msg = check_vault_mount()
        if not ok:
            print(f"Warning: vault path not accessible: {msg}", file=sys.stderr)
            print(f"Falling back to workspace: {base}", file=sys.stderr)
            base = WORKSPACE_STORIES
    base.mkdir(parents=True, exist_ok=True)

    project_dir = create_project(base, slug, args.title, args.form, args.if_exists)
    scaffold_project(project_dir, args.title, slug, args.form, premise=premise)

    if args.from_idea and idea:
        # Copy the idea directory in if --from-idea points inside or outside the project
        source_idea_dir = Path(args.from_idea).parent
        target_idea_dir = project_dir / "idea"
        if not target_idea_dir.exists():
            target_idea_dir.mkdir(parents=True, exist_ok=True)
        for src in source_idea_dir.glob("*"):
            dst = target_idea_dir / src.name
            if not dst.exists():
                if src.is_dir():
                    import shutil
                    shutil.copytree(src, dst)
                else:
                    shutil.copy2(src, dst)

    if args.world_bible:
        wb_dir = scaffold_world_bible(project_dir)
        print(f"World bible scaffolded: {wb_dir}")

    # Always write/update project.json
    build_project_manifest(project_dir, args.title, slug, args.form, premise=premise)

    print(f"Created story project: {project_dir}")
    print(f"  Slug: {slug}")
    print(f"  Title: {args.title}")
    print(f"  Form: {args.form}")
    print(f"  Project manifest: {project_dir}/project.json")
    print()
    print("Next steps:")
    print(f"  1. Edit {project_dir}/characters/ — define your characters")
    print(f"  2. Edit {project_dir}/settings/ — define your settings")
    print(f"  3. Edit {project_dir}/outline/arc.md — plan your story structure")
    if args.world_bible:
        print(f"  4. Run: worldbuild.py --project {slug} --domain <domain>")
    print(f"  5. Run: story-tracker.py --project {slug}")
    print(f"  6. Run: scene-dispatcher.py --project {slug} --scene 1")


if __name__ == "__main__":
    main()
