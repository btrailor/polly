#!/usr/bin/env python3
"""
The Loom — Worldbuilding Generator.

Generates world bible content through polly-router (localhost:4200) using the
worldbuilding-framework.md skeleton as structural guidance and the Knowledge
Skill's `worldbuilding` RAG collection (localhost:4201) for domain-specific
grounding. Optionally also queries loom-rag.db for relevant fiction/craft
passages.

World bible discovery:
  The script looks for world bible content in this order:
  1. --world-bible-dir <path>  (explicit argument)
  2. A `world-bible/` subdirectory inside the story project
  3. A sibling directory named `Underlight` (the shared world for all stories)
     — detected by scanning the parent of the story project for a directory
     containing a `world-bible.md` index file
  4. A `world-bible/` symlink inside the story project pointing to the
     shared world bible

  When found, generated domain files are written to the world bible directory,
  organised by domain subdirectory (e.g. `magic/the-touch.md`).

Usage:
    python3 worldbuild.py --project quarry --domain magic --dry-run
    python3 worldbuild.py --project quarry --domain magic
    python3 worldbuild.py --project quarry --all
    python3 worldbuild.py --project quarry --all --force

Generation goes through the endpoint in loom-config.json (generation_url /
generation_model) — currently Ollama at localhost:11434 with qwen2.5-coder:32b.
All RAG goes through localhost:4201 (Knowledge Skill) or localhost:11434 (Ollama).
No cloud models. No cloud APIs.
"""

import argparse
import json
import os
import re
import sys
from pathlib import Path
from typing import Optional

import requests

from loom_config import find_project as _find_project, check_vault_mount, load_config, get_stories_base

# Paths
SCRIPTS_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SCRIPTS_DIR.parent
TEMPLATES_DIR = PROJECT_DIR / "templates"
FRAMEWORK_PATH = TEMPLATES_DIR / "worldbuilding-framework.md"
DOMAIN_TEMPLATES_DIR = TEMPLATES_DIR / "world-domains"

# Config
_cfg = load_config()
GEN_URL = _cfg.get("generation_url", "http://localhost:11434/v1/chat/completions")
GEN_MODEL = _cfg.get("generation_model", "qwen2.5-coder:32b")
KNOWLEDGE_SKILL_URL = "http://127.0.0.1:4201"
INCISIVE_SCRIPT = SCRIPTS_DIR / "incisive.py"
PYTHON = "/Library/Frameworks/Python.framework/Versions/3.11/bin/python3"

# Domain names that map to subdirectories in the world bible
DOMAIN_DIRS = {
    "genre": "genre",
    "geography": "geography",
    "societies": "societies",
    "culture": "culture",
    "history": "history",
    "myth": "myth",
    "religion": "religion",
    "magic": "magic",
    "technology": "technology",
    "collapse": "collapse",
    "tropes": "tropes",
}


class WorldbuildError(Exception):
    pass


def log(msg: str):
    """Log to stderr like other Loom scripts."""
    print(msg, file=sys.stderr)


def parse_framework(framework_path: Path) -> dict:
    """Parse the worldbuilding-framework.md into domain sections.

    Returns a dict of {domain_name: {title, description, prompts, see_also}}.
    """
    if not framework_path.exists():
        raise WorldbuildError(f"Framework file not found: {framework_path}")

    text = framework_path.read_text(encoding="utf-8")

    # Split into top-level sections (## N. Domain Name)
    # The framework uses "## N. Domain Name" headings
    domains = {}
    current_domain = None
    current_lines = []

    for line in text.splitlines():
        # Match top-level domain headings: "## N. Domain Name"
        m = re.match(r'^##\s+(\d+)\.\s+(.+)$', line)
        if m:
            # Save previous domain
            if current_domain:
                domains[current_domain] = finalize_domain(current_lines)
            # Start new domain
            num = m.group(1)
            name = m.group(2).strip().lower()
            # Normalise domain name to match DOMAIN_DIRS keys
            name = normalise_domain_name(name)
            current_domain = name
            current_lines = [line]
        elif current_domain:
            current_lines.append(line)

    # Save last domain
    if current_domain:
        domains[current_domain] = finalize_domain(current_lines)

    return domains


