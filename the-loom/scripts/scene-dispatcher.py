#!/usr/bin/env python3
"""
The Loom — Scene Dispatcher.

Assembles context for a specific scene from multiple sources:
1. Story-tracker state (characters, settings, outline, prior scenes)
2. Loom Incisive corpus search (passages relevant to the scene's themes/setting)
3. Creative-prose pack patterns (craft constraints for the generation)
4. Craft lessons from the Loom

Then generates a scene draft via Muse Glimmer and writes it to the project's
scenes/ directory as a structured markdown file.

Usage:
    python3 scene-dispatcher.py --project the-underlight --scene 1
    python3 scene-dispatcher.py --project the-underlight --scene 3 --words 2000
    python3 scene-dispatcher.py --project the-underlight --scene 1 --dry-run

The dispatcher:
1. Runs story-tracker.py to get current story state.
2. Extracts the target scene's arc beat, POV character, and setting.
3. Queries Incisive for corpus passages matching the scene's emotional/thematic content.
4. Loads relevant creative-prose pack patterns.
5. Assembles a generation prompt with all context.
6. Calls Muse Glimmer to generate the scene.
7. Writes the scene to scenes/NN-slug.md with frontmatter.
8. Updates the outline scene table status to "draft".
"""

import argparse
import json
import os
import re
import subprocess
import sys
from datetime import date
from pathlib import Path
from typing import Optional

import requests

from loom_config import find_project as _find_project, check_vault_mount, load_config, get_stories_base
from dup_check import check_for_duplication, check_intra_scene_repetition
from craft_lessons_lib import (
    format_lesson_for_prompt,
    load_lessons_from_file,
    parse_lessons,
)

# Paths
SCRIPTS_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SCRIPTS_DIR.parent
SYNTAXIS_DIR = Path.home() / ".openclaw" / "workspace" / "projects" / "syntaxis"
INCISIVE = SCRIPTS_DIR / "incisive.py"
PYTHON = "/Library/Frameworks/Python.framework/Versions/3.11/bin/python3"

# Load config for configurable paths
_cfg = load_config()
CRAFT_FILE = Path(_cfg.get("craft_lessons_file", str(PROJECT_DIR / "craft-lessons.md")))
GEN_URL = _cfg.get("generation_url", "http://localhost:4211/v1/chat/completions")
GEN_MODEL = _cfg.get("generation_model", "muse-glimmer-30b")
PROSE_PACK_DIR = Path(_cfg.get("syntaxis_packs_dir", str(SYNTAXIS_DIR / "packs"))) / "creative-prose" / "patterns"


# Opening techniques for rotation across scenes.
# The scene number modulo len(OPENING_TECHNIQUES) selects the technique.
OPENING_TECHNIQUES = [
    "concrete sensory image in the setting — but NOT smell or air quality if either was used in the previous two scenes",
    "action — the POV character is already doing something when the scene begins",
    "dialogue — a line of speech that drops the reader into the middle of a moment",
    "detail that implies — an object or detail that tells the reader what's happening without stating it directly",
    "character interiority — the POV character's thought, perception, or emotional state",
    "mid-scene entry — start at the point of conflict, skip the arrival and settling-in",
]

# Structural templates for scene-level variation.
# Rotated by scene number to prevent every scene following the same shape.
STRUCTURE_TEMPLATES = [
    "atmosphere → action → atmosphere (settle, disrupt, resonate)",
    "action → confrontation → reflection (start moving, clash, sit with it)",
    "confrontation → atmosphere (start at the flashpoint, then pull back to setting)",
    "linear escalation (build intensity steadily, no settling beat, end at peak)",
    "parallel threads (interleave two concerns, converge at the turn)",
    " compressed time (cover more ground, use summary-to-scene zooming)",
]

# Closing image techniques for rotation.
# Prevents every scene ending with stones/silence/watching.
CLOSING_TECHNIQUES = [
    "end on a line of dialogue that lands differently after what came before",
    "end on action — a character walking away or doing something decisive",
    "end on an external landscape image — not the same setting as the scene's interior",
    "end on another character's reaction or observation of the POV character",
    "end on a concrete object or detail that carries the scene's emotional weight",
    "end on a time-skip beat — a short jump forward that reframes the scene",
]

# Sensory images that are BANNED because they appear in scenes 1-8.
# The model must find fresh sensory vocabulary, not reach for these.
BANNED_SENSORY_IMAGES = [
    "metallic tang", "throat ache", "dry enough to make", "sharp tang that scraped",
    "hum in bones", "giant sleeping heart", "fine hairs on arms", "pressure behind eyes",
    "smooth as river ice", "warmth spreading from fingertips", "blood flowing through frozen veins",
    "cables like veins in a leaf", "dessicated vines", "hollow whispers on tiles",
    "the sound went in and stayed", "a shade brighter now, a little more aware",
    "silence no longer felt empty", "felt observed, watched", "cold of ancient metal",
    "pine smoke and dried herbs", "scholar's precision", "scholar's soft tread",
]

# Thematic exposition budget: the "ate vs. held" question can only be
# explicitly stated in these scenes. Others must embody it in action/subtext.
THEMATIC_EXPOSITION_SCENES = {1, 2, 6}  # Setup, first debate, climax debate

# Council scene dramatic functions — prevents every council scene
# following the same debate-deferral template.
COUNCIL_DRAMATIC_FUNCTIONS = {
    2: "establish the debate — positions are staked out, no resolution",
    3: "escalation — new evidence or a new threat shifts the argument, alliances fracture",
    6: "climax — a decision is forced, not deferred. Someone acts unilaterally or the council breaks.",
}


class DispatcherError(Exception):
    pass


# Banned phrases that recur across Muse Glimmer's defaults for fiction.
_BANNED_PHRASES = [
    "silence is not", "silence was not", "not a lack",
    "the day folds", "the ordinary holds",
    "room with the door open", "shade brighter",
    "a sense of something awakening", "a sense of something hidden",
    "something that she had never understood before",
    "the symbols glowing softly",
]


