#!/Library/Frameworks/Python.framework/Versions/3.11/bin/python3
"""
The Loom — Story Idea Capture.

Captures a raw idea string and turns it into a structured premise brief.
Uses a local model via loom-config.json generation_url / generation_model.

Usage:
    idea-init.py --idea "a story idea about ..."
    idea-init.py --idea "..." --slug lighthouse --form short-story --dry-run
"""
import argparse
import json
import os
import re
import sys
from datetime import date
from pathlib import Path

import requests

from loom_config import get_stories_base, check_vault_mount, load_config

PYTHON = "/Library/Frameworks/Python.framework/Versions/3.11/bin/python3"

_cfg = load_config()
GEN_URL = _cfg.get("generation_url", "http://localhost:11434/v1/chat/completions")
GEN_MODEL = _cfg.get("generation_model", "qwen2.5-coder:32b")

SECTIONS = [
    "## Premise",
    "## Central Question",
    "## Protagonist",
    "## Core Conflict",
    "## Tone & Genre",
    "## Setting Sketch",
    "## Themes",
    "## Open Questions",
]


def log(msg: str):
    print(msg, file=sys.stderr)


def slugify(title: str) -> str:
    s = title.lower().strip()
    s = re.sub(r"[^\w\s-]", "", s)
    s = re.sub(r"[\s_]+", "-", s)
    s = re.sub(r"-+", "-", s).strip("-")
    return s or "untitled"


def build_prompt(idea: str, form: str) -> str:
    return f"""You are a story-development assistant. Extract and lightly synthesise the following raw idea into a structured premise brief.

Raw idea: """ + idea + f"""

Form: {form}

Return ONLY a JSON object with this exact structure (no markdown, no commentary, no code fences):
{{
  "title": "a concise story title",
  "premise": "one or two sentences: who wants what and what blocks them",
  "central_question": "the question the story asks the reader",
  "protagonist": {{
    "want": "external goal",
    "need": "internal growth",
    "flaw": "what holds them back",
    "ghost": "past wound or haunting"
  }},
  "conflict": "the core opposition",
  "tone": "tone words",
  "genre": "primary genre",
  "setting_sketch": "brief sense-of-place",
  "themes": ["theme 1", "theme 2"],
  "open_questions": ["question 1", "question 2", "question 3"]
}}

Rules:
- Every key must be present.
- protagonist must be an object with exactly want, need, flaw, ghost.
- themes and open_questions must be arrays of strings.
- If the raw idea is vague, infer the most interesting dramatic reading.
- Keep values concise but specific."""


def call_model(prompt: str, max_tokens: int = 1200, timeout: int = 180,
               model: str | None = None) -> dict:
    """Call the generation endpoint and parse the JSON reply.

    `model` overrides GEN_MODEL for this call. Without it the configured model
    is used, exactly as before.
    """
    payload = {
        "model": model or GEN_MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": max_tokens,
        "temperature": 0.6,
    }
    try:
        resp = requests.post(GEN_URL, json=payload, timeout=timeout)
    except requests.exceptions.ConnectionError as e:
        raise RuntimeError(f"Cannot connect to generation endpoint {GEN_URL}: {e}")
    resp.raise_for_status()
    data = resp.json()
    choices = data.get("choices", [])
    if not choices or "message" not in choices[0]:
        raise RuntimeError(f"Malformed model response: {json.dumps(data)[:300]}")
    content = choices[0]["message"].get("content", "").strip()
    reasoning = choices[0]["message"].get("reasoning_content", "")
    if not content:
        if reasoning:
            content = reasoning
        else:
            raise RuntimeError("Model returned empty content and reasoning.")
    return parse_model_json(content)


def parse_model_json(text: str) -> dict:
    # Strip code fences if present
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```[a-zA-Z]*\n?", "", text)
        text = re.sub(r"\n?```$", "", text).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError as e:
        raise RuntimeError(f"Model returned invalid JSON: {e}\n{text[:500]}") from e