def normalise_domain_name(name: str) -> str:
    """Normalise a domain name from the framework to match DOMAIN_DIRS keys."""
    name = name.lower().strip()
    # Map common variations
    mappings = {
        "genre and setting": "genre",
        "geography and landscape": "geography",
        "societies and civilisations": "societies",
        "history": "history",
        "myth and legend": "myth",
        "religion and belief": "religion",
        "magic systems": "magic",
        "technology and infrastructure": "technology",
        "collapse and dystopia": "collapse",
        "tropes and narrative integration": "tropes",
    }
    return mappings.get(name, name)


def finalize_domain(lines: list[str]) -> dict:
    """Convert raw lines for a domain into structured data."""
    text = "\n".join(lines)
    # Extract the description (text before first ### or bullet)
    desc_match = re.match(r'^##\s+\d+\.\s+.+\n+(.*?)(?=\n###\s|\n-|\n\*|$)', text, re.S)
    description = desc_match.group(1).strip() if desc_match else ""

    # Extract prompts (bullet points)
    prompts = []
    for line in lines:
        line = line.strip()
        if line.startswith("- ") and not line.startswith("- *See:"):
            prompts.append(line[2:])

    # Extract See Also references
    see_also = ""
    for line in lines:
        if line.strip().startswith("- *See:"):
            see_also = line.strip()
            break

    return {
        "title": lines[0].replace("##", "").strip() if lines else "",
        "description": description,
        "prompts": prompts,
        "raw_text": text,
        "see_also": see_also,
    }


def query_knowledge_skill(query: str, collection: str = "worldbuilding", top_k: int = 5) -> list[dict]:
    """Query the Knowledge Skill search endpoint for RAG passages.

    Returns a list of {text, title, score, retrieval_tier} dicts.
    Returns empty list if the service or collection is unavailable.
    """
    try:
        resp = requests.post(
            f"{KNOWLEDGE_SKILL_URL}/search",
            json={"query": query, "collection": collection, "top_k": top_k},
            timeout=30,
        )
    except requests.exceptions.ConnectionError:
        log(f"[warning] Knowledge Skill not available at {KNOWLEDGE_SKILL_URL}")
        return []

    if resp.status_code != 200:
        log(f"[warning] Knowledge Skill returned {resp.status_code}")
        return []

    try:
        data = resp.json()
        results = data.get("results", [])
        return [
            {
                "text": r.get("text", ""),
                "title": r.get("title", ""),
                "score": r.get("score", 0),
                "retrieval_tier": r.get("retrieval_tier", ""),
            }
            for r in results
        ]
    except (json.JSONDecodeError, KeyError):
        return []


def query_incisive(query: str, top_k: int = 3) -> list[dict]:
    """Query loom-rag.db via incisive.py for fiction/craft passages.

    Returns a list of {title, author, excerpt} dicts.
    Returns empty list if incisive fails.
    """
    if not INCISIVE_SCRIPT.exists():
        return []

    import subprocess
    cmd = [PYTHON, str(INCISIVE_SCRIPT), query, "--json", "--top-k", str(top_k), "--excerpt", "400"]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    except subprocess.TimeoutExpired:
        log("[warning] incisive.py timed out")
        return []
    if result.returncode != 0:
        log(f"[warning] incisive.py failed: {result.stderr[:200]}")
        return []

    try:
        data = json.loads(result.stdout)
        return data if isinstance(data, list) else []
    except json.JSONDecodeError:
        return []