def assess_scene(draft_text: str) -> list[str]:
    """Assess a scene draft against craft criteria.

    Adapted from daily.py's assess_draft for prose fiction (not form-rotation).
    Checks sentence rhythm, paragraph-level repetition (delegated to
    check_intra_scene_repetition but also catches thought tags and banned
    phrases), and dialogue structure.

    Returns a list of issue strings. Empty list = passed.
    """
    issues = []
    body = re.sub(r'^---\n.*?\n---\n', '', draft_text, flags=re.DOTALL).strip()

    # 1. Sentence length variation — rhythm check.
    sentences = [s.strip() for s in re.split(r'[.!?]', body) if len(s.strip()) > 3]
    lengths = [len(s.split()) for s in sentences]
    if lengths:
        if min(lengths) > 12:
            issues.append("No short sentences (all > 12 words) — rhythm is monotonous")
        if max(lengths) < 20:
            issues.append("No medium-long sentences (all < 20 words) — no flowing passages")
    else:
        issues.append("Could not extract sentences — draft may be malformed")

    # 2. Thought tags — should use free indirect discourse, not explicit tags.
    thought_tags = re.findall(r'\b(she thought|he thought|she wondered|he wondered|she realized|he realized)\b', body, re.I)
    if thought_tags:
        issues.append(f"Thought tags detected ({len(thought_tags)}): use free indirect discourse instead")

    # 3. Banned phrase check — Muse Glimmer defaults that recur across scenes.
    for phrase in _BANNED_PHRASES:
        if phrase in body.lower():
            issues.append(f"Banned phrase used: '{phrase}'")

    # 4. Dialogue check — if the scene has dialogue, check for action beats.
    dialogue_lines = len(re.findall(r'["\'][^"\']{5,}["\']', body))
    if dialogue_lines >= 3:
        has_action_beat = bool(re.search(r'["\'][^"\']*["\']\s*\n[^"\'\n]{20,}', body))
        if not has_action_beat:
            issues.append("Dialogue present but no action beats between lines — talking heads")

    # 5. Sensory diversity — flag if every paragraph opens with the same sense.
    # Common Muse Glimmer default: opening with smell or air quality.
    paras = [p.strip() for p in body.split("\n\n") if p.strip()]
    sensory_opens = []
    for p in paras[:5]:
        lower = p[:50].lower()
        if any(w in lower for w in ["smell", "scent", "odor", "air tasted", "air was"]):
            sensory_opens.append("smell/air")
        elif any(w in lower for w in ["light", "glow", "flicker", "shadow"]):
            sensory_opens.append("sight")
        elif any(w in lower for w in ["sound", "echo", "creak", "hum", "silence"]):
            sensory_opens.append("sound")
        elif any(w in lower for w in ["cold", "warm", "heat", "chill", "cool"]):
            sensory_opens.append("temperature")
        elif any(w in lower for w in ["touch", "brush", "finger", "hand", "skin"]):
            sensory_opens.append("touch")
    if len(sensory_opens) >= 3 and len(set(sensory_opens)) == 1:
        issues.append(f"First {len(sensory_opens)} paragraphs all open with the same sensory mode ({sensory_opens[0]}) — diversify")

    return issues


def split_prompt(prompt: str, marker: str = "## GENERATION TASK") -> tuple[str, str]:
    """Split a prompt into system context and user instruction at the given marker."""
    idx = prompt.find(marker)
    if idx == -1:
        return "", prompt
    return prompt[:idx].strip(), prompt[idx:].strip()


def slugify(text: str) -> str:
    s = text.lower().strip()
    s = re.sub(r"[^\w\s-]", "", s)
    s = re.sub(r"[\s_]+", "-", s)
    return re.sub(r"-+", "-", s).strip("-") or "untitled"


def run_story_tracker(project_slug: str, scene_num: int) -> dict:
    """Run story-tracker.py and return parsed JSON output."""
    # Find the project directory first so we can pass --dir to story-tracker
    try:
        project_dir = _find_project(project_slug)
    except FileNotFoundError as e:
        raise DispatcherError(str(e))
    cmd = [PYTHON, str(SCRIPTS_DIR / "story-tracker.py"),
           "--dir", str(project_dir), "--scene", str(scene_num), "--json"]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    except subprocess.TimeoutExpired:
        raise DispatcherError("story-tracker.py timed out")
    if result.returncode != 0:
        raise DispatcherError(f"story-tracker.py failed: {result.stderr[:500]}")
    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError as e:
        raise DispatcherError(f"Could not parse story-tracker output: {e}")


def run_incisive(query: str, top_k: int = 5) -> list[dict]:
    """Query the Loom corpus via incisive.py."""
    cmd = [PYTHON, str(INCISIVE), query, "--json", "--top-k", str(top_k), "--excerpt", "500"]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    except subprocess.TimeoutExpired:
        print(f"[warning] incisive.py timed out for query: {query}", file=sys.stderr)
        return []
    if result.returncode != 0:
        print(f"[warning] incisive.py failed: {result.stderr[:300]}", file=sys.stderr)
        return []
    try:
        data = json.loads(result.stdout)
        return data if isinstance(data, list) else []
    except json.JSONDecodeError:
        return []


def load_pack_patterns(pattern_ids: list[str]) -> str:
    """Load creative-prose pack pattern bodies and return as assembled text."""
    parts = []
    for pid in pattern_ids:
        pfile = PROSE_PACK_DIR / f"{pid}.json"
        if not pfile.exists():
            continue
        try:
            data = json.loads(pfile.read_text(encoding="utf-8"))
            body = data.get("body", "")
            if body:
                parts.append(f"### Craft Pattern: {data.get('name', pid)}\n\n{body}")
        except Exception:
            continue
    return "\n\n---\n\n".join(parts)


