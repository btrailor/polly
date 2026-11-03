#!/usr/bin/env python3
"""
The Loom — Revision Pipeline.

Two-pass revision system for existing story content:
  Pass 1 — General notes revision (pacing, voice, tension, arc, exposition, sensory, dialogue)
  Pass 2 — Quality metrics revision (duplication, repeated patterns, sentence variety)

Usage:
    python3 revision-pipeline.py --project quarry --pass both
    python3 revision-pipeline.py --project quarry --pass general
    python3 revision-pipeline.py --project quarry --pass quality
    python3 revision-pipeline.py --project quarry --pass both --skip-scenes 1,9

Model routing:
  Analysis / notes generation → Ollama qwen2.5-coder:32b @ localhost:11434
  Revision text generation   → Polly-Router (auto) @ localhost:4200
"""

import argparse
import json
import os
import re
import sys
import time
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from typing import Optional

import requests

# Import existing dup_check from the scripts directory
SCRIPTS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS_DIR))
from dup_check import check_for_duplication, check_intra_scene_repetition

# ─── Config ──────────────────────────────────────────────────────────────

VAULT_BASE = "/Volumes/polly-workspace/vault/Projects/The Loom/Stories"

OLLAMA_URL = "http://127.0.0.1:11434/v1/chat/completions"
OLLAMA_MODEL = "qwen2.5-coder:32b"

# Revision model: use Ollama directly since Polly-Router's auto routing
# dispatches to muse-glimmer-30b (llamacpp) which is currently returning 500s.
# qwen2.5:72b is available on Ollama and is better for creative prose anyway.
POLLY_URL = "http://127.0.0.1:4200/v1/chat/completions"
POLLY_MODEL = "auto"

# Direct Ollama revision endpoint (bypasses Polly-Router)
REVISION_URL = OLLAMA_URL
REVISION_MODEL = "qwen2.5:72b"

PYTHON = "/Library/Frameworks/Python.framework/Versions/3.11/bin/python3"

# ─── Scene I/O ───────────────────────────────────────────────────────────


def find_project(slug: str) -> Path:
    """Locate a story project directory by slug."""
    base = Path(VAULT_BASE)
    if not base.exists():
        raise FileNotFoundError(f"Vault base not found: {base}")
    for story_dir in base.iterdir():
        if not story_dir.is_dir():
            continue
        for proj_dir in story_dir.iterdir():
            if proj_dir.is_dir() and proj_dir.name.lower() == slug.lower():
                return proj_dir
    # Try direct match
    for story_dir in base.iterdir():
        for proj_dir in story_dir.iterdir():
            name = proj_dir.name.lower().replace("-", "").replace(" ", "")
            if name == slug.lower().replace("-", "").replace(" ", ""):
                return proj_dir
    raise FileNotFoundError(f"Project '{slug}' not found under {base}")


def parse_frontmatter(raw: str) -> tuple[dict, str]:
    """Split raw markdown into (frontmatter_dict, body)."""
    fm = {}
    body = raw
    if raw.startswith("---"):
        end = raw.find("---", 3)
        if end > 0:
            fm_text = raw[3:end].strip()
            body = raw[end + 3:].strip()
            for line in fm_text.splitlines():
                if ":" in line and not line.startswith("  "):
                    k, v = line.split(":", 1)
                    fm[k.strip()] = v.strip().strip('"').strip("'")
    return fm, body


def read_scenes(project_dir: Path) -> list[dict]:
    """Read all numbered scene files from the project."""
    scenes_dir = project_dir / "scenes"
    if not scenes_dir.exists():
        raise FileNotFoundError(f"No scenes/ directory in {project_dir}")
    scenes = []
    for f in sorted(scenes_dir.glob("[0-9][0-9]-*.md")):
        raw = f.read_text(encoding="utf-8")
        fm, body = parse_frontmatter(raw)
        scenes.append({
            "path": f,
            "filename": f.name,
            "frontmatter": fm,
            "body": body,
            "raw": raw,
            "word_count": len(re.findall(r'\b\w+\b', body)),
            "scene_num": int(fm.get("scene", 0)),
        })
    return scenes


def write_scene(scene: dict, revised_text: str, project_dir: Path, pass_label: str) -> Path:
    """Write a revised scene file, preserving and updating frontmatter."""
    scenes_dir = project_dir / "scenes"
    scene_path = scene["path"]

    word_count = len(re.findall(r'\b\w+\b', revised_text))

    # Rebuild frontmatter from original, updating key fields
    fm = dict(scene["frontmatter"])
    fm["word_count"] = str(word_count)
    fm["status"] = "revised"
    fm["revised_on"] = date.today().isoformat()

    # Build frontmatter lines, preserving original key order + new fields
    fm_lines = ["---"]
    seen_keys = set()
    for k, v in fm.items():
        if k in ("title", "pov", "setting", "arc_beat", "generated_by", "opening_technique"):
            fm_lines.append(f'{k}: "{v}"')
        elif k.startswith("assessment"):
            # Skip old assessment lines — will be replaced
            continue
        else:
            fm_lines.append(f"{k}: {v}")
        seen_keys.add(k)

    # Add revision metadata
    fm_lines.append(f'revision_pass: "{pass_label}"')
    fm_lines.append("---")
    frontmatter = "\n".join(fm_lines) + "\n\n"

    scene_path.write_text(frontmatter + revised_text + "\n", encoding="utf-8")
    return scene_path


def backup_scenes(scenes: list[dict], project_dir: Path, backup_name: str) -> Path:
    """Back up all scene files to a subdirectory."""
    backup_dir = project_dir / "scenes" / backup_name
    backup_dir.mkdir(exist_ok=True)
    for scene in scenes:
        backup_path = backup_dir / scene["filename"]
        if not backup_path.exists():
            backup_path.write_text(scene["raw"], encoding="utf-8")
            print(f"  [backup] {scene['filename']}")
        else:
            print(f"  [backup] {scene['filename']} (already exists)")
    return backup_dir