def discover_world_bible_dir(project_dir: Path, explicit_dir: Optional[str] = None) -> Optional[Path]:
    """Find the world bible directory for a story project.

    Search order:
    1. --world-bible-dir <path> (explicit)
    2. The project directory itself containing a `world-bible.md` index file
       (e.g. Stories/Underlight/ → Stories/Underlight/)
    3. A parent directory containing a `world-bible.md` index file
       (e.g. Stories/Underlight/Quarry/ → parent Stories/Underlight/)
    4. A `world-bible/` subdirectory inside the story project
    5. A `world-bible/` symlink inside the story project
    6. A sibling directory containing a `world-bible.md` index file
       (e.g. Stories/Underlight/ alongside Stories/Quarry/)

    Measured 2026-10-29: the project directory was checked only at the
    PARENT level, so a project whose `world-bible.md` lives at its own root
    resolved to None. The generated domain was then PRINTED TO STDOUT
    instead of written -- 10,312 characters of real content silently
    discarded, while the step still exited 0 and passed its gate.

    Returns the Path if found, None otherwise.
    """
    if explicit_dir:
        p = Path(explicit_dir)
        if p.exists() and p.is_dir():
            return p
        log(f"[warning] --world-bible-dir {p} does not exist")
        return None

    # 2. The project directory itself holds the world-bible.md index
    if (project_dir / "world-bible.md").exists():
        return project_dir

    # 3. Parent directory with world-bible.md index (book nested inside world)
    parent = project_dir.parent
    if parent.exists() and (parent / "world-bible.md").exists():
        return parent

    # 3. world-bible/ subdirectory inside project
    wb_subdir = project_dir / "world-bible"
    if wb_subdir.is_dir():
        return wb_subdir

    # 4. world-bible/ symlink inside project
    wb_symlink = project_dir / "world-bible"
    if wb_symlink.is_symlink():
        target = wb_symlink.resolve()
        if target.is_dir():
            return target

    # 5. Sibling directory with world-bible.md index
    if parent.exists():
        for sibling in parent.iterdir():
            if not sibling.is_dir():
                continue
            if sibling == project_dir:
                continue
            # Check for world-bible.md index file
            if (sibling / "world-bible.md").exists():
                return sibling
            # Check for world-bible/ subdirectory
            wb = sibling / "world-bible"
            if wb.is_dir():
                return wb

    return None