def load_fiction_exemplars(max_lessons: int = 3) -> str:
    """Load active fiction exemplars — techniques demonstrated in real passages.

    These are worked examples, not rules. A rule tells the model what to do;
    an exemplar shows it. Passing a couple of real sentences from real books
    gives the model something to imitate, which the abstract lessons cannot.
    """
    path = Path(__file__).resolve().parent.parent / "fiction-exemplars.md"
    lessons = load_lessons_from_file(path)
    if not lessons:
        return ""
    blocks = []
    for lesson in lessons[:max_lessons]:
        lines = [f"### {lesson['date']} — {lesson['title']}"]
        if lesson.get("passage"):
            lines.append(f"**Example**: {lesson['passage']}")
        if lesson.get("lesson"):
            lines.append(f"**Why it works**: {lesson['lesson']}")
        if lesson.get("application"):
            lines.append(f"**Apply it when**: {lesson['application']}")
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks)


def load_craft_lessons() -> str:
    """Load active craft lessons from the Loom's craft-lessons.md.

    This used to cut the Active Lessons section at the first `\n## `, which is
    the first LESSON heading -- so it always loaded an empty string and scene
    generation ran with no craft lessons at all. It now parses the section
    properly and renders each lesson as a compact block.

    Returns the rendered lesson blocks, or a short note if none are active.
    """
    lessons = load_lessons_from_file(CRAFT_FILE)
    if not lessons:
        return "(No active craft lessons yet.)"
    return "\n\n".join(format_lesson_for_prompt(l) for l in lessons)


def select_pack_patterns(scene: dict, story_state: dict) -> list[str]:
    """Select which creative-prose patterns are most relevant for this scene."""
    patterns = ["narrative-voice", "scene-construction", "prose-style"]

    # Always include character-interiority if there's a POV character
    if scene.get("pov") and scene["pov"] not in ("(unspecified)", "", "—"):
        patterns.append("character-interiority")

    # Include dialogue-craft if the scene likely has dialogue (most do)
    patterns.append("dialogue-craft")

    # Include pacing-tension for any scene with conflict, debate, or rising action
    arc_beat = (scene.get("arc_beat") or "").lower()
    if any(w in arc_beat for w in ["climax", "confrontation", "turn", "reversal", "plot point", "inciting", "rising action", "debate", "conflict", "argument", "council", "discovery", "midpoint"]):
        patterns.append("pacing-tension")

    # Include thematic-resonance for setup/resolution beats
    if any(w in arc_beat for w in ["resolution", "setup", "theme", "inciting", "midpoint"]):
        patterns.append("thematic-resonance")

    # Dedupe while preserving order
    seen = set()
    result = []
    for p in patterns:
        if p not in seen:
            seen.add(p)
            result.append(p)
    return result


def load_world_bible_context(story_state: dict, scene: dict, max_entries: int = 5, max_words: int = 3000) -> str:
    """Select and format the most relevant world bible passages for a scene.

    Matches scene attributes (POV character, setting, arc beat) to world bible
    domains and entries. Returns a formatted string of the top matches, capped
    at max_words to avoid overflowing the context window.

    Returns empty string if no world bible entries exist (backward-compatible).
    """
    world_bible = story_state.get("world_bible", [])
    if not world_bible:
        return ""

    pov = (scene.get("pov") or "").lower().strip()
    setting = (scene.get("setting") or "").lower().strip()
    arc_beat = (scene.get("arc_beat") or "").lower().strip()

    # Build relevance scores for each entry
    scored = []
    for entry in world_bible:
        score = 0
        name = entry.get("name", "").lower()
        domain = entry.get("domain", "").lower()
        text = entry.get("text", "").lower()
        body = entry.get("body", "").lower()
        file_path = entry.get("file", "").lower()

        # Match POV character name
        if pov and pov != "(unspecified)":
            # Character name match in file path, name, or text
            pov_slug = pov.replace(" ", "-")
            if pov_slug in file_path or pov in name:
                score += 10
            elif pov in text[:500]:
                score += 5
            # Domain match: characters domain
            if domain == "characters":
                score += 2

        # Match setting
        if setting and setting != "(unspecified)":
            setting_slug = setting.replace(" ", "-")
            if setting_slug in file_path or setting in name:
                score += 10
            elif setting in text[:500]:
                score += 5
            # Domain matches for settings
            if domain in ("geography", "technology"):
                score += 2

        # Match arc beat keywords to domains
        if arc_beat:
            # Collapse/climax beats → collapse domain
            if any(w in arc_beat for w in ["climax", "collapse", "catastrophe", "dying", "destruction"]):
                if domain == "collapse":
                    score += 5
            # Setup/inciting beats → history, societies, culture
            if any(w in arc_beat for w in ["setup", "inciting", "introduction", "ordinary"]):
                if domain in ("history", "societies", "culture"):
                    score += 3
            # Resolution beats → history, myth
            if any(w in arc_beat for w in ["resolution", "ending", "denouement"]):
                if domain in ("history", "myth"):
                    score += 3
            # Magic/supernatural beats
            if any(w in arc_beat for w in ["magic", "touch", "supernatural", "power"]):
                if domain == "magic":
                    score += 5
            # Religion/belief beats
            if any(w in arc_beat for w in ["religion", "belief", "faith", "liturgy"]):
                if domain == "religion":
                    score += 5

        # Always include a small base score so we have fallback content
        score += 1
        scored.append((score, entry))

    # Sort by score descending, take top N
    scored.sort(key=lambda x: x[0], reverse=True)
    top = [e for s, e in scored[:max_entries] if s > 1]

    if not top:
        return ""

    # Format passages, capping at max_words
    parts = []
    total_words = 0
    for entry in top:
        name = entry.get("name", "Unknown")
        domain = entry.get("domain", "(uncategorised)")
        body = entry.get("body", entry.get("text", ""))

        # Truncate body to keep within word cap
        words = re.findall(r"\b\w+\b", body)
        remaining = max_words - total_words
        if remaining <= 0:
            break
        if len(words) > remaining:
            # Truncate at word boundary
            body = " ".join(words[:remaining]) + "..."
            total_words = max_words
        else:
            total_words += len(words)

        parts.append(f"### {name} (domain: {domain})\n\n{body}")

    if not parts:
        return ""

    header = f"({len(top)} world bible entries selected, ~{total_words} words)"
    return header + "\n\n" + "\n\n---\n\n".join(parts)