def validate_brief(brief: dict) -> None:
    required = [
        "title", "premise", "central_question", "protagonist", "conflict",
        "tone", "genre", "setting_sketch", "themes", "open_questions",
    ]
    missing = [k for k in required if k not in brief or brief[k] is None]
    if missing:
        raise RuntimeError(f"Missing required keys: {', '.join(missing)}")
    if not isinstance(brief["protagonist"], dict):
        raise RuntimeError("protagonist must be an object")
    for k in ("want", "need", "flaw", "ghost"):
        if k not in brief["protagonist"]:
            raise RuntimeError(f"protagonist missing {k}")
    if not isinstance(brief["themes"], list) or not all(isinstance(x, str) for x in brief["themes"]):
        raise RuntimeError("themes must be a list of strings")
    if not isinstance(brief["open_questions"], list) or not all(isinstance(x, str) for x in brief["open_questions"]):
        raise RuntimeError("open_questions must be a list of strings")


def repair_json(raw_text: str, model: str | None = None) -> dict:
    repair_prompt = f"""The following text was supposed to be a valid JSON object but failed to parse.
Fix ONLY the JSON syntax errors. Do not change any values. Return ONLY the corrected JSON object, no markdown or commentary.

Text to fix:
{raw_text}
"""
    payload = {
        "model": model or GEN_MODEL,
        "messages": [{"role": "user", "content": repair_prompt}],
        "max_tokens": 1200,
        "temperature": 0.2,
    }
    resp = requests.post(GEN_URL, json=payload, timeout=180)
    resp.raise_for_status()
    content = resp.json()["choices"][0]["message"].get("content", "").strip()
    if content.startswith("```"):
        content = re.sub(r"^```[a-zA-Z]*\n?", "", content)
        content = re.sub(r"\n?```$", "", content).strip()
    return json.loads(content)


def generate_brief(idea: str, form: str, model: str | None = None) -> dict:
    prompt = build_prompt(idea, form)
    try:
        brief = call_model(prompt, model=model)
    except (json.JSONDecodeError, RuntimeError) as e:
        log(f"First extraction attempt failed ({e}); retrying with repair instruction...")
        # Try once more with the original prompt, slightly warmer
        try:
            brief = call_model(prompt + "\n\nEnsure valid JSON only.", max_tokens=1400, model=model)
        except Exception:
            raise RuntimeError(f"Could not extract valid brief after retry: {e}")
    validate_brief(brief)
    return brief


def write_brief(project_dir: Path, brief: dict, slug: str, form: str) -> Path:
    idea_dir = project_dir / "idea"
    idea_dir.mkdir(parents=True, exist_ok=True)
    brief_path = idea_dir / "brief.md"
    today = date.today().isoformat()

    protagonist = brief["protagonist"]
    lines = [
        "---",
        f'title: "{brief["title"]}"',
        f"slug: {slug}",
        f"form: {form}",
        f"created: {today}",
        "status: draft",
        "---",
        "",
        f"# {brief['title']}",
        "",
        "## Premise",
        brief["premise"],
        "",
        "## Central Question",
        brief["central_question"],
        "",
        "## Protagonist",
        f"- **Want**: {protagonist.get('want', '')}",
        f"- **Need**: {protagonist.get('need', '')}",
        f"- **Flaw**: {protagonist.get('flaw', '')}",
        f"- **Ghost**: {protagonist.get('ghost', '')}",
        "",
        "## Core Conflict",
        brief["conflict"],
        "",
        "## Tone & Genre",
        f"- **Tone**: {brief['tone']}",
        f"- **Genre**: {brief['genre']}",
        "",
        "## Setting Sketch",
        brief["setting_sketch"],
        "",
        "## Themes",
    ]
    for t in brief["themes"]:
        lines.append(f"- {t}")
    lines.append("")
    lines.append("## Open Questions")
    for q in brief["open_questions"]:
        lines.append(f"- {q}")
    lines.append("")

    brief_path.write_text("\n".join(lines), encoding="utf-8")
    return brief_path


def write_idea_json(project_dir: Path, brief: dict, slug: str, form: str, raw_idea: str) -> Path:
    idea_dir = project_dir / "idea"
    idea_dir.mkdir(parents=True, exist_ok=True)
    json_path = idea_dir / "idea.json"
    today = date.today().isoformat()
    record = {
        "title": brief["title"],
        "slug": slug,
        "form": form,
        "created": today,
        "raw_idea": raw_idea,
        "premise": brief["premise"],
        "central_question": brief["central_question"],
        "protagonist": brief["protagonist"],
        "conflict": brief["conflict"],
        "tone": brief["tone"],
        "genre": brief["genre"],
        "setting_sketch": brief["setting_sketch"],
        "themes": brief["themes"],
        "open_questions": brief["open_questions"],
    }
    json_path.write_text(json.dumps(record, indent=2), encoding="utf-8")
    return json_path