def resolve_project_context(project_dir: Path, explicit_premise: Optional[str] = None) -> dict:
    """Assemble world context for a project from its premise sources.

    Premise resolution order (first hit wins):
      1. --premise <path>
      2. <project>/idea/brief.md
      3. <project>/outline/premise.md
      4. <project>/project.json 'premise' field

    Alongside the premise we carry the author's own stated constraints —
    central_question, genre, register, series, author_directives — because those
    live in project metadata rather than in any single file, and a new project
    simply won't have them.

    Returns a dict with keys: premise, central_question, genre, register, series,
    author_directives (list), themes (list), tone, setting_sketch, source.
    """
    ctx = {
        "premise": "",
        "central_question": "",
        "genre": "",
        "register": "",
        "series": "",
        "author_directives": [],
        "themes": [],
        "tone": "",
        "setting_sketch": "",
        "source": "none",
    }

    # 1. Explicit --premise path
    if explicit_premise:
        p = Path(explicit_premise).expanduser()
        if not p.is_absolute():
            p = (Path.cwd() / p).resolve()
        if p.exists():
            text = p.read_text(encoding="utf-8", errors="replace")
            ctx["premise"] = _extract_section(text, "Premise") or text.strip()[:2000]
            ctx["source"] = str(p)

    # 2. idea/brief.md
    if not ctx["premise"]:
        brief = project_dir / "idea" / "brief.md"
        if brief.exists():
            text = brief.read_text(encoding="utf-8", errors="replace")
            ctx["premise"] = _extract_section(text, "Premise")
            ctx["central_question"] = _extract_section(text, "Central Question")
            ctx["tone"] = _extract_bullet(text, "Tone & Genre", "Tone")
            ctx["genre"] = _extract_bullet(text, "Tone & Genre", "Genre")
            ctx["setting_sketch"] = _extract_section(text, "Setting Sketch")
            ctx["themes"] = _extract_list(text, "Themes")
            if ctx["premise"]:
                ctx["source"] = str(brief)

    # 3. outline/premise.md
    if not ctx["premise"]:
        pm = project_dir / "outline" / "premise.md"
        if pm.exists():
            text = pm.read_text(encoding="utf-8", errors="replace")
            ctx["premise"] = _extract_section(text, "Premise") or text.strip()[:2000]
            if ctx["premise"]:
                ctx["source"] = str(pm)

    # 4. project.json
    pj = project_dir / "project.json"
    if pj.exists():
        try:
            data = json.loads(pj.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            data = {}
        if not ctx["premise"]:
            ctx["premise"] = str(data.get("premise") or "").strip()
            if ctx["premise"]:
                ctx["source"] = str(pj)
        # Author constraints — carried whenever present, regardless of premise source
        ctx["central_question"] = ctx["central_question"] or str(data.get("central_question") or "")
        ctx["genre"] = ctx["genre"] or str(data.get("genre") or "")
        ctx["register"] = str(data.get("register") or "")
        ctx["series"] = str(data.get("series") or "")
        directives = data.get("author_directives") or []
        if isinstance(directives, str):
            directives = [directives]
        ctx["author_directives"] = [str(d) for d in directives if str(d).strip()]

    return ctx


def _extract_section(text: str, heading: str) -> str:
    """Return the body of a '## Heading' markdown section (empty string if absent)."""
    pattern = re.compile(
        r"^#{1,4}\s*" + re.escape(heading) + r"\s*$(.*?)(?=^#{1,4}\s|\Z)",
        re.M | re.S | re.I,
    )
    m = pattern.search(text)
    if not m:
        return ""
    return m.group(1).strip()


def _extract_bullet(text: str, section: str, label: str) -> str:
    """Return the value of a '- **Label**: value' bullet inside a section."""
    body = _extract_section(text, section)
    if not body:
        return ""
    m = re.search(r"^-\s*\*\*" + re.escape(label) + r"\*\*\s*:\s*(.+)$", body, re.M | re.I)
    return m.group(1).strip() if m else ""


def _extract_list(text: str, heading: str) -> list[str]:
    """Return bullet items under a '## Heading' as a list of strings."""
    body = _extract_section(text, heading)
    if not body:
        return []
    out = []
    for line in body.splitlines():
        m = re.match(r"^-\s+(.+)$", line.strip())
        if m:
            out.append(m.group(1).strip())
    return out


def load_domain_template(domain_name: str, templates_dir: Optional[Path] = None) -> str:
    """Load the per-domain prompt template.

    Templates live in templates/world-domains/<domain>.md and carry no
    series-specific content — the world context comes from the project.
    Falls back to the framework skeleton section when no template file exists.
    """
    base = Path(templates_dir) if templates_dir else DOMAIN_TEMPLATES_DIR
    p = base / f"{domain_name}.md"
    if p.exists():
        return p.read_text(encoding="utf-8", errors="replace")
    return ""


def build_generation_prompt(
    domain_name: str,
    domain_data: dict,
    rag_passages: list[dict],
    fiction_passages: list[dict],
    project_name: str,
    existing_files: list[str],
    context: Optional[dict] = None,
    domain_template: str = "",
) -> str:
    """Assemble the generation prompt for a single domain.

    The prompt includes:
    - The project premise and author constraints (project context)
    - The per-domain template (templates/world-domains/<domain>.md)
    - The framework skeleton's domain section as structural guidance
    - RAG-retrieved passages from the worldbuilding collection as grounding
    - Optional fiction/craft passages from loom-rag.db
    - Instructions for structured markdown with frontmatter, cross-domain
      wikilinks, and an Open Questions section
    """
    ctx = context or {}
    # Domain guidance from framework
    domain_section = domain_data.get("raw_text", "")
    domain_title = domain_data.get("title", domain_name)
    domain_desc = domain_data.get("description", "")
    domain_prompts = "\n".join(f"- {p}" for p in domain_data.get("prompts", []))

    # RAG grounding passages
    rag_block = ""
    if rag_passages:
        parts = []
        for i, p in enumerate(rag_passages[:5]):
            title = p.get("title", "")
            text = p.get("text", "")[:600]
            tier = p.get("retrieval_tier", "")
            parts.append(f"**Passage {i+1}** ({title}, {tier}):\n{text}")
        rag_block = "\n\n".join(parts)
    else:
        rag_block = "(No worldbuilding RAG passages retrieved — use the framework prompts as guidance.)"

    # Fiction/craft passages
    fiction_block = ""
    if fiction_passages:
        parts = []
        for i, p in enumerate(fiction_passages[:3]):
            title = p.get("title", "")
            author = p.get("author", "")
            excerpt = p.get("excerpt", p.get("text", ""))[:400]
            parts.append(f"**Fiction passage {i+1}** ({title} / {author}):\n{excerpt}")
        fiction_block = "\n\n".join(parts)
    else:
        fiction_block = "(No fiction passages retrieved.)"

    # Existing files in this domain (for context / cross-referencing)
    existing_block = ""
    if existing_files:
        existing_block = "Existing files in this domain:\n" + "\n".join(f"- {f}" for f in existing_files)
    else:
        existing_block = "(No existing files in this domain — this is a fresh generation.)"

    # Project context — the world this content belongs to
    premise = ctx.get("premise") or ""
    world_context_parts = [
        f'You are generating content for the world bible of the story project "{project_name}".',
    ]
    if premise:
        world_context_parts.append(f"\nPremise:\n{premise}")
    else:
        world_context_parts.append(
            "\nNo premise has been defined for this project yet. Establish the world "
            "from the domain prompts below, and make the specific choices rather "
            "than describing them generically."
        )

    meta_lines = []
    for label, key in (("Series", "series"), ("Genre", "genre"), ("Register", "register"),
                       ("Central question", "central_question")):
        val = ctx.get(key)
        if val:
            meta_lines.append(f"- **{label}**: {val}")
    if ctx.get("tone"):
        meta_lines.append(f"- **Tone**: {ctx['tone']}")
    if ctx.get("setting_sketch"):
        meta_lines.append(f"- **Setting**: {ctx['setting_sketch']}")
    if meta_lines:
        world_context_parts.append("\n" + "\n".join(meta_lines))

    if ctx.get("author_directives"):
        world_context_parts.append(
            "\n### AUTHOR DIRECTIVES (must be honored)\n"
            + "\n".join(f"- {d}" for d in ctx["author_directives"])
        )

    if ctx.get("themes"):
        world_context_parts.append(
            "\n### Themes\n" + "\n".join(f"- {t}" for t in ctx["themes"])
        )

    world_context = "\n".join(world_context_parts)

    # Domain guidance: prefer the per-domain template, fall back to the framework section
    if domain_template:
        domain_guidance = domain_template
    else:
        domain_guidance = domain_section

    prompt = f"""You are a worldbuilding expert generating content for a fictional world.

## WORLD CONTEXT

{world_context}

## DOMAIN: {domain_title}

{domain_desc}

### Framework prompts to address:

{domain_prompts}

### Domain guidance:

{domain_guidance}

## WORLDBUILDING RAG GROUNDING — passages from worldbuilding craft books

{rag_block}

## FICTION/CRAFT GROUNDING — passages from the ebook corpus

{fiction_block}

## EXISTING DOMAIN FILES

{existing_block}

## GENERATION TASK

Write the world bible content for the **{domain_name}** domain.

Target: ~600-1000 words of substantive worldbuilding content.

Output format:
1. Start with YAML frontmatter:
   ---
   title: "<descriptive title>"
   domain: {domain_name}
   status: in-development
   updated: {get_today()}
   ---

2. Write structured markdown with clear section headings (##, ###).

3. Use Obsidian-style wikilinks for cross-domain references:
   - [[characters/<name>]] for character references
   - [[magic/<system>]] for magic system references
   - [[geography/<location>]] for location references
   - [[collapse/<event>]] for historical events
   - Use the domain/subdirectory/file-slug pattern

4. End with an "## Open Questions" section listing 3-5 unresolved questions
   that need further development or decision-making.

5. The content must be specific to THIS world as described in the WORLD CONTEXT
   above — not generic worldbuilding advice. Ground it in the established
   premise, its lore, and any author directives given.

6. Where the domain has subdomains (e.g. magic has "foundations", "types",
   "magic and society", "magic and religion"), address each subsection.

7. Write with a researcher's voice — precise, analytical, but engaged with
   the material. This is a working document, not prose fiction.

Write the world bible content now:"""

    return prompt


def get_today() -> str:
    """Return today's date as YYYY-MM-DD."""
    from datetime import date
    return date.today().isoformat()


def generate_content(prompt: str, max_tokens: int = 4096, timeout: int = 300,
                     model: str | None = None) -> str:
    """Call the generation endpoint to produce world bible content.

    `model` overrides GEN_MODEL for this call. Callers (a Syntaxis chain, or
    a human) can therefore pin the model class without editing config. When
    omitted, GEN_MODEL from loom-config.json is used, exactly as before.
    """
    payload = {
        "model": model or GEN_MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": max_tokens,
        "temperature": 0.7,
    }
    try:
        resp = requests.post(GEN_URL, json=payload, timeout=timeout)
    except requests.exceptions.ConnectionError as e:
        raise WorldbuildError(f"Cannot connect to polly-router at {GEN_URL}: {e}")
    resp.raise_for_status()
    data = resp.json()
    choices = data.get("choices", [])
    if not choices or "message" not in choices[0]:
        raise WorldbuildError(f"polly-router response malformed: {str(data)[:300]}")
    content = choices[0]["message"].get("content", "").strip()
    if not content:
        reasoning = choices[0]["message"].get("reasoning_content", "")
        raise WorldbuildError(
            f"polly-router returned empty content. "
            f"Reasoning had {len(reasoning)} chars. "
            f"finish_reason={choices[0].get('finish_reason', '?')}"
        )
    return content


def write_domain_file(wb_dir: Path, domain_name: str, content: str, force: bool = False) -> Path:
    """Write generated content to the world bible directory.

    Files go into domain subdirectories: world-bible/magic/generated-01.md
    If the file already exists and force=False, skip it.
    """
    domain_subdir = DOMAIN_DIRS.get(domain_name, domain_name)
    target_dir = wb_dir / domain_subdir
    target_dir.mkdir(parents=True, exist_ok=True)

    # Extract title from frontmatter to generate a slug
    title_match = re.search(r'^title:\s*["\']?(.+?)["\']?\s*$', content, re.M)
    if title_match:
        title = title_match.group(1).strip()
        slug = slugify(title)
    else:
        slug = f"generated-{domain_name}"

    filename = f"{slug}.md"
    target = target_dir / filename

    if target.exists() and not force:
        log(f"  File exists: {target} (use --force to overwrite)")
        return target

    target.write_text(content + "\n", encoding="utf-8")
    return target


def slugify(text: str) -> str:
    s = text.lower().strip()
    s = re.sub(r"[^\w\s-]", "", s)
    s = re.sub(r"[\s_]+", "-", s)
    return re.sub(r"-+", "-", s).strip("-") or "untitled"


def list_existing_domain_files(wb_dir: Path, domain_name: str) -> list[str]:
    """List existing markdown files in a domain subdirectory."""
    domain_subdir = DOMAIN_DIRS.get(domain_name, domain_name)
    target_dir = wb_dir / domain_subdir
    if not target_dir.exists():
        return []

    files = []
    for p in sorted(target_dir.glob("*.md")):
        if p.name == "README.md" or "template" in p.name.lower():
            continue
        files.append(f"{domain_subdir}/{p.name}")
    return files


def run_single_domain(
    domain_name: str,
    domain_data: dict,
    project_dir: Path,
    project_name: str,
    wb_dir: Optional[Path],
    dry_run: bool,
    force: bool,
    use_incisive: bool,
    context: Optional[dict] = None,
    domain_template: str = "",
    gen_model: Optional[str] = None,
) -> bool:
    """Generate content for a single domain. Returns True on success.

    `gen_model` pins the generation model for this domain; when None the
    configured GEN_MODEL is used.
    """
    log(f"\n[domain: {domain_name}]")

    # Build RAG query from domain prompts
    domain_title = domain_data.get("title", domain_name)
    domain_desc = domain_data.get("description", "")
    prompts_text = " ".join(domain_data.get("prompts", [])[:3])
    rag_query = f"{domain_title} {domain_desc[:100]} {prompts_text[:200]}"

    # Query worldbuilding RAG collection
    log(f"  Querying worldbuilding RAG...")
    rag_passages = query_knowledge_skill(rag_query, collection="worldbuilding", top_k=5)
    log(f"  Retrieved {len(rag_passages)} worldbuilding passages")

    # Optionally query loom-rag.db for fiction/craft passages
    fiction_passages = []
    if use_incisive:
        log(f"  Querying Loom corpus (incisive)...")
        fiction_passages = query_incisive(rag_query, top_k=3)
        log(f"  Retrieved {len(fiction_passages)} fiction passages")

    # List existing files in this domain
    existing_files = []
    if wb_dir:
        existing_files = list_existing_domain_files(wb_dir, domain_name)

    # Build prompt
    prompt = build_generation_prompt(
        domain_name, domain_data, rag_passages, fiction_passages, project_name,
        existing_files, context=context, domain_template=domain_template,
    )

    if dry_run:
        log(f"  [dry-run] Prompt assembled ({len(prompt)} chars)")
        print(prompt)
        return True

    # Generate
    log(f"  Generating via polly-router ({gen_model or GEN_MODEL})...")
    try:
        content = generate_content(prompt, model=gen_model)
    except WorldbuildError as e:
        log(f"  [error] Generation failed: {e}")
        return False

    word_count = len(re.findall(r"\b\w+\b", content))
    log(f"  Generated {word_count} words")

    # Write to disk
    if wb_dir:
        existed_before = (wb_dir / DOMAIN_DIRS.get(domain_name, domain_name)).exists()
        target = write_domain_file(wb_dir, domain_name, content, force=force)
        if target.exists() and not force and existed_before:
            log(f"  Skipped (exists): {target}")
        else:
            log(f"  Written: {target}")
    else:
        log(f"  [warning] No world bible directory found — printing to stdout")
        print(content)

    return True


def main():
    parser = argparse.ArgumentParser(
        description="Generate world bible content through polly-router using the worldbuilding framework."
    )
    parser.add_argument("--project", required=True, help="Story project slug (e.g. quarry)")
    parser.add_argument("--domain", help="Specific domain to generate (e.g. magic, geography)")
    parser.add_argument("--all", action="store_true", help="Generate all domains in the framework")
    parser.add_argument("--world-bible-dir", help="Explicit path to world bible output directory")
    parser.add_argument("--premise", help="Explicit path to a premise file (overrides project metadata)")
    parser.add_argument("--domain-templates-dir", help="Directory of per-domain prompt templates "
                                                        f"(default: {DOMAIN_TEMPLATES_DIR})")
    parser.add_argument("--list-domains", action="store_true",
                        help="Print available world bible domain keys and exit")
    parser.add_argument("--dry-run", action="store_true", help="Print prompt without generating")
    parser.add_argument("--force", action="store_true", help="Overwrite existing domain files")
    parser.add_argument("--model", default=None,
                        help="Override the generation model for this run "
                             "(default: generation_model from loom-config.json)")
    parser.add_argument("--no-incisive", action="store_true", help="Skip loom-rag.db fiction passage search")
    args = parser.parse_args()

    if not args.domain and not args.all and not args.list_domains:
        print("Error: --domain <name>, --all, or --list-domains required", file=sys.stderr)
        sys.exit(1)

    # Check vault mount
    ok, msg = check_vault_mount()
    if not ok:
        log(f"Warning: {msg}")

    # Find project
    try:
        project_dir = _find_project(args.project)
    except FileNotFoundError as e:
        log(f"Error: {e}")
        sys.exit(1)

    project_name = project_dir.name
    log(f"Project: {project_name} ({project_dir})")

    # Parse framework
    log(f"Loading framework: {FRAMEWORK_PATH}")
    try:
        domains = parse_framework(FRAMEWORK_PATH)
    except WorldbuildError as e:
        log(f"Error: {e}")
        sys.exit(1)
    log(f"Framework loaded: {len(domains)} domains — {', '.join(domains.keys())}")

    # --list-domains: print available domain keys, one per line, and exit.
    # The conductor's list_world_domains action uses this so the model can pick a
    # valid --domain value instead of guessing.
    if args.list_domains:
        for key in domains.keys():
            print(key)
        return 0

    # Determine which domains to generate
    if args.all:
        target_domains = list(domains.keys())
    elif args.domain:
        domain_key = normalise_domain_name(args.domain)
        if domain_key not in domains:
            log(f"Error: domain '{args.domain}' not found in framework. Available: {', '.join(domains.keys())}")
            sys.exit(1)
        target_domains = [domain_key]
    else:
        target_domains = []

    # Discover world bible directory
    wb_dir = discover_world_bible_dir(project_dir, args.world_bible_dir)
    if wb_dir:
        log(f"World bible directory: {wb_dir}")
    else:
        log("No world bible directory found — will print to stdout")
        if not args.dry_run and not args.world_bible_dir:
            log("(Use --world-bible-dir to specify an output location)")

    # Resolve the world context (premise + author constraints) for this project
    context = resolve_project_context(project_dir, args.premise)
    log(f"Premise source: {context.get('source') or 'none found'}")
    if context.get("premise"):
        log(f"Premise: {context['premise'][:120]}{'…' if len(context['premise']) > 120 else ''}")
    if context.get("author_directives"):
        log(f"Author directives: {len(context['author_directives'])}")

    # Domain templates (per-domain prompts, no series-specific content)
    tpl_dir = Path(args.domain_templates_dir).expanduser() if args.domain_templates_dir else DOMAIN_TEMPLATES_DIR

    # Process each domain
    success_count = 0
    fail_count = 0
    for domain_name in target_domains:
        domain_data = domains[domain_name]
        domain_template = load_domain_template(domain_name, tpl_dir)
        if not domain_template:
            log(f"  [warn] No domain template at {tpl_dir / (domain_name + '.md')} — using framework section")
        try:
            ok = run_single_domain(
                domain_name, domain_data, project_dir, project_name,
                wb_dir, args.dry_run, args.force, not args.no_incisive,
                context=context, domain_template=domain_template,
                gen_model=args.model,
            )
            if ok:
                success_count += 1
            else:
                fail_count += 1
        except Exception as e:
            log(f"  [error] {domain_name}: {e}")
            import traceback
            traceback.print_exc(file=sys.stderr)
            fail_count += 1

    # Summary
    log(f"\nDone: {success_count} succeeded, {fail_count} failed, {len(target_domains)} total")
    return 0 if fail_count == 0 else 1


if __name__ == "__main__":
    sys.exit(main())