def build_generation_prompt(
    story_context: str,
    scene: dict,
    corpus_passages: list[dict],
    pack_text: str,
    craft_lessons: str,
    target_words: int,
    world_bible_context: str = "",
    opening_technique: str | None = None,
    fiction_exemplars: str = "",
) -> str:
    """Assemble the full generation prompt for Muse Glimmer.

    If opening_technique is None, it is selected by rotating OPENING_TECHNIQUES
    based on the scene number.
    """
    # Select opening technique if not explicitly provided
    if opening_technique is None:
        scene_num = scene.get("scene_num", 1)
        opening_technique = OPENING_TECHNIQUES[scene_num % len(OPENING_TECHNIQUES)]

    # Select structural template and closing technique by scene number rotation
    scene_num = scene.get("scene_num", 1)
    structure_template = STRUCTURE_TEMPLATES[scene_num % len(STRUCTURE_TEMPLATES)]
    closing_technique = CLOSING_TECHNIQUES[scene_num % len(CLOSING_TECHNIQUES)]

    # Build banned sensory images list for the prompt
    banned_list = "; ".join(BANNED_SENSORY_IMAGES[:12])

    # Thematic exposition budget: only allow explicit "ate vs held" in certain scenes
    arc_beat = (scene.get("arc_beat") or "").lower()
    is_council = "council" in arc_beat or "debate" in arc_beat or "argument" in arc_beat
    council_function = COUNCIL_DRAMATIC_FUNCTIONS.get(scene_num, "")
    if is_council and not council_function:
        council_function = "vary the debate structure — do not follow the same pattern as prior council scenes"

    # Thematic exposition rule
    if scene_num in THEMATIC_EXPOSITION_SCENES:
        thematic_rule = "The central thematic question (did the machines eat memory or hold it?) may be stated explicitly in this scene."
    else:
        thematic_rule = "Do NOT explicitly state the thematic question about whether machines ate or held memory. The reader already knows this question — embody it through action, subtext, or character behaviour, not exposition."

    # Format corpus passages
    passage_block = ""
    if corpus_passages:
        parts = []
        for i, p in enumerate(corpus_passages[:5]):
            title = p.get("title", "")
            author = p.get("author", "")
            excerpt = p.get("excerpt", p.get("text", ""))[:500]
            parts.append(f"Passage {i+1} ({title} / {author}):\n{excerpt}")
        passage_block = "\n\n".join(parts)
    else:
        passage_block = "(No corpus passages retrieved — write from story context alone.)"

    # Format craft lessons (short)
    lessons_block = craft_lessons[:1500] if craft_lessons else "(No active craft lessons yet.)"

    exemplars_block = fiction_exemplars if fiction_exemplars else "(No fiction exemplars yet.)"

    scene_title = scene.get("title", "Scene " + str(scene["scene_num"]))

    prompt = f"""You are a creative writer drafting a scene for a longer work.

## STORY CONTEXT

{story_context}

## WORLD BIBLE — story-specific context

{world_bible_context or '(No world bible context available.)'}

## CORPUS GROUNDING — passages from books that resonate with this scene

{passage_block}

## CRAFT CONSTRAINTS — apply these patterns

{pack_text}

## ACTIVE CRAFT LESSONS

{lessons_block}

## WORKED EXAMPLES — techniques demonstrated in real prose

These are real passages from books in the corpus, chosen because they demonstrate
a technique in action. Use them as models for HOW to execute a technique, not as
content to copy or mention.

{exemplars_block}

## GENERATION TASK

Write scene {scene['scene_num']} — "{scene_title}"

- Arc beat: {scene.get('arc_beat', '(unspecified)')}
- POV: {scene.get('pov', '(unspecified)')}
- Setting: {scene.get('setting', '(unspecified)')}
- Target word count: ~{target_words} words

Scene structure: {structure_template}
Closing technique: {closing_technique}
{f"Council scene function: {council_function}" + chr(10) if council_function else ""}Thematic exposition rule: {thematic_rule}

Hard constraints:
- Write ONLY the scene. No title, no commentary, no chapter heading.
- Begin with: {opening_technique}.
- Do not duplicate sentences, clauses, or distinctive phrases from prior scenes provided in the context above.
- BANNED sensory images (do not use these — they appear in prior scenes): {banned_list}
- Find fresh sensory vocabulary for each scene. Use diverse senses: proprioception, balance, taste (non-metallic), peripheral vision, temperature gradients, texture contrast, spatial acoustics.
- Vary sentence structure from prior scene openings. Do not follow the same syntactic template.
- Establish the POV character's voice and distance in the first paragraph.
- The scene must have want, obstacle, and change.
- End with: {closing_technique}
- Do not repeat closing image patterns from prior scenes (no "silence was no longer empty", no stones "waiting" or "watching", no "shade brighter, a little more aware").
- Use free indirect discourse for the POV character's interiority.
- Let dialogue carry subtext — characters talk around the real subject.
- If this is a council scene, follow the council scene function above — do NOT repeat the same debate-deferral pattern.
- For same-POV, same-setting scenes: the character's relationship to the space has evolved. Reflect that evolution in the sensory palette — do not reset to the same baseline.
- NEVER mention technology, tools, or the writing process.
- The corpus passages provide texture and rhythm, not content to summarize.
- The world bible context is canonical reference — obey its rules and details.

Write the scene now:"""

    return prompt