def derive_title(raw_idea: str) -> str:
    s = raw_idea.strip().rstrip(".,;:!?")
    # If it starts with "a story idea about", drop that prefix
    s = re.sub(r"^(a\s+)?story\s+idea\s+about\s+", "", s, flags=re.I)
    return s[:60].strip() or "Untitled Story"


def main():
    parser = argparse.ArgumentParser(description="Capture a raw story idea as a premise brief.")
    parser.add_argument("--idea", default=None, help="Raw story idea text")
    parser.add_argument("--idea-file", dest="idea_file", default=None,
                        help="Read the raw story idea from a file (verbatim). "
                             "Mutually exclusive with --idea.")
    parser.add_argument("--title", default=None, help="Story title (derived from idea if omitted)")
    parser.add_argument("--slug", default=None, help="Project slug (derived from title if omitted)")
    parser.add_argument("--form", default="novel", help="Form: novel, novella, short-story, collection")
    parser.add_argument("--out-dir", default=None, help="Base output directory")
    parser.add_argument("--model", default=None,
                        help="Override generation model "
                             "(default: generation_model from loom-config.json)")
    parser.add_argument("--dry-run", action="store_true", help="Print prompt and paths without writing files")
    args = parser.parse_args()

    # --idea and --idea-file are mutually exclusive; exactly one is required.
    if args.idea and args.idea_file:
        print("Error: --idea and --idea-file are mutually exclusive", file=sys.stderr)
        sys.exit(2)
    if not args.idea and not args.idea_file:
        print("Error: one of --idea or --idea-file is required", file=sys.stderr)
        sys.exit(2)

    if args.idea_file:
        # Read verbatim: strip a single trailing newline, preserve everything else.
        # Quotes, $, backticks and $(...) stay literal text — they are never
        # shell-interpreted because they never touch a command line.
        idea_path = Path(args.idea_file).expanduser()
        if not idea_path.is_absolute():
            idea_path = (Path.cwd() / idea_path).resolve()
        if not idea_path.exists():
            print(f"Error: idea file not found: {idea_path}", file=sys.stderr)
            sys.exit(2)
        raw_idea = idea_path.read_text(encoding="utf-8", errors="replace")
        if raw_idea.endswith("\n"):
            raw_idea = raw_idea[:-1]
    else:
        raw_idea = args.idea

    if args.out_dir:
        base = Path(args.out_dir)
    else:
        ok, msg = check_vault_mount()
        if not ok:
            log(f"Warning: vault path not accessible: {msg}")
        base = get_stories_base()

    title = args.title or derive_title(raw_idea)
    slug = args.slug or slugify(title)
    form = args.form
    project_dir = base / slug

    brief_path = project_dir / "idea" / "brief.md"
    idea_json_path = project_dir / "idea" / "idea.json"

    prompt = build_prompt(raw_idea, form)

    if args.dry_run:
        print("=== idea-init.py dry run ===")
        print(f"Project path: {project_dir}")
        print(f"Brief path: {brief_path}")
        print(f"idea.json path: {idea_json_path}")
        print(f"Model: {args.model or GEN_MODEL}")
        print(f"Generation URL: {GEN_URL}")
        print("\n=== Prompt sent to model ===")
        print(prompt)
        return 0

    # Real run
    base.mkdir(parents=True, exist_ok=True)
    project_dir.mkdir(parents=True, exist_ok=True)

    try:
        brief = generate_brief(raw_idea, form, model=args.model)
    except Exception as e:
        log(f"Error extracting brief: {e}")
        return 1

    # Allow model-derived title to override inferred title unless --title was explicit
    final_title = args.title or brief["title"]
    final_slug = args.slug or slugify(final_title)
    final_project_dir = base / final_slug
    final_project_dir.mkdir(parents=True, exist_ok=True)

    brief_path = final_project_dir / "idea" / "brief.md"
    idea_json_path = final_project_dir / "idea" / "idea.json"

    brief_path_written = write_brief(final_project_dir, brief, final_slug, form)
    idea_json_path_written = write_idea_json(final_project_dir, brief, final_slug, form, raw_idea)

    result = {
        "slug": final_slug,
        "project_path": str(final_project_dir),
        "brief_path": str(brief_path_written),
        "idea_json_path": str(idea_json_path_written),
        "premise": brief["premise"],
    }
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
