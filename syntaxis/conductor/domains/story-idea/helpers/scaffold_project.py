#!/usr/bin/env python3
"""
story-idea domain helper — scaffold_project.

Resolves a captured idea's `idea/idea.json` and runs `story-init.py` to
scaffold the full Loom project (including the world-bible skeleton).

Why this is a helper rather than inline shell in the manifest's `execute`
template: the previous template resolved the idea path with a quoted
`python3 -c` one-liner, which (a) broke on nested quoting and (b) hard-failed
when the model supplied a slug that did not exactly match the directory
`capture_idea` created. This helper resolves the idea file robustly and
reports a clear error instead of a traceback.

Resolution order for the idea file:
  1. an existing project whose slug matches the requested slug
  2. a project under the stories base whose `idea/idea.json` slug matches
  3. the most recently modified `idea/idea.json` under the stories base

Usage:
    scaffold_project.py --title "The Listening Sea" --slug listening-sea --form novel
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path

SCRIPTS_DIR = Path.home() / ".openclaw" / "workspace" / "projects" / "the-loom" / "scripts"
PYTHON = "/Library/Frameworks/Python.framework/Versions/3.11/bin/python3"

sys.path.insert(0, str(SCRIPTS_DIR))
try:
    from loom_config import find_project, get_stories_base
except Exception as e:  # pragma: no cover - import guard
    print(f"ERROR: cannot import loom_config from {SCRIPTS_DIR}: {e}", file=sys.stderr)
    sys.exit(1)


def _slugify(text: str) -> str:
    import re
    s = text.lower().strip()
    s = re.sub(r"[^\w\s-]", "", s)
    s = re.sub(r"[\s_]+", "-", s)
    return re.sub(r"-+", "-", s).strip("-") or "untitled"


def _all_idea_files() -> list[Path]:
    """All captured idea.json files under the stories base, newest first."""
    base = get_stories_base()
    found: list[Path] = []
    if base.exists():
        for p in base.glob("*/idea/idea.json"):
            try:
                found.append((p.stat().st_mtime, p))
            except OSError:
                continue
    found.sort(key=lambda t: t[0], reverse=True)
    return [p for _, p in found]


def resolve_idea_json(slug: str) -> Path | None:
    """Find the idea.json for a project, tolerating slug drift."""
    want = _slugify(slug)

    # 1. exact project lookup (handles nested World/Book/ layouts)
    try:
        cand = find_project(want) / "idea" / "idea.json"
        if cand.exists():
            return cand
    except Exception:
        pass

    # 2/3. scan the stories base for a matching (then newest) idea file
    candidates = _all_idea_files()
    for p in candidates:
        try:
            data = json.loads(p.read_text(encoding="utf-8", errors="replace"))
        except Exception:
            continue
        if _slugify(str(data.get("slug", ""))) == want:
            return p
        if _slugify(p.parent.parent.name) == want:
            return p
    if candidates:
        return candidates[0]
    return None


def main() -> int:
    ap = argparse.ArgumentParser(description="Scaffold a Loom project from a captured idea.")
    ap.add_argument("--title", required=True)
    ap.add_argument("--slug", required=True)
    ap.add_argument("--form", default="novel")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    idea_json = resolve_idea_json(args.slug)
    if idea_json is None:
        print(
            f"ERROR: no captured idea found for slug '{args.slug}'. "
            "Run capture_idea first and use the slug it returns.",
            file=sys.stderr,
        )
        return 1

    print(f"Resolved idea file: {idea_json}", file=sys.stderr)

    # The captured idea owns the project's identity. If the model supplied a slug
    # that does not match the directory capture_idea created, use the captured
    # slug for the directory so the two actions agree and no duplicate project
    # is created. The requested title is still honoured.
    project_slug = args.slug
    try:
        rec = json.loads(idea_json.read_text(encoding="utf-8", errors="replace"))
        recorded = _slugify(str(rec.get("slug", "")))
        if recorded:
            project_slug = recorded
    except Exception:
        pass

    cmd = [
        PYTHON, str(SCRIPTS_DIR / "story-init.py"),
        "--title", args.title,
        "--slug", project_slug,
        "--form", args.form,
        "--from-idea", str(idea_json),
        "--world-bible",
        "--if-exists", "reuse",
    ]
    if args.dry_run:
        print(" ".join(cmd))
        return 0

    return subprocess.call(cmd, cwd=str(SCRIPTS_DIR))


if __name__ == "__main__":
    sys.exit(main())