def generate_scene(prompt: str, max_tokens: int = 8192, timeout: int = 1200,
                   model: str | None = None) -> tuple[str, dict]:
    """Call Muse Glimmer to generate the scene.

    Returns (scene_text, generation_meta) where generation_meta has:
      - model: str (actual model name from response)
      - prompt_tokens: int | None
      - completion_tokens: int | None
      - total_tokens: int | None
      - generation_time_seconds: float | None
    """
    import time as _time
    t0 = _time.perf_counter()
    system_content, user_content = split_prompt(prompt)
    messages = []
    if system_content:
        messages.append({"role": "system", "content": system_content})
    messages.append({"role": "user", "content": user_content})
    payload = {
        "model": model or GEN_MODEL,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": 0.9,
    }
    try:
        resp = requests.post(GEN_URL, json=payload, timeout=timeout)
    except requests.exceptions.ConnectionError as e:
        raise DispatcherError(f"Cannot connect to Muse Glimmer at {GEN_URL}: {e}")
    elapsed = _time.perf_counter() - t0
    resp.raise_for_status()
    data = resp.json()
    choices = data.get("choices", [])
    if not choices or "message" not in choices[0]:
        raise DispatcherError(f"Muse Glimmer response malformed: {str(data)[:300]}")
    content = choices[0]["message"].get("content", "").strip()
    if not content:
        content = choices[0]["message"].get("reasoning_content", "").strip()
    if not content:
        raise DispatcherError(
            f"Muse Glimmer returned empty content. "
            f"finish_reason={choices[0].get('finish_reason', '?')}"
        )

    # Extract generation metadata from the response.
    # Different backends expose this differently:
    #   - Polly-Router: data["model"], data["usage"], data.get("timings")
    #   - Ollama OpenAI-compat: data["model"], data.get("usage")
    #   - Raw Ollama: data.get("model"), data.get("prompt_eval_count"), etc.
    usage = data.get("usage") or {}
    timings = data.get("timings") or {}

    gen_meta = {
        "model": data.get("model", GEN_MODEL),
        "prompt_tokens": usage.get("prompt_tokens") or usage.get("prompt_eval_count"),
        "completion_tokens": usage.get("completion_tokens") or usage.get("eval_count"),
        "total_tokens": usage.get("total_tokens"),
        "generation_time_seconds": round(elapsed, 2),
    }
    # Some backends report timing in the response directly
    if timings.get("total"):
        gen_meta["generation_time_seconds"] = round(timings["total"], 2)

    return content, gen_meta


def write_scene_file(
    project_dir: Path,
    scene: dict,
    scene_text: str,
    story_context_hash: str,
    gen_meta: dict | None = None,
    opening_technique: str = "",
    pattern_ids: list[str] | None = None,
    assessment: dict | None = None,
) -> Path:
    """Write the generated scene to the project's scenes/ directory."""
    scenes_dir = project_dir / "scenes"
    scenes_dir.mkdir(parents=True, exist_ok=True)

    slug = slugify(scene.get("title", f"scene-{scene['scene_num']}"))
    filename = f"{scene['scene_num']:02d}-{slug}.md"
    scene_path = scenes_dir / filename

    word_count = len(re.findall(r"\b\w+\b", scene_text))

    fm_title = scene.get("title", "Scene " + str(scene["scene_num"]))

    # Build generation metadata lines if available
    gen_lines = ""
    if gen_meta:
        model = gen_meta.get("model", "")
        pt = gen_meta.get("prompt_tokens")
        ct = gen_meta.get("completion_tokens")
        tt = gen_meta.get("total_tokens")
        gtime = gen_meta.get("generation_time_seconds")
        if model:
            gen_lines += f'\ngenerated_by: "{model}"'
        token_count = tt if tt is not None else ct
        if token_count is not None:
            gen_lines += f"\ngeneration_tokens: {token_count}"
        if gtime is not None:
            gen_lines += f"\ngeneration_time_seconds: {gtime}"

    # Build opening technique line if provided
    opening_line = f'\nopening_technique: "{opening_technique}"' if opening_technique else ""

    # Build pack patterns line if provided
    patterns_line = ""
    if pattern_ids:
        patterns_line = "\npack_patterns: [" + ", ".join(pattern_ids) + "]"

    # Build assessment lines if provided
    assessment_lines = ""
    if assessment:
        if assessment.get("passed"):
            assessment_lines = '\nassessment: "PASSED"'
        else:
            issue_count = len(assessment.get("issues", []))
            assessment_lines = f'\nassessment: "ISSUES ({issue_count})"'
            for issue in assessment.get("issues", []):
                # Escape quotes for YAML.
                safe = issue.replace('"', '\\"')
                assessment_lines += f'\n  - "{safe}"'

    frontmatter = f"""---
scene: {scene['scene_num']}
title: "{fm_title}"
status: draft
pov: "{scene.get('pov', '')}"
setting: "{scene.get('setting', '')}"
arc_beat: "{scene.get('arc_beat', '')}"
word_count: {word_count}
created: {date.today().isoformat()}
context_hash: {story_context_hash}{gen_lines}{opening_line}{patterns_line}{assessment_lines}
---

"""

    scene_path.write_text(frontmatter + scene_text + "\n", encoding="utf-8")
    return scene_path