# ─── Model calls ─────────────────────────────────────────────────────────


def call_model(
    url: str,
    model: str,
    system: str,
    user: str,
    max_tokens: int = 8192,
    temperature: float = 0.85,
    timeout: int = 600,
    retries: int = 2,
) -> str:
    """Call an OpenAI-compatible chat endpoint with retry."""
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": user})
    payload = {
        "model": model,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": temperature,
    }
    last_err = None
    for attempt in range(retries + 1):
        try:
            resp = requests.post(url, json=payload, timeout=timeout)
            resp.raise_for_status()
            data = resp.json()
            choices = data.get("choices", [])
            if not choices:
                raise RuntimeError(f"Empty choices from {url}: {str(data)[:300]}")
            content = choices[0]["message"].get("content", "").strip()
            if not content:
                content = choices[0]["message"].get("reasoning_content", "").strip()
            if not content:
                raise RuntimeError(
                    f"Empty content from {url}. finish_reason={choices[0].get('finish_reason', '?')}"
                )
            return content
        except Exception as e:
            last_err = e
            if attempt < retries:
                print(f"  [retry] Attempt {attempt+1} failed: {e}. Retrying in 10s...", file=sys.stderr)
                time.sleep(10)
                # Restart Polly-Router to clear stale Muse Glimmer state
                if ":4200" in url:
                    print(f"  [retry] Restarting Polly-Router to clear stale backend...", file=sys.stderr)
                    try:
                        import subprocess
                        subprocess.run(
                            ["launchctl", "kickstart", "-k", f"gui/{os.getuid()}/com.brett.polly-router"],
                            capture_output=True, timeout=15,
                        )
                        time.sleep(5)
                        # Verify router is back
                        for _ in range(6):
                            try:
                                h = requests.get("http://127.0.0.1:4200/health", timeout=5)
                                if h.status_code == 200:
                                    print(f"  [retry] Polly-Router restored.", file=sys.stderr)
                                    break
                            except Exception:
                                time.sleep(2)
                    except Exception as restart_err:
                        print(f"  [retry] Router restart failed: {restart_err}", file=sys.stderr)
            else:
                raise
    raise last_err  # type: ignore


# ─── Pass 1: General Notes Revision ──────────────────────────────────────


