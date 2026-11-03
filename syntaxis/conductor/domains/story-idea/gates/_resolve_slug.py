#!/usr/bin/env python3
"""Resolve the effective project slug from gate context.

Priority order — ground truth first, model claims second:

  1. The slug in the action's stdout JSON (capture_idea prints the slug it
     actually used). This is authoritative: it is what really happened.
  2. A project path mentioned in the action's stdout (story-init prints
     "Created story project: <path>"; worldbuild prints "Written: <path>").
     Each path segment after the stories base is tried shallowest-first and
     the first that resolves to a real project wins.
  3. GATE_PARAM_SLUG / the action's declared params.

Step 3 is last on purpose. A model can declare a slug that does not match
the project it just created — or worse, name a *different existing* project
(a model picking "quarry" because it is a known story). Resolving from the
action's own output first avoids that class of false pass/fail.

Exit 0 and print the slug on stdout; exit 1 if nothing resolves.
"""
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path.home() / ".openclaw" / "workspace" / "projects" / "the-loom" / "scripts"))
try:
    from loom_config import find_project, get_stories_base
except Exception:  # pragma: no cover - import guard
    find_project = None
    get_stories_base = None


def _from_stdout_json(stdout: str) -> str:
    """Slug from a JSON payload on stdout (capture_idea, review_world_bible)."""
    stdout = (stdout or "").strip()
    if not stdout:
        return ""
    # The payload may be embedded in surrounding log text.
    for line in stdout.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            data = json.loads(line)
        except Exception:
            continue
        for key in ("slug", "project"):
            val = data.get(key)
            if isinstance(val, str) and val.strip():
                return val.strip()
    try:
        data = json.loads(stdout)
        for key in ("slug", "project"):
            val = data.get(key)
            if isinstance(val, str) and val.strip():
                return val.strip()
    except Exception:
        pass
    return ""


def _from_stdout_paths(stdout: str) -> list[str]:
    """Candidate slugs derived from project paths printed on stdout.

    For a path like .../Stories/Underlight/Quarry/world-bible/magic/x.md the
    candidates are 'Underlight' then 'Quarry' — shallowest first, so a
    world directory is tried before the book inside it.
    """
    if get_stories_base is None:
        return []
    base = str(get_stories_base())
    out: list[str] = []
    for m in re.finditer(re.escape(base) + r"/([^\s\"']+)", stdout or ""):
        rest = m.group(1).split("/")
        for i in range(len(rest)):
            seg = rest[i]
            if seg in ("world-bible", "idea", "scenes", "outline", "characters",
                       "settings", "research", "craft"):
                break
            if seg and seg not in out:
                out.append(seg)
    return out


def _resolves(slug: str) -> bool:
    if find_project is None or not slug:
        return False
    try:
        find_project(slug)
        return True
    except Exception:
        return False


def main():
    stdout = ""
    params_slug = os.environ.get("GATE_PARAM_SLUG", "").strip()

    ctx_file = os.environ.get("CONDUCTOR_GATE_CONTEXT_FILE", "")
    if ctx_file:
        try:
            with open(ctx_file) as f:
                ctx = json.load(f)
            stdout = ctx.get("stdout", "") or ""
            params = ctx.get("params", {}) or {}
            if not params_slug:
                params_slug = str(params.get("slug", params.get("project", "")) or "").strip()
        except Exception:
            pass

    # 1. Ground truth: the slug the action actually used.
    slug = _from_stdout_json(stdout)
    if slug and _resolves(slug):
        print(slug)
        return 0

    # 2. Ground truth: a project path the action printed.
    for cand in _from_stdout_paths(stdout):
        if _resolves(cand):
            print(cand)
            return 0

    # 3. Fall back to what the model declared.
    for cand in (params_slug,):
        if cand and _resolves(cand):
            print(cand)
            return 0

    # Nothing resolved — report the best guess so the gate can produce a
    # meaningful error rather than a bare "no slug" message.
    if slug or params_slug:
        print(slug or params_slug)
        return 0

    print("FAIL: no slug param or derived slug in action stdout", file=sys.stderr)
    sys.exit(1)


if __name__ == "__main__":
    main()