def revise_scene(
    project_dir: Path,
    scene_num: int,
    feedback: str,
    target_words: int = 1500,
    max_tokens: int = 8192,
    timeout: int = 1200,
    model: str | None = None,
) -> tuple[str, dict, Path]:
    """Revise an existing scene using generation feedback.

    Reads the existing scene file, sends it to the generation model with
    a revision prompt, and overwrites the file with the revised text.

    Returns (revised_text, gen_meta, scene_path).
    """
    scenes_dir = project_dir / "scenes"
    if not scenes_dir.exists():
        raise DispatcherError(f"No scenes/ directory in {project_dir}")

    # Find the scene file by number prefix
    scene_files = sorted(scenes_dir.glob(f"{scene_num:02d}-*.md"))
    if not scene_files:
        raise DispatcherError(f"No scene file found for scene {scene_num} in {scenes_dir}")

    scene_path = scene_files[0]
    raw = scene_path.read_text(encoding="utf-8")

    # Extract existing frontmatter
    fm = {}
    body = raw
    if raw.startswith("---"):
        end = raw.find("---", 3)
        if end > 0:
            fm_text = raw[3:end].strip()
            body = raw[end + 3:].strip()
            for line in fm_text.splitlines():
                if ":" in line:
                    k, v = line.split(":", 1)
                    fm[k.strip()] = v.strip().strip('"').strip("'")

    # Build revision prompt
    prompt = f"""You are revising a scene from a longer work.

## REVISION INSTRUCTION

Revise this scene. Keep the voice and style. Address this feedback:

{feedback}

## ANTI-REPETITION CONSTRAINTS

- Do not duplicate sentences, clauses, or distinctive phrases from other scenes in the project.
- If the feedback mentions repetition, actively vary the opening technique and rephrase all duplicated material.
- Do not default to smell or air quality for sensory openings. Vary the sensory mode.

## EXISTING SCENE TEXT

{body}

Write the revised scene now. Output ONLY the scene text, no commentary:"""

    # Split into system/user for better model routing
    rev_system, rev_user = split_prompt(prompt, marker="## REVISION INSTRUCTION")
    rev_messages = []
    if rev_system:
        rev_messages.append({"role": "system", "content": rev_system})
    rev_messages.append({"role": "user", "content": rev_user})

    import time as _time
    t0 = _time.perf_counter()
    rev_payload = {
        "model": model or GEN_MODEL,
        "messages": rev_messages,
        "max_tokens": max_tokens,
        "temperature": 0.9,
    }
    try:
        resp = requests.post(GEN_URL, json=rev_payload, timeout=timeout)
    except requests.exceptions.ConnectionError as e:
        raise DispatcherError(f"Cannot connect to Muse Glimmer at {GEN_URL}: {e}")
    elapsed = _time.perf_counter() - t0
    resp.raise_for_status()
    data = resp.json()
    choices = data.get("choices", [])
    if not choices or "message" not in choices[0]:
        raise DispatcherError(f"Muse Glimmer response malformed: {str(data)[:300]}")
    scene_text = choices[0]["message"].get("content", "").strip()
    if not scene_text:
        scene_text = choices[0]["message"].get("reasoning_content", "").strip()
    if not scene_text:
        raise DispatcherError(
            f"Muse Glimmer returned empty content. "
            f"finish_reason={choices[0].get('finish_reason', '?')}"
        )

    # Extract generation metadata
    usage = data.get("usage") or {}
    timings = data.get("timings") or {}
    gen_meta = {
        "model": data.get("model", GEN_MODEL),
        "prompt_tokens": usage.get("prompt_tokens") or usage.get("prompt_eval_count"),
        "completion_tokens": usage.get("completion_tokens") or usage.get("eval_count"),
        "total_tokens": usage.get("total_tokens"),
        "generation_time_seconds": round(elapsed, 2),
    }
    if timings.get("total"):
        gen_meta["generation_time_seconds"] = round(timings["total"], 2)

    # Overwrite the scene file with revised text, preserving frontmatter
    word_count = len(re.findall(r"\b\w+\b", scene_text))

    # Update word_count in frontmatter, keep everything else
    fm["word_count"] = str(word_count)
    fm["status"] = "revised"

    # Rebuild frontmatter
    fm_lines = []
    for k, v in fm.items():
        if k in ("title", "pov", "setting", "arc_beat", "generated_by"):
            fm_lines.append(f'{k}: "{v}"')
        else:
            fm_lines.append(f"{k}: {v}")

    # Add/update generation metadata in frontmatter
    model = gen_meta.get("model", "")
    tt = gen_meta.get("total_tokens")
    ct = gen_meta.get("completion_tokens")
    gtime = gen_meta.get("generation_time_seconds")
    if model:
        fm_lines.append(f'generated_by: "{model}"')
    token_count = tt if tt is not None else ct
    if token_count is not None:
        fm_lines.append(f"generation_tokens: {token_count}")
    if gtime is not None:
        fm_lines.append(f"generation_time_seconds: {gtime}")

    frontmatter = "---\n" + "\n".join(fm_lines) + "\n---\n\n"
    scene_path.write_text(frontmatter + scene_text + "\n", encoding="utf-8")

    return scene_text, gen_meta, scene_path



def update_outline_status(project_dir: Path, scene_num: int, status: str, word_count: int) -> None:
    """Update the scene status in outline/arc.md scene table."""
    arc_path = project_dir / "outline" / "arc.md"
    if not arc_path.exists():
        return
    text = arc_path.read_text(encoding="utf-8")
    # Find the row for this scene number and update status
    pattern = rf"(\| {scene_num}\s*\|[^|]*\|[^|]*\|[^|]*\|[^|]*\|)\s*\w+\s*(\|[^|]*\|)"
    replacement = rf"\1 {status} \2"
    updated = re.sub(pattern, replacement, text)
    if updated != text:
        arc_path.write_text(updated, encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description="Assemble context and generate a scene draft.")
    parser.add_argument("--project", required=True, help="Project slug")
    parser.add_argument("--scene", type=int, required=True, help="Scene number to generate")
    parser.add_argument("--words", type=int, default=1500, help="Target word count (default: 1500)")
    parser.add_argument("--dry-run", action="store_true", help="Generate but don't write to disk")
    parser.add_argument("--max-tokens", type=int, default=8192, help="Max generation tokens (default: 8192)")
    parser.add_argument(
        "--model",
        type=str,
        default=None,
        help="Generation model override. Pins the model class for this run "
             "(D16: makes a chain step's tier CONTROLLING rather than advisory). "
             "Omit to use generation_model from loom-config.json.",
    )
    parser.add_argument("--no-corpus", action="store_true", help="Skip Loom corpus search")
    parser.add_argument("--no-pack", action="store_true", help="Skip creative-prose pack injection")
    parser.add_argument("--revise", action="store_true", help="Revise an existing scene instead of generating new")
    parser.add_argument("--feedback", type=str, default="", help="Revision feedback (used with --revise)")
    args = parser.parse_args()

    # Check vault mount before proceeding
    ok, msg = check_vault_mount()
    if not ok:
        print(f"Warning: {msg}", file=sys.stderr)

    try:
        # -- Revise path: skip full context assembly, just revise existing scene
        if args.revise:
            if not args.feedback:
                print("Error: --revise requires --feedback", file=sys.stderr)
                return 1
            print(f"[revise] Finding project '{args.project}'...", file=sys.stderr)
            project_dir = _find_project(args.project)
            print(f"[revise] Revising scene {args.scene}...", file=sys.stderr)
            scene_text, gen_meta, scene_path = revise_scene(
                project_dir, args.scene, args.feedback,
                target_words=args.words, max_tokens=args.max_tokens,
                model=args.model,
            )
            actual_words = len(re.findall(r"\b\w+\b", scene_text))
            print(f"  Revised: {actual_words} words", file=sys.stderr)
            print(f"  Model: {gen_meta.get('model', '?')}, "
                  f"tokens: {gen_meta.get('total_tokens') or gen_meta.get('completion_tokens') or '?'}, "
                  f"time: {gen_meta.get('generation_time_seconds', '?')}s", file=sys.stderr)
            print(f"  Saved: {scene_path}", file=sys.stderr)
            print()
            print(scene_text)
            return 0

        # 1. Get story state from story-tracker
        print(f"[1/7] Reading story state for project '{args.project}'...", file=sys.stderr)
        tracker_output = run_story_tracker(args.project, args.scene)
        story_state = tracker_output["project"]
        scene = tracker_output["current_scene"]
        story_context = tracker_output["context"]
        print(f"  Scene #{scene['scene_num']}: {scene['title']} ({scene['status']})", file=sys.stderr)

        # 2. Query Loom corpus for relevant passages
        corpus_passages = []
        if not args.no_corpus:
            print("[2/7] Querying Loom corpus...", file=sys.stderr)
            # Build query from scene arc beat + setting + thematic throughline
            query_parts = []
            if scene.get("arc_beat"):
                query_parts.append(scene["arc_beat"])
            if scene.get("setting"):
                query_parts.append(scene["setting"])
            outline = story_state.get("outline", {})
            if outline.get("thematic_throughline"):
                query_parts.append(outline["thematic_throughline"][:100])
            query = " ".join(query_parts) if query_parts else "literary fiction scene craft"

            corpus_passages = run_incisive(query, top_k=5)
            print(f"  Retrieved {len(corpus_passages)} passages", file=sys.stderr)
        else:
            print("[2/7] Skipping corpus search (--no-corpus)", file=sys.stderr)

        # 3. Load creative-prose pack patterns
        pack_text = ""
        if not args.no_pack:
            print("[3/7] Loading creative-prose pack patterns...", file=sys.stderr)
            pattern_ids = select_pack_patterns(scene, story_state)
            pack_text = load_pack_patterns(pattern_ids)
            print(f"  Loaded {len(pattern_ids)} patterns: {', '.join(pattern_ids)}", file=sys.stderr)
        else:
            print("[3/7] Skipping pack injection (--no-pack)", file=sys.stderr)

        # 4. Load craft lessons and world bible context
        print("[4/7] Loading craft lessons...", file=sys.stderr)
        craft_lessons = load_craft_lessons()
        fiction_exemplars = load_fiction_exemplars()
        print(f"  Loaded {len(craft_lessons)} chars of lessons, {len(fiction_exemplars)} chars of exemplars", file=sys.stderr)
        print("[4/7] Loading world bible context...", file=sys.stderr)
        world_bible_ctx = load_world_bible_context(story_state, scene)
        if world_bible_ctx:
            wb_words = len(re.findall(r"\b\w+\b", world_bible_ctx))
            print(f"  Loaded world bible context ({wb_words} words)", file=sys.stderr)
        else:
            print("  No world bible context available", file=sys.stderr)

        # 5. Assemble prompt and generate
        print(f"[5/7] Generating scene (~{args.words} words)...", file=sys.stderr)
        # Select opening technique for this scene (rotation based on scene number)
        scene_num = scene.get("scene_num", 1)
        opening_technique = OPENING_TECHNIQUES[scene_num % len(OPENING_TECHNIQUES)]
        prompt = build_generation_prompt(
            story_context, scene, corpus_passages, pack_text, craft_lessons, args.words, world_bible_ctx,
            opening_technique=opening_technique,
            fiction_exemplars=fiction_exemplars,
        )
        scene_text, gen_meta = generate_scene(
            prompt, max_tokens=args.max_tokens, model=args.model
        )
        actual_words = len(re.findall(r"\b\w+\b", scene_text))
        print(f"  Generated {actual_words} words", file=sys.stderr)
        print(f"  Model: {gen_meta.get('model', '?')}, "
              f"tokens: {gen_meta.get('total_tokens') or gen_meta.get('completion_tokens') or '?'}, "
              f"time: {gen_meta.get('generation_time_seconds', '?')}s", file=sys.stderr)
        print(f"  Opening technique: {opening_technique}", file=sys.stderr)

        # 6. Post-generation checks: intra-scene repetition, cross-scene duplication, quality assessment
        existing_scenes = [s for s in story_state.get("scenes", []) if s.get("scene_num", 0) < scene_num]
        assessment_issues: list[str] = []
        needs_revise = False
        revise_feedback_parts: list[str] = []

        # 6a. Intra-scene self-repetition (paragraph/sentence/phrase looping)
        intra_issues = check_intra_scene_repetition(scene_text)
        if intra_issues:
            print(f"[6/7] WARNING: {len(intra_issues)} intra-scene repetition issues:", file=sys.stderr)
            for issue in intra_issues[:8]:
                print(f"  -> {issue[:120]}", file=sys.stderr)
            assessment_issues.extend(intra_issues)
            needs_revise = True
            revise_feedback_parts.append(
                "The scene contains severe self-repetition: paragraphs and sentences are duplicated within the scene. "
                "This is a looping generation artefact. Rewrite the scene completely, ensuring every paragraph is unique. "
                "Do not repeat sentences, clauses, or distinctive phrases. Each paragraph must advance the scene."
            )

        # 6b. Cross-scene duplication
        if existing_scenes:
            dupes, opening_matches = check_for_duplication(scene_text, existing_scenes)
            if dupes or opening_matches:
                if opening_matches:
                    print(f"[6/7] WARNING: Opening duplication detected: {opening_matches}", file=sys.stderr)
                    assessment_issues.append(f"Opening duplication: {opening_matches}")
                if dupes:
                    print(f"[6/7] WARNING: {len(dupes)} duplicated sentences found:", file=sys.stderr)
                    for d in dupes[:5]:
                        print(f"  -> {d[:100]}", file=sys.stderr)
                    assessment_issues.append(f"{len(dupes)} duplicated sentences from prior scenes")
                needs_revise = True
                revise_feedback_parts.append(
                    "The scene contains duplicated sentences or a repeated opening from a prior scene. "
                    "Rewrite the opening with a completely different technique and rephrase any duplicated sentences. "
                    "Do not reuse phrasing from prior scenes."
                )
            else:
                print("[6/7] No cross-scene duplications detected.", file=sys.stderr)
        else:
            print("[6/7] No prior scenes to compare (first scene).", file=sys.stderr)

        # 6c. Quality assessment (adapted from daily.py)
        quality_issues = assess_scene(scene_text)
        if quality_issues:
            print(f"[6/7] Quality assessment: {len(quality_issues)} issue(s):", file=sys.stderr)
            for issue in quality_issues:
                print(f"  -> {issue}", file=sys.stderr)
            assessment_issues.extend(quality_issues)
            # Quality issues don't trigger auto-revise by themselves — only flag.
            # But if we're already revising for repetition, add the feedback.
            if needs_revise:
                revise_feedback_parts.append(
                    "Also address these craft issues: " + "; ".join(quality_issues) + "."
                )
        else:
            print("[6/7] Quality assessment: PASSED", file=sys.stderr)

        # 6d. Auto-revise if needed (only for repetition, not quality-only issues)
        if needs_revise:
            feedback = " ".join(revise_feedback_parts)
            print("[6/7] Auto-revising to fix repetition...", file=sys.stderr)
            project_dir_for_revise = Path(story_state["project_dir"])
            # Write the initial draft so revise_scene can load it and the project
            # retains the first-generation artifact even if the revision step fails.
            import hashlib as _hashlib
            _context_hash = _hashlib.md5(story_context.encode()).hexdigest()[:8]
            _fm_pattern_ids = pattern_ids if not args.no_pack and 'pattern_ids' in dir() else None
            _initial_path = write_scene_file(
                project_dir_for_revise, scene, scene_text, _context_hash, gen_meta,
                opening_technique=opening_technique,
                pattern_ids=_fm_pattern_ids,
                assessment={"passed": False, "issues": ["Auto-revision pending"]},
            )
            print(f"  Saved initial draft: {_initial_path}", file=sys.stderr)
            scene_text, rev_meta, _ = revise_scene(
                project_dir_for_revise, scene_num, feedback,
                target_words=args.words, max_tokens=args.max_tokens,
                model=args.model,
            )
            # Re-check after revision
            intra_issues2 = check_intra_scene_repetition(scene_text)
            dupes2, opening_matches2 = ([], [])
            if existing_scenes:
                dupes2, opening_matches2 = check_for_duplication(scene_text, existing_scenes)
            if intra_issues2 or dupes2 or opening_matches2:
                remaining = len(intra_issues2) + len(dupes2) + len(opening_matches2)
                print(f"[6/7] WARNING: {remaining} repetition issues persist after revision. Manual review needed.", file=sys.stderr)
                assessment_issues.append(f"Repetition persists after auto-revision ({remaining} issues)")
            else:
                print("[6/7] Repetition resolved after revision.", file=sys.stderr)
                # Clear repetition-related issues, keep quality-only issues
                assessment_issues = [i for i in assessment_issues if not any(
                    kw in i for kw in ("Paragraph", "Sentence repeated", "Duplicate sentence", "Phrase repeated",
                                        "duplicated sentences", "Opening duplication", "Repetition persists")
                )]
            actual_words = len(re.findall(r"\b\w+\b", scene_text))

        # 7. Write to disk
        # Build assessment dict for frontmatter
        assessment = {"passed": len(assessment_issues) == 0, "issues": assessment_issues}

        if args.dry_run:
            print("[7/7] Dry run — not saving to disk", file=sys.stderr)
            print(scene_text)
        else:
            print("[7/7] Writing scene file...", file=sys.stderr)
            project_dir = Path(story_state["project_dir"])
            import hashlib
            context_hash = hashlib.md5(story_context.encode()).hexdigest()[:8]
            # Determine which pack patterns were loaded (for frontmatter logging).
            fm_pattern_ids = pattern_ids if not args.no_pack and 'pattern_ids' in dir() else None
            scene_path = write_scene_file(
                project_dir, scene, scene_text, context_hash, gen_meta,
                opening_technique=opening_technique,
                pattern_ids=fm_pattern_ids,
                assessment=assessment,
            )
            print(f"  Saved: {scene_path}", file=sys.stderr)
            if assessment["passed"]:
                print(f"  Assessment: PASSED", file=sys.stderr)
            else:
                print(f"  Assessment: ISSUES ({len(assessment_issues)})", file=sys.stderr)

            # Update outline status
            update_outline_status(project_dir, args.scene, "draft", actual_words)
            print(f"  Updated outline status for scene {args.scene}", file=sys.stderr)

            # Print the scene to stdout
            print()
            print(scene_text)

        return 0

    except DispatcherError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    except Exception as e:
        print(f"Unexpected error: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc(file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())