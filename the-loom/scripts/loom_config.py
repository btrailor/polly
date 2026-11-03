"""
The Loom — Shared config loader.

All story-tracker scripts import this to get consistent paths.
Reads from loom-config.json (in the same directory as this module).
Falls back to workspace defaults if the config file is missing.
Handles vault mount detection gracefully.
"""

import json
import os
from pathlib import Path

# This module lives in the scripts/ directory
SCRIPTS_DIR = Path(__file__).resolve().parent
CONFIG_PATH = SCRIPTS_DIR / "loom-config.json"

# Workspace fallback defaults
WORKSPACE_STORIES = Path.home() / ".openclaw" / "workspace" / "projects" / "the-loom" / "stories"


def load_config() -> dict:
    """Load loom-config.json, expanding ~ in paths."""
    if not CONFIG_PATH.exists():
        return {}
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            cfg = json.load(f)
    except (json.JSONDecodeError, OSError):
        return {}
    # Expand ~ in all path values
    expanded = {}
    for key, val in cfg.items():
        if isinstance(val, str) and val.startswith("~"):
            expanded[key] = os.path.expanduser(val)
        else:
            expanded[key] = val
    return expanded


def get_stories_base() -> Path:
    """Return the base directory for story projects.

    Reads from loom-config.json. Falls back to workspace path if not configured.
    """
    cfg = load_config()
    base = cfg.get("stories_base")
    if base:
        return Path(base)
    return WORKSPACE_STORIES


def check_vault_mount() -> tuple[bool, str]:
    """Check if the vault mount is available.

    Returns (is_available, message).
    """
    base = get_stories_base()
    # Check if the path exists and is accessible
    if not base.exists():
        # Check if the mount point itself exists
        mount_parts = str(base).split("/")
        # Walk up the path to find the first existing ancestor
        check_path = base
        while check_path != check_path.parent:
            if check_path.exists():
                # The ancestor exists but the target doesn't
                if check_path == Path("/Volumes"):
                    return (False, f"Vault mount not found at /Volumes/polly-workspace — SMB share may be disconnected.")
                return (False, f"Path does not exist: {base} (ancestor {check_path} exists). The vault folder may not be created yet.")
            check_path = check_path.parent
        return (False, f"Path does not exist: {base}")
    # Check we can actually read it
    try:
        list(base.iterdir())
        return (True, str(base))
    except PermissionError:
        return (False, f"Permission denied reading: {base}")
    except OSError as e:
        return (False, f"OS error reading {base}: {e}")


def find_project(project_slug: str, base_dir: Path = None) -> Path:
    """Find a project directory by slug.

    Tries the configured base first, then falls back to workspace.
    Returns the Path if found, raises FileNotFoundError if not.
    """
    if base_dir:
        p = base_dir / project_slug
        if p.exists():
            return p
        raise FileNotFoundError(f"Project not found: {p}")

    # Try configured vault path first
    vault_base = get_stories_base()
    if vault_base.exists():
        # First try exact slug match
        p = vault_base / project_slug
        if p.exists():
            return p
        # Try Title Case match (vault uses Title Case with spaces)
        for candidate in vault_base.iterdir():
            if candidate.is_dir():
                candidate_slug = candidate.name.lower().strip()
                candidate_slug = candidate_slug.replace(" ", "-")
                if candidate_slug == project_slug:
                    return candidate
        # Try nested: book projects inside world directories
        # (e.g. Stories/Underlight/Quarry/ — world bible is the parent)
        for world_dir in vault_base.iterdir():
            if not world_dir.is_dir():
                continue
            for book_dir in world_dir.iterdir():
                if not book_dir.is_dir():
                    continue
                # Skip world bible domain directories
                if (world_dir / "world-bible.md").exists() and not (book_dir / "project.json").exists() and not (book_dir / "outline").exists():
                    continue
                book_slug = book_dir.name.lower().strip().replace(" ", "-")
                if book_slug == project_slug:
                    return book_dir
        # Not found in vault — try workspace fallback

    # Fallback to workspace
    if WORKSPACE_STORIES.exists():
        p = WORKSPACE_STORIES / project_slug
        if p.exists():
            return p

    # If vault exists but project not found, give a helpful error
    if vault_base.exists():
        available = [d.name for d in vault_base.iterdir() if d.is_dir()]
        raise FileNotFoundError(
            f"Project '{project_slug}' not found in {vault_base}.\n"
            f"Available projects: {', '.join(available) if available else '(none)'}"
        )

    # Neither path exists
    mount_ok, msg = check_vault_mount()
    raise FileNotFoundError(
        f"Project '{project_slug}' not found.\n"
        f"Vault path {vault_base} is not accessible: {msg}\n"
        f"Workspace fallback {WORKSPACE_STORIES} also not found."
    )


def _is_project_dir(d: Path) -> bool:
    """Heuristic: a directory is a project if it has outline/arc.md or project.json."""
    return (d / "outline" / "arc.md").exists() or (d / "project.json").exists()


def list_projects() -> list[str]:
    """List all available project slugs.

    Scans both top-level and nested (world/book) directories.
    Returns slugs (lowercase, hyphenated) for directories that look like
    story projects (have outline/arc.md or project.json).
    """
    projects = set()
    vault_base = get_stories_base()
    if vault_base.exists():
        for d in vault_base.iterdir():
            if not d.is_dir() or d.name.startswith("."):
                continue
            # If the top-level dir is itself a project, add it
            if _is_project_dir(d):
                projects.add(d.name.lower().strip().replace(" ", "-"))
            # Scan one level deeper for nested projects (e.g. Underlight/Quarry/)
            for sub in d.iterdir():
                if not sub.is_dir() or sub.name.startswith("."):
                    continue
                if _is_project_dir(sub):
                    projects.add(sub.name.lower().strip().replace(" ", "-"))
    if WORKSPACE_STORIES.exists():
        for d in WORKSPACE_STORIES.iterdir():
            if not d.is_dir() or d.name.startswith("."):
                continue
            if _is_project_dir(d):
                projects.add(d.name.lower().strip().replace(" ", "-"))
            for sub in d.iterdir():
                if not sub.is_dir() or sub.name.startswith("."):
                    continue
                if _is_project_dir(sub):
                    projects.add(sub.name.lower().strip().replace(" ", "-"))
    return sorted(projects)