def generate_general_notes(scenes: list[dict], model: str | None = None) -> dict:
    """Analyze all scenes and produce general revision notes.

    Uses markdown output instead of JSON for better compatibility with
    qwen2.5-coder:32b, which struggles with structured JSON output.
    """
    summaries = []
    total_chars = 0
    MAX_SUMMARY_CHARS = 12000  # ~3000 tokens, safe within 8k context window
    for s in scenes:
        fm = s["frontmatter"]
        body = s["body"]
        paras = [p.strip() for p in body.split("\n\n") if p.strip()]
        first_para = paras[0][:200] if paras else ""
        last_para = paras[-1][:200] if paras else ""
        # Sample a middle paragraph
        mid_para = paras[len(paras) // 2][:150] if paras else ""
        summary = (
            f"Scene {fm.get('scene', '?')} — \"{fm.get('title', '?')}\"\n"
            f"POV: {fm.get('pov', '?')} | Setting: {fm.get('setting', '?')} | Arc: {fm.get('arc_beat', '?')}\n"
            f"Words: {s['word_count']}\n"
            f"Opening: {first_para}\n"
            f"Middle: {mid_para}\n"
            f"Closing: {last_para}\n"
        )
        total_chars += len(summary)
        if total_chars > MAX_SUMMARY_CHARS:
            # Truncate: skip remaining scenes' content but note the truncation
            summary = (
                f"Scene {fm.get('scene', '?')} — \"{fm.get('title', '?')}\" "
                f"(summary truncated to fit context window)\n"
            )
        summaries.append(summary)

    scene_summaries = "\n---\n".join(summaries)

    system = (
        "You are a literary editor analyzing a novella-length work of speculative fiction. "
        "Your job is to identify craft-level issues across the full arc and produce actionable "
        "revision notes for each scene. Focus on: pacing, character voice consistency, "
        "scene-level tension, arc progression, exposition vs scene ratio, sensory detail, "
        "dialogue quality.\n\n"
        "Output your analysis in this exact markdown format:\n"
        "## GLOBAL NOTES\n"
        "<cross-cutting issues that apply to all scenes>\n\n"
        "## SCENE NOTES\n"
        "### Scene N (priority: high|medium|low)\n"
        "<notes for that scene>\n\n"
        "Repeat the Scene N block for each scene that needs notes. "
        "Output ONLY the markdown analysis, no other commentary."
    )

    user = (
        f'Analyze these {len(scenes)} scenes from "Quarry at the End of Memory" '
        f"and produce revision notes:\n\n{scene_summaries}\n\n"
        f"Produce the markdown analysis now:"
    )

    analysis_model_name = model or OLLAMA_MODEL
    print(f"  [analysis] Generating general revision notes via Ollama "
          f"(Model: {analysis_model_name})...", file=sys.stderr)
    result = call_model(
        OLLAMA_URL, analysis_model_name, system, user,
        max_tokens=4096, temperature=0.7, timeout=300,
    )

    # Parse markdown notes into the same dict structure expected downstream
    return parse_markdown_notes(result)


def parse_markdown_notes(raw: str) -> dict:
    """Parse markdown-formatted notes into the dict structure expected by the pipeline.

    Expected format:
        ## GLOBAL NOTES
        <text>
        ## SCENE NOTES
        ### Scene N (priority: high|medium|low)
        <text>
    """
    global_notes = ""
    scene_notes = []

    # Try JSON first (in case the model returned JSON despite the markdown prompt)
    json_match = re.search(r'\{.*\}', raw, re.DOTALL)
    if json_match:
        try:
            parsed = json.loads(json_match.group())
            if "global_notes" in parsed or "scene_notes" in parsed:
                print("  [analysis] Parsed JSON notes successfully", file=sys.stderr)
                return parsed
        except json.JSONDecodeError:
            pass  # Fall through to markdown parsing

    # Markdown parsing
    # Extract global notes section
    global_match = re.search(
        r'##\s*GLOBAL NOTES\s*\n(.*?)(?=##\s*SCENE NOTES|$)',
        raw, re.DOTALL | re.IGNORECASE,
    )
    if global_match:
        global_notes = global_match.group(1).strip()
        print(f"  [analysis] Parsed global notes ({len(global_notes)} chars)", file=sys.stderr)
    else:
        # Fallback: everything before SCENE NOTES section is global
        parts = re.split(r'##\s*SCENE NOTES', raw, maxsplit=1, flags=re.IGNORECASE)
        global_notes = parts[0].strip()
        print(f"  [analysis] Fallback global notes ({len(global_notes)} chars)", file=sys.stderr)

    # Extract scene notes
    scene_section = ""
    scene_match = re.search(r'##\s*SCENE NOTES\s*\n(.*)$', raw, re.DOTALL | re.IGNORECASE)
    if scene_match:
        scene_section = scene_match.group(1)

    # Parse individual scene blocks: ### Scene N (priority: ...)
    scene_blocks = re.finditer(
        r'###\s*Scene\s+(\d+)\s*\(\s*priority:\s*(high|medium|low)\s*\)\s*\n(.*?)(?=###\s*Scene\s+\d+|$)',
        scene_section, re.DOTALL | re.IGNORECASE,
    )
    for block in scene_blocks:
        scene_num = int(block.group(1))
        priority = block.group(2).lower()
        notes = block.group(3).strip()
        scene_notes.append({
            "scene": scene_num,
            "notes": notes,
            "priority": priority,
        })

    # Fallback: try looser pattern without priority
    if not scene_notes:
        loose_blocks = re.finditer(
            r'###\s*Scene\s+(\d+)\s*\n(.*?)(?=###\s*Scene\s+\d+|$)',
            scene_section, re.DOTALL | re.IGNORECASE,
        )
        for block in loose_blocks:
            scene_num = int(block.group(1))
            notes = block.group(2).strip()
            # Try to extract priority from the notes text
            priority = "medium"
            pri_match = re.search(r'priority:\s*(high|medium|low)', notes, re.IGNORECASE)
            if pri_match:
                priority = pri_match.group(1).lower()
                notes = re.sub(r'\(\s*priority:\s*\w+\s*\)', '', notes).strip()
            scene_notes.append({
                "scene": scene_num,
                "notes": notes,
                "priority": priority,
            })

    print(
        f"  [analysis] Parsed {len(scene_notes)} scene notes from markdown",
        file=sys.stderr,
    )

    if not global_notes and not scene_notes:
        # Last resort: use raw text as global notes
        print("  [warning] Could not parse structured notes, using raw text", file=sys.stderr)
        global_notes = raw

    return {"global_notes": global_notes, "scene_notes": scene_notes}


def revise_scene_pass1(
    scene: dict, notes: dict, all_scenes: list[dict], skip_scene_nums: set[int],
    model: str | None = None,
) -> Optional[str]:
    """Revise a single scene based on general notes. Returns revised text or None if skipped."""
    scene_num = scene["scene_num"]
    if scene_num in skip_scene_nums:
        print(f"  [pass1] Scene {scene_num}: SKIPPED", file=sys.stderr)
        return None

    fm = scene["frontmatter"]

    # Find scene-specific notes
    scene_notes = ""
    scene_priority = "medium"
    for sn in notes.get("scene_notes", []):
        if sn.get("scene") == scene_num:
            scene_notes = sn.get("notes", "")
            scene_priority = sn.get("priority", "medium")
            break

    global_notes = notes.get("global_notes", "")

    # Build context of adjacent scenes for continuity
    prev_ending = ""
    next_opening = ""
    for s in all_scenes:
        sn = s["scene_num"]
        if sn == scene_num - 1:
            paras = [p for p in s["body"].split("\n\n") if p.strip()]
            prev_ending = "\n".join(paras[-2:])[:500] if paras else ""
        elif sn == scene_num + 1:
            paras = [p for p in s["body"].split("\n\n") if p.strip()]
            next_opening = "\n".join(paras[:2])[:500] if paras else ""

    system = (
        "You are a literary editor revising a scene from a speculative fiction novella. "
        "Revise the scene to address the notes while preserving the story's voice, plot, "
        "and character arcs. Keep the scene's events and dialogue beats. Improve the prose: "
        "tighten pacing, vary sentence structure, deepen sensory detail, cut exposition, "
        "sharpen dialogue. The revised scene should be the same length or slightly shorter.\n\n"
        "CRITICAL RULES:\n"
        "- Do NOT duplicate passages from other scenes. If the original scene repeats content "
        "from adjacent scenes, cut the repetition and replace it with fresh material that "
        "advances this scene's unique arc beat.\n"
        "- Use free indirect discourse for character interiority. No thought tags.\n"
        "- Vary sensory modes. Do not default to smell/air quality.\n"
        "- Output ONLY the revised scene text. No title, no commentary, no headers."
    )

    user = (
        f"## GLOBAL REVISION NOTES\n{global_notes}\n\n"
        f"## SCENE-SPECIFIC NOTES (Scene {scene_num}, priority: {scene_priority})\n"
        f"{scene_notes or '(No specific notes — apply global notes to this scene)'}\n\n"
        f"## CONTEXT FOR CONTINUITY\n"
        f"Previous scene ending:\n{prev_ending or '(This is the first scene)'}\n\n"
        f"Next scene opening:\n{next_opening or '(This is the last scene)'}\n\n"
        f"## SCENE TO REVISE\n"
        f"Title: {fm.get('title', '?')}\n"
        f"POV: {fm.get('pov', '?')}\n"
        f"Setting: {fm.get('setting', '?')}\n"
        f"Arc beat: {fm.get('arc_beat', '?')}\n"
        f"Target word count: ~{scene['word_count']} words (do not exceed by more than 10%)\n\n"
        f"{scene['body']}\n\n"
        f"Write the revised scene now. Output ONLY the scene text:"
    )

    revision_model_name = model or REVISION_MODEL
    print(f"  Model: {revision_model_name}", file=sys.stderr)
    revised = call_model(
        REVISION_URL, revision_model_name, system, user,
        max_tokens=8192, temperature=0.85, timeout=600, retries=4,
    )
    return revised


# ─── Pass 2: Quality Metrics Revision ────────────────────────────────────


def analyze_quality(scenes: list[dict]) -> dict:
    """Run quality analysis across all scenes. Returns issues per scene."""
    results = {
        "cross_scene_duplication": {},
        "intra_scene_repetition": {},
        "sentence_openers": {},
        "dialogue_tags": {},
        "repeated_imagery": {},
        "closing_patterns": {},
    }

    # 1. Cross-scene sentence duplication
    print("  [quality] Checking cross-scene duplication...", file=sys.stderr)
    for i, scene in enumerate(scenes):
        prior_scenes = [
            {"body": s["body"], "scene_num": s["scene_num"]}
            for s in scenes if s["scene_num"] < scene["scene_num"]
        ]
        exact_dups, near_dups = check_for_duplication(scene["body"], prior_scenes)
        if exact_dups or near_dups:
            results["cross_scene_duplication"][scene["scene_num"]] = {
                "exact_duplicates": exact_dups[:10],
                "near_duplicate_openings": near_dups,
                "exact_count": len(exact_dups),
            }

    # 2. Intra-scene repetition
    print("  [quality] Checking intra-scene repetition...", file=sys.stderr)
    for scene in scenes:
        issues = check_intra_scene_repetition(scene["body"])
        if issues:
            results["intra_scene_repetition"][scene["scene_num"]] = issues

    # 3. Sentence opener analysis (first 3 words of each paragraph)
    print("  [quality] Analyzing sentence openers...", file=sys.stderr)
    opener_counts: dict[str, list[int]] = defaultdict(list)
    for scene in scenes:
        paras = [p.strip() for p in scene["body"].split("\n\n") if p.strip() and len(p.strip()) > 40]
        for para in paras:
            words = para.split()
            if len(words) >= 3:
                opener = " ".join(words[:3]).lower()
                # Normalize character names
                opener = re.sub(r'\b(sestet|cael|vera|marcus)\b', 'NAME', opener)
                opener_counts[opener].append(scene["scene_num"])
    # Flag openers that appear in 3+ scenes
    repeated_openers = {
        op: scenes_list for op, scenes_list in opener_counts.items()
        if len(set(scenes_list)) >= 3
    }
    results["sentence_openers"]["repeated"] = dict(repeated_openers)

    # 4. Dialogue tag analysis
    print("  [quality] Analyzing dialogue tags...", file=sys.stderr)
    tag_pattern = re.compile(
        r'(?:said|replied|asked|whispered|declared|stated|countered|challenged|interjected|breathed|muttered|said\s+\w+ly)',
        re.IGNORECASE,
    )
    tag_counts: dict[int, Counter] = {}
    for scene in scenes:
        tags = tag_pattern.findall(scene["body"])
        if tags:
            tag_counts[scene["scene_num"]] = Counter(t.lower() for t in tags)
    results["dialogue_tags"]["per_scene"] = {
        sn: dict(tc) for sn, tc in tag_counts.items()
    }
    # Find tags overused within a single scene (3+ uses)
    overused_tags = {}
    for sn, tc in tag_counts.items():
        over = {tag: count for tag, count in tc.items() if count >= 3}
        if over:
            overused_tags[sn] = over
    results["dialogue_tags"]["overused"] = overused_tags

    # 5. Repeated imagery / metaphor detection
    print("  [quality] Detecting repeated imagery...", file=sys.stderr)
    # Look for distinctive metaphorical phrases (3+ words) that appear across scenes
    imagery_phrases = [
        "like a held breath", "like a heartbeat", "like mist in a hollow",
        "like water around a stone", "like a giant sleeping heart",
        "like a coiled snake", "like a wound", "the silence no longer",
        "felt observed", "a shade brighter", "sleeping heart",
        "the hum in her bones", "warmth spread from",
        "the weight of", "the cold of ancient metal",
        "blood flowing through frozen veins", "the air tasted",
        "her throat", "the pressure behind her eyes",
        "a bridge a listener", "the first in centuries",
        "the warmth in her palm", "pulsen once gently",
        "three days", "the stone remained",
    ]
    imagery_hits: dict[str, list[int]] = defaultdict(list)
    for scene in scenes:
        body_lower = scene["body"].lower()
        for phrase in imagery_phrases:
            if phrase in body_lower:
                imagery_hits[phrase].append(scene["scene_num"])
    # Only flag phrases that appear in 2+ scenes
    repeated_imagery = {
        p: scenes_list for p, scenes_list in imagery_hits.items()
        if len(set(scenes_list)) >= 2
    }
    results["repeated_imagery"]["repeated"] = repeated_imagery

    # 6. Closing pattern analysis (last paragraph of each scene)
    print("  [quality] Analyzing closing patterns...", file=sys.stderr)
    closings = {}
    for scene in scenes:
        paras = [p.strip() for p in scene["body"].split("\n\n") if p.strip()]
        if paras:
            closings[scene["scene_num"]] = paras[-1][:150]
    results["closing_patterns"]["per_scene"] = closings

    return results


def build_quality_feedback(scene: dict, quality: dict, all_scenes: list[dict]) -> str:
    """Build specific quality feedback for a scene based on quality analysis."""
    scene_num = scene["scene_num"]
    feedback_parts = []

    # Cross-scene duplication
    dup_info = quality.get("cross_scene_duplication", {}).get(scene_num)
    if dup_info:
        exact_count = dup_info.get("exact_count", 0)
        if exact_count > 0:
            feedback_parts.append(
                f"CRITICAL: This scene has {exact_count} duplicated sentences from prior scenes. "
                "The scene appears to repeat large passages from an earlier scene. "
                "REWRITE these passages completely — do not just tweak them. "
                "Keep only this scene's unique arc beat content and cut all duplicated material. "
                "Replace cut content with fresh prose that advances this scene's specific story purpose."
            )
            # Include specific examples
            for dup in dup_info.get("exact_duplicates", [])[:3]:
                feedback_parts.append(f'  Duplicated sentence: "{dup[:120]}..."')

    near_dups = dup_info.get("near_duplicate_openings", []) if dup_info else []
    if near_dups:
        feedback_parts.append(
            f"Near-duplicate openings detected: {near_dups}. Vary the opening technique completely."
        )

    # Intra-scene repetition
    intra_issues = quality.get("intra_scene_repetition", {}).get(scene_num, [])
    if intra_issues:
        feedback_parts.append("Intra-scene repetition detected:")
        for issue in intra_issues[:5]:
            feedback_parts.append(f"  - {issue}")

    # Sentence opener repetition
    repeated_openers = quality.get("sentence_openers", {}).get("repeated", {})
    scene_openers = []
    for opener, scenes_list in repeated_openers.items():
        if scene_num in scenes_list and len(set(scenes_list)) >= 3:
            scene_openers.append(f'"{opener}" (appears in scenes {sorted(set(scenes_list))})')
    if scene_openers:
        feedback_parts.append(
            "Repeated sentence openers across scenes — vary the paragraph openings in this scene: "
            + "; ".join(scene_openers[:3])
        )

    # Dialogue tag overuse
    overused = quality.get("dialogue_tags", {}).get("overused", {}).get(scene_num, {})
    if overused:
        tag_list = ", ".join(f'"{tag}" ({count}x)' for tag, count in overused.items())
        feedback_parts.append(
            f"Overused dialogue tags: {tag_list}. Replace most instances with action beats "
            "or free indirect discourse. Aim for no more than 1-2 explicit tags per scene."
        )

    # Repeated imagery
    repeated_imagery = quality.get("repeated_imagery", {}).get("repeated", {})
    scene_imagery = []
    for phrase, scenes_list in repeated_imagery.items():
        if scene_num in scenes_list:
            scene_imagery.append(f'"{phrase}" (also in scenes {sorted(set(scenes_list))})')
    if scene_imagery:
        feedback_parts.append(
            "Repeated imagery/metaphors found across scenes — replace these with fresh images: "
            + "; ".join(scene_imagery[:5])
        )

    # Closing pattern
    closings = quality.get("closing_patterns", {}).get("per_scene", {})
    scene_closing = closings.get(scene_num, "")
    if scene_closing:
        # Check if this scene's closing is similar to another scene's closing
        for other_num, other_closing in closings.items():
            if other_num == scene_num:
                continue
            # Simple similarity: shared distinctive words
            scene_words = set(re.findall(r'\b\w{4,}\b', scene_closing.lower()))
            other_words = set(re.findall(r'\b\w{4,}\b', other_closing.lower()))
            shared = scene_words & other_words
            if len(shared) >= 4:
                feedback_parts.append(
                    f"Closing image is similar to scene {other_num}'s closing. "
                    f"Shared words: {', '.join(sorted(shared)[:6])}. Find a different closing image."
                )
                break

    if not feedback_parts:
        return ""  # No quality issues for this scene

    return "\n".join(feedback_parts)


def revise_scene_pass2(
    scene: dict, quality_feedback: str, all_scenes: list[dict], quality: dict = None,
    model: str | None = None,
) -> Optional[str]:
    """Revise a scene based on quality metrics feedback. Returns revised text or None."""
    if not quality_feedback:
        print(f"  [pass2] Scene {scene['scene_num']}: no quality issues, skipping", file=sys.stderr)
        return None

    fm = scene["frontmatter"]
    scene_num = scene["scene_num"]

    # Build context of prior scene for continuity
    prev_ending = ""
    prev_scene_body = ""
    for s in all_scenes:
        if s["scene_num"] == scene_num - 1:
            paras = [p for p in s["body"].split("\n\n") if p.strip()]
            prev_ending = "\n".join(paras[-2:])[:400] if paras else ""
            prev_scene_body = s["body"]

    # If there are cross-scene duplication issues, find the source scene(s)
    # and include their full text so the model knows what to avoid repeating.
    dup_context = ""
    dup_info = quality.get("cross_scene_duplication", {}).get(scene_num)
    if dup_info and dup_info.get("exact_count", 0) > 0:
        # Find which prior scenes have duplicated content
        dup_scenes = []
        for s in all_scenes:
            if s["scene_num"] >= scene_num:
                break
            prior = [{"body": s["body"], "scene_num": s["scene_num"]}]
            exact_dups, _ = check_for_duplication(scene["body"], prior)
            if exact_dups:
                dup_scenes.append(s)
        if dup_scenes:
            dup_context = "## PRIOR SCENE CONTENT (DO NOT REPEAT ANY OF THIS)\n\n"
            for ds in dup_scenes:
                dup_context += (
                    f"### Scene {ds['scene_num']} \u2014 \"{ds['frontmatter'].get('title', '?')}\"\n"
                    f"{ds['body'][:2000]}\n\n"
                )
            dup_context += (
                "The above is content from prior scenes. Your scene currently repeats "
                "passages from it. CUT all duplicated material and write fresh prose.\n\n"
            )

    system = (
        "You are a literary editor performing a quality revision pass on a scene from "
        "a speculative fiction novella. The scene has already been through one revision pass. "
        "Now you must fix specific quality issues: duplicated content, repeated imagery, "
        "overused dialogue tags, repetitive sentence openers, and similar closing patterns.\n\n"
        "CRITICAL RULES:\n"
        "- When the feedback says content is duplicated from another scene, you MUST CUT all "
        "duplicated content entirely and REPLACE it with entirely new prose. The revised scene "
        "should be significantly different from the original wherever duplication was found. "
        "Do NOT just tweak wording or surface-edit duplicated passages — delete them and write "
        "completely fresh material that serves this scene's specific arc beat.\n"
        "- You will be given the full text of the prior scene that contains the duplicated content. "
        "Use it to understand what has already been said. Do NOT repeat any of it. Your job is to "
        "ensure this scene contains ONLY new material that advances this scene's unique story purpose.\n"
        "- Replace repeated metaphors with new, specific images. Do not reach for the same "
        "comparisons (heartbeats, held breaths, mist in hollows, water around stones).\n"
        "- Vary sentence openers. Do not start paragraphs the same way.\n"
        "- Cut dialogue tags (said, replied, asked) down to 1-2 per scene. Use action beats instead.\n"
        "- The revised scene should be SHORTER than the original if significant duplication was cut.\n"
        "- Preserve the scene's plot, character arcs, and key dialogue beats.\n"
        "- Output ONLY the revised scene text. No title, no commentary."
    )

    user = (
        f"## QUALITY ISSUES TO FIX (Scene {scene_num})\n\n{quality_feedback}\n\n"
        f"{dup_context}"
        f"## CONTEXT\n"
        f"Previous scene ending:\n{prev_ending or '(This is the first scene)'}\n\n"
        f"## SCENE TO REVISE\n"
        f"Title: {fm.get('title', '?')}\n"
        f"POV: {fm.get('pov', '?')}\n"
        f"Setting: {fm.get('setting', '?')}\n"
        f"Arc beat: {fm.get('arc_beat', '?')}\n"
        f"Target word count: ~{scene['word_count']} words (do not exceed)\n\n"
        f"{scene['body']}\n\n"
        f"Write the revised scene now. Output ONLY the scene text:"
    )

    revision_model_name = model or REVISION_MODEL
    print(f"  Model: {revision_model_name}", file=sys.stderr)
    revised = call_model(
        REVISION_URL, revision_model_name, system, user,
        max_tokens=8192, temperature=0.85, timeout=600, retries=4,
    )
    return revised


# ─── Report Generation ───────────────────────────────────────────────────


def write_report(
    project_dir: Path,
    scenes_original: list[dict],
    scenes_revised: list[dict],
    notes: dict,
    quality: dict,
    pass1_changes: list[dict],
    pass2_changes: list[dict],
    skipped_scenes: set[int],
) -> Path:
    """Write the revision report markdown file."""
    report_path = project_dir / "scenes" / f"revision-report-{date.today().isoformat()}.md"

    lines = [
        f"# Revision Report — {date.today().isoformat()}",
        "",
        "## Overview",
        "",
        f"- Scenes analyzed: {len(scenes_original)}",
        f"- Scenes revised (Pass 1 — General): {len(pass1_changes)}",
        f"- Scenes revised (Pass 2 — Quality): {len(pass2_changes)}",
        f"- Scenes skipped: {sorted(skipped_scenes) if skipped_scenes else 'None'}",
        "",
        "## Pass 1 — General Notes Revision",
        "",
        "### Global Notes",
        "",
        notes.get("global_notes", "(No global notes generated)"),
        "",
        "### Scene-Specific Notes",
        "",
    ]

    for sn in notes.get("scene_notes", []):
        lines.append(f"**Scene {sn.get('scene')}** (priority: {sn.get('priority', 'medium')})")
        lines.append(f"> {sn.get('notes', '')}")
        lines.append("")

    lines.append("### Pass 1 Changes")
    lines.append("")
    for change in pass1_changes:
        lines.append(
            f"- Scene {change['scene_num']}: {change['original_wc']} → {change['revised_wc']} words"
        )
    lines.append("")

    lines.append("## Pass 2 — Quality Metrics Revision")
    lines.append("")

    # Cross-scene duplication summary
    lines.append("### Cross-Scene Duplication")
    lines.append("")
    xdup = quality.get("cross_scene_duplication", {})
    if xdup:
        for sn, info in sorted(xdup.items()):
            lines.append(
                f"- Scene {sn}: {info.get('exact_count', 0)} exact duplicates, "
                f"{len(info.get('near_duplicate_openings', []))} near-duplicate openings"
            )
    else:
        lines.append("- No cross-scene duplication detected.")
    lines.append("")

    # Intra-scene repetition
    lines.append("### Intra-Scene Repetition")
    lines.append("")
    intra = quality.get("intra_scene_repetition", {})
    if intra:
        for sn, issues in sorted(intra.items()):
            lines.append(f"- Scene {sn}: {len(issues)} issue(s)")
            for issue in issues[:3]:
                lines.append(f"  - {issue}")
    else:
        lines.append("- No intra-scene repetition detected.")
    lines.append("")

    # Repeated imagery
    lines.append("### Repeated Imagery / Metaphors")
    lines.append("")
    imagery = quality.get("repeated_imagery", {}).get("repeated", {})
    if imagery:
        for phrase, scenes_list in sorted(imagery.items()):
            lines.append(
                f'- "{phrase}" — appears in scenes {sorted(set(scenes_list))}'
            )
    else:
        lines.append("- No repeated imagery detected.")
    lines.append("")

    # Dialogue tags
    lines.append("### Dialogue Tag Analysis")
    lines.append("")
    overused = quality.get("dialogue_tags", {}).get("overused", {})
    if overused:
        for sn, tags in sorted(overused.items()):
            tag_str = ", ".join(f'"{t}" ({c}x)' for t, c in tags.items())
            lines.append(f"- Scene {sn}: {tag_str}")
    else:
        lines.append("- No overused dialogue tags detected.")
    lines.append("")

    # Sentence openers
    lines.append("### Repeated Sentence Openers (3+ scenes)")
    lines.append("")
    openers = quality.get("sentence_openers", {}).get("repeated", {})
    if openers:
        for opener, scenes_list in sorted(openers.items()):
            lines.append(
                f'- "{opener}" — appears in scenes {sorted(set(scenes_list))}'
            )
    else:
        lines.append("- No repeated sentence openers across 3+ scenes.")
    lines.append("")

    # Pass 2 changes
    lines.append("### Pass 2 Changes")
    lines.append("")
    for change in pass2_changes:
        lines.append(
            f"- Scene {change['scene_num']}: {change['original_wc']} → {change['revised_wc']} words"
        )
    lines.append("")

    # Word count comparison table
    lines.append("## Word Count Comparison")
    lines.append("")
    lines.append("| Scene | Original | Revised | Delta |")
    lines.append("|-------|----------|---------|-------|")
    for orig in scenes_original:
        rev = next((s for s in scenes_revised if s["scene_num"] == orig["scene_num"]), orig)
        delta = rev["word_count"] - orig["word_count"]
        sign = "+" if delta >= 0 else ""
        lines.append(
            f"| {orig['scene_num']} | {orig['word_count']} | {rev['word_count']} | {sign}{delta} |"
        )
    lines.append("")

    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return report_path


# ─── Main Pipeline ───────────────────────────────────────────────────────


def run_pipeline(
    project_slug: str,
    passes: str = "both",
    skip_scenes: set[int] | None = None,
    backup_name: str | None = None,
    analysis_model: str | None = None,
    revision_model: str | None = None,
) -> int:
    """Run the revision pipeline."""
    skip_scenes = skip_scenes or set()
    if backup_name is None:
        backup_name = f"pre-revision-{date.today().isoformat()}"

    print(f"[pipeline] Project: {project_slug}", file=sys.stderr)
    print(f"[pipeline] Passes: {passes}", file=sys.stderr)
    print(f"[pipeline] Skip scenes: {sorted(skip_scenes) if skip_scenes else 'None'}", file=sys.stderr)

    # 1. Find project and read scenes
    project_dir = find_project(project_slug)
    print(f"[pipeline] Project dir: {project_dir}", file=sys.stderr)

    scenes = read_scenes(project_dir)
    print(f"[pipeline] Found {len(scenes)} scenes", file=sys.stderr)
    for s in scenes:
        print(
            f"  Scene {s['scene_num']}: {s['filename']} ({s['word_count']} words)",
            file=sys.stderr,
        )

    # 2. Backup all scenes
    print(f"[pipeline] Backing up scenes to {backup_name}/...", file=sys.stderr)
    backup_dir = backup_scenes(scenes, project_dir, backup_name)
    print(f"[pipeline] Backup complete: {backup_dir}", file=sys.stderr)

    # Store original state for report
    scenes_original = [dict(s) for s in scenes]
    pass1_changes: list[dict] = []
    pass2_changes: list[dict] = []

    notes = {"global_notes": "", "scene_notes": []}
    quality: dict = {}

    # 3. Pass 1: General Notes Revision
    if passes in ("both", "general"):
        print("\n[pass1] Starting general notes revision...", file=sys.stderr)

        # 3a. Generate notes
        notes = generate_general_notes(scenes, model=analysis_model)
        print(f"[pass1] Generated {len(notes.get('scene_notes', []))} scene notes", file=sys.stderr)

        # 3b. Revise each scene
        for scene in scenes:
            scene_num = scene["scene_num"]
            print(f"\n[pass1] Revising scene {scene_num} — {scene['filename']}...", file=sys.stderr)
            t0 = time.perf_counter()

            try:
                revised_text = revise_scene_pass1(
                    scene, notes, scenes, skip_scenes, model=revision_model
                )
                if revised_text is None:
                    continue

                original_wc = scene["word_count"]
                write_scene(scene, revised_text, project_dir, "general")
                revised_wc = len(re.findall(r'\b\w+\b', revised_text))
                elapsed = time.perf_counter() - t0

                # Update scene in memory for pass 2
                scene["body"] = revised_text
                scene["raw"] = scene["path"].read_text(encoding="utf-8")
                scene["word_count"] = revised_wc
                scene["frontmatter"]["word_count"] = str(revised_wc)

                pass1_changes.append({
                    "scene_num": scene_num,
                    "original_wc": original_wc,
                    "revised_wc": revised_wc,
                    "time_seconds": round(elapsed, 1),
                })
                print(
                    f"  [pass1] Done: {original_wc} → {revised_wc} words ({elapsed:.1f}s)",
                    file=sys.stderr,
                )

            except Exception as e:
                print(f"  [pass1] ERROR revising scene {scene_num}: {e}", file=sys.stderr)
                pass1_changes.append({
                    "scene_num": scene_num,
                    "original_wc": scene["word_count"],
                    "revised_wc": scene["word_count"],
                    "error": str(e),
                })

        print(f"\n[pass1] Complete. {len(pass1_changes)} scenes revised.", file=sys.stderr)

    # 4. Pass 2: Quality Metrics Revision
    if passes in ("both", "quality"):
        print("\n[pass2] Starting quality metrics revision...", file=sys.stderr)

        # Re-read scenes (they may have been revised in pass 1)
        if passes == "quality":
            scenes = read_scenes(project_dir)

        # 4a. Analyze quality
        quality = analyze_quality(scenes)

        # Print summary
        xdup_count = len(quality.get("cross_scene_duplication", {}))
        intra_count = len(quality.get("intra_scene_repetition", {}))
        imagery_count = len(quality.get("repeated_imagery", {}).get("repeated", {}))
        tag_count = len(quality.get("dialogue_tags", {}).get("overused", {}))
        opener_count = len(quality.get("sentence_openers", {}).get("repeated", {}))
        print(
            f"[pass2] Issues found: {xdup_count} cross-scene dup, {intra_count} intra-scene, "
            f"{imagery_count} repeated imagery, {tag_count} overused tags, "
            f"{opener_count} repeated openers",
            file=sys.stderr,
        )

        # 4b. Revise scenes with quality issues
        for scene in scenes:
            scene_num = scene["scene_num"]
            if scene_num in skip_scenes:
                print(f"  [pass2] Scene {scene_num}: SKIPPED", file=sys.stderr)
                continue

            feedback = build_quality_feedback(scene, quality, scenes)
            if not feedback:
                continue

            print(f"\n[pass2] Revising scene {scene_num} — {scene['filename']}...", file=sys.stderr)
            print(f"  [pass2] Feedback: {feedback[:200]}...", file=sys.stderr)
            t0 = time.perf_counter()

            try:
                revised_text = revise_scene_pass2(
                    scene, feedback, scenes, quality, model=revision_model
                )
                if revised_text is None:
                    continue

                original_wc = scene["word_count"]
                write_scene(scene, revised_text, project_dir, "quality")
                revised_wc = len(re.findall(r'\b\w+\b', revised_text))
                elapsed = time.perf_counter() - t0

                # Update scene in memory
                scene["body"] = revised_text
                scene["raw"] = scene["path"].read_text(encoding="utf-8")
                scene["word_count"] = revised_wc
                scene["frontmatter"]["word_count"] = str(revised_wc)

                pass2_changes.append({
                    "scene_num": scene_num,
                    "original_wc": original_wc,
                    "revised_wc": revised_wc,
                    "time_seconds": round(elapsed, 1),
                    "feedback_summary": feedback[:200],
                })
                print(
                    f"  [pass2] Done: {original_wc} → {revised_wc} words ({elapsed:.1f}s)",
                    file=sys.stderr,
                )

            except Exception as e:
                print(f"  [pass2] ERROR revising scene {scene_num}: {e}", file=sys.stderr)
                pass2_changes.append({
                    "scene_num": scene_num,
                    "original_wc": scene["word_count"],
                    "revised_wc": scene["word_count"],
                    "error": str(e),
                })

        print(f"\n[pass2] Complete. {len(pass2_changes)} scenes revised.", file=sys.stderr)

    # 5. Re-read final state for report
    scenes_final = read_scenes(project_dir)

    # 6. Write revision report
    print("\n[report] Writing revision report...", file=sys.stderr)
    report_path = write_report(
        project_dir,
        scenes_original,
        scenes_final,
        notes,
        quality,
        pass1_changes,
        pass2_changes,
        skip_scenes,
    )
    print(f"[report] Report written: {report_path}", file=sys.stderr)

    # 7. Final summary
    print("\n=== REVISION PIPELINE COMPLETE ===", file=sys.stderr)
    print(f"Pass 1: {len(pass1_changes)} scenes revised", file=sys.stderr)
    print(f"Pass 2: {len(pass2_changes)} scenes revised", file=sys.stderr)
    print(f"Report: {report_path}", file=sys.stderr)
    print(f"Backups: {project_dir / 'scenes' / backup_name}", file=sys.stderr)

    return 0


def main():
    parser = argparse.ArgumentParser(
        description="Two-pass revision pipeline for Loom story projects."
    )
    parser.add_argument("--project", required=True, help="Project slug (e.g. quarry)")
    parser.add_argument(
        "--pass",
        dest="passes",
        choices=["both", "general", "quality"],
        default="both",
        help="Which revision pass to run (default: both)",
    )
    parser.add_argument(
        "--skip-scenes",
        type=str,
        default="",
        help="Comma-separated scene numbers to skip (e.g. 1,9)",
    )
    parser.add_argument(
        "--backup-name",
        type=str,
        default=None,
        help="Backup directory name (default: pre-revision-YYYY-MM-DD)",
    )
    parser.add_argument(
        "--analysis-model",
        type=str,
        default=None,
        help="Model override for the general-notes analysis pass. Pins the "
             "model class for this run (D16: makes a chain step's tier "
             "CONTROLLING rather than advisory). Omit to use the configured "
             "default.",
    )
    parser.add_argument(
        "--revision-model",
        type=str,
        default=None,
        help="Model override for the scene revision passes (pass 1 and pass 2). "
             "Pins the model class for this run (D16). Omit to use the "
             "configured default.",
    )
    args = parser.parse_args()

    skip = set()
    if args.skip_scenes:
        skip = {int(x.strip()) for x in args.skip_scenes.split(",") if x.strip()}

    return run_pipeline(
        project_slug=args.project,
        passes=args.passes,
        skip_scenes=skip,
        backup_name=args.backup_name,
        analysis_model=args.analysis_model,
        revision_model=args.revision_model,
    )


if __name__ == "__main__":
    sys.exit(main())