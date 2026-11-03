#!/usr/bin/env python3
"""Helper for list_ideas action: list captured story ideas."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path.home() / ".openclaw" / "workspace" / "projects" / "the-loom" / "scripts"))
from loom_config import get_stories_base, WORKSPACE_STORIES, _is_project_dir  # type: ignore


def gather_project_dirs():
    bases = [get_stories_base()]
    if WORKSPACE_STORIES not in bases:
        bases.append(WORKSPACE_STORIES)

    seen = set()
    out = []
    for base in bases:
        if not base.exists():
            continue
        for d in base.iterdir():
            if not d.is_dir() or d.name.startswith("."):
                continue
            if _is_project_dir(d) and str(d) not in seen:
                seen.add(str(d))
                out.append(d)
            for sub in d.iterdir():
                if not sub.is_dir() or sub.name.startswith("."):
                    continue
                if _is_project_dir(sub) and str(sub) not in seen:
                    seen.add(str(sub))
                    out.append(sub)
    return out


def main():
    lines = []
    for proj_dir in gather_project_dirs():
        brief = proj_dir / "idea" / "brief.md"
        if not brief.exists():
            continue
        try:
            text = brief.read_text(encoding="utf-8", errors="ignore")
            title_match = re.search(r"title:\s*(.+)", text)
            title = title_match.group(1).strip() if title_match else proj_dir.name
            premise_match = re.search(r"## Premise\s*\n(.+?)(?=\n## |\Z)", text, re.S)
            premise = premise_match.group(1).strip() if premise_match else ""
            lines.append(f"- {proj_dir.name}: {title} — {premise[:120]}")
        except Exception:
            continue

    if lines:
        print("\n".join(lines))
    else:
        print("No captured story ideas found.")


if __name__ == "__main__":
    main()
