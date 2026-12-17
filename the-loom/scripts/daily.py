#!/usr/bin/env python3
"""
The Loom — Phase 5: Daily creative production pipeline.

Runs once per day, produces a ~500 word creative draft, saves it to disk, and
prints the full draft text to stdout (so OpenClaw cron delivery.announce can
send it to Telegram).

Usage:
    python3 scripts/daily.py [--date YYYY-MM-DD] [--dry-run]
"""

import argparse
import json
import os
import re
import subprocess
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

import requests

from craft_lessons_lib import extract_active_lessons

PROJECT_DIR = Path(__file__).resolve().parent.parent
MEMORY_DIR = Path.home() / ".openclaw" / "workspace" / "memory"
PENSIVE_DIR = PROJECT_DIR / "pensive"
DRAFT_DIR = PROJECT_DIR / "drafts" / "daily"
CRAFT_FILE = PROJECT_DIR / "craft-lessons.md"
LOG_FILE = PROJECT_DIR / "index" / "build-log.md"

INCISIVE = PROJECT_DIR / "scripts" / "incisive.py"
PYTHON = "/Library/Frameworks/Python.framework/Versions/3.11/bin/python3"
# 2026-09-07: repointed to Muse Glimmer 30B (llama-server, port 4211, 262K context).
# Previous: localhost:4210 (dead since ~Aug 21). Muse Glimmer is a prose-capable
# model — much better suited for creative generation than the coder model.
OLLAMA_URL = "http://localhost:4211/v1/chat/completions"
MODEL = "muse-glimmer-30b"

# --- Creative-prose pack integration (2026-10-03) ---
SYNTAXIS_DIR = Path.home() / ".openclaw" / "workspace" / "projects" / "syntaxis"
PROSE_PACK_DIR = SYNTAXIS_DIR / "packs" / "creative-prose" / "patterns"

# All 7 creative-prose pattern IDs, ordered by dependency.
ALL_PATTERN_IDS = [
    "narrative-voice",
    "scene-construction",
    "prose-style",
    "dialogue-craft",
    "pacing-tension",
    "thematic-resonance",
    "character-interiority",
]

# --- Form rotation: 8 distinct creative forms (2026-10-03) ---
# Each form has hard structural constraints that prevent the model from
# defaulting to the same quiet meditative lyric essay every day.
# Rotated by day-of-year modulo 8.
FORM_TEMPLATES = [
    {
        "name": "microfiction",
        "constraints": (
            "Write a complete short story in 500 words: a named character with a specific want, "
            "an obstacle that creates conflict, a turn (reversal, revelation, or recognition), "
            "and a changed state by the end. Third person, close or objective."
        ),
    },
    {
        "name": "dialogue scene",
        "constraints": (
            "Write a scene that is at least 60% dialogue between two characters. "
            "The conversation must have subtext — they talk around the real subject. "
            "One character wants information; the other withholds it. "
            "End when the power shifts. Use 'said' or no attribution."
        ),
    },
    {
        "name": "fable fragment",
        "constraints": (
            "Write a parable or fable: a concrete ordinary situation, a disruption that "
            "reveals hidden meaning, and resonance that expands outward. No stated moral. "
            "Strip narrative to essentials. A few characters, a single pattern of action."
        ),
    },
    {
        "name": "prose poem",
        "constraints": (
            "Write a prose poem: lyrical, image-driven, no explicit narrative. "
            "Build through accumulation of sensory images rather than plot. "
            "The images should create an emotional landscape, not tell a story."
        ),
    },
    {
        "name": "epistolary",
        "constraints": (
            "Write a letter or journal entry in first person. The narrator has temporal "
            "distance from the events — they are looking back. The voice should sound "
            "like a specific person writing to a specific reader. Include the date "
            "or salutation naturally in the text."
        ),
    },
    {
        "name": "landscape sketch",
        "constraints": (
            "Write a setting-as-protagonist piece: no human character, no dialogue. "
            "The landscape or place is the subject. Build atmosphere through concrete "
            "sensory detail. Time passes. Weather changes. The place has a history "
            "revealed through specific details, not exposition."
        ),
    },
    {
        "name": "character portrait",
        "constraints": (
            "Write a character study: a single person revealed through action, thought, "
            "and gesture. The character has a specific desire and a specific obstacle. "
            "Use free indirect discourse for interiority. Include at least one moment "
            "where the character's thought contradicts their action."
        ),
    },
    {
        "name": "myth rewrite",
        "constraints": (
            "Take a known myth, fairy tale, or biblical narrative and recast it in 500 words. "
            "Change the POV, the setting, or the moral framework. The reader should recognise "
            "the source story transformed. Do not name the source — let the reader discover it."
        ),
    },
]

# --- Pack technique seeds (revised Proposal C, 2026-10-03) ---
# 21 craft challenges, 3 per pack pattern, rotated by day-of-year modulo 21.
# These are NOT theme replacements — they are craft constraints layered on top
# of the memory-derived themes. Each seed names a specific technique from the
# pack and gives the model a concrete structural challenge.
PACK_TECHNIQUE_SEEDS = [
    # narrative-voice
    "write from a distance that shifts — start far, push close, pull back",
    "write a narrator whose voice contradicts the character's self-image",
    "write in objective/dramatic mode — no thoughts, only what a camera sees",
    # scene-construction
    "write a scene where the want is small and the obstacle is enormous",
    "write a scene that enters late and leaves early — skip the arrival, skip the goodbye",
    "write a scene where the turn is a refusal — the character chooses not to act",
    # prose-style
    "write using the long-long-medium-short sentence rhythm pattern",
    "write where every concrete detail is significant — every tree is the tree",
    "write using understatement for high emotion — let pressure hold the feeling",
    # dialogue-craft
    "write dialogue where the subtext is about money but the text is about food",
    "write dialogue where one character answers a different question than asked",
    "write dialogue where politeness is a weapon — formal courtesy that cuts",
    # pacing-tension
    "write a piece where the tension drops before the final rise — the breath matters",
    "write using partial reveals — give half the answer, raise new questions",
    "write where the reader knows more than the character — dramatic irony",
    # thematic-resonance
    "write with one image pattern that transforms across three appearances",
    "write a parable — concrete situation, disruption, resonance, no stated moral",
    "write where attention itself is the theme — the character who notices what others miss",
    # character-interiority
    "write where the character avoids their most important thought — displacement",
    "write a gesture that reveals what the character won't say — excessive care, over-formal politeness",
    "write where interiority contradicts speech — the gap between public and private",
]

# --- Rotation seeds (safety net for empty memory, revised Proposal C) ---
# 30 situation seeds, not mood phrases. Each implies narrative — characters,
# conflict, setting — rather than atmosphere. Used only when memory is truly
# empty and no themes can be extracted.
ROTATION_SEEDS = [
    "the weight of an inherited object",
    "what a room remembers of its former occupant",
    "two people failing to say the important thing",
    "the hour before a decision is made",
    "a return to a place that has changed",
    "the sound of someone else's routine through a wall",
    "what breaks and what holds when a storm comes",
    "the last conversation before someone leaves",
    "a child's question that an adult can't answer",
    "the smell of a house that isn't yours anymore",
    "finding something left behind by a stranger",
    "the moment after a repair that doesn't quite hold",
    "two hands doing the same task for different reasons",
    "the distance between where you are and where you meant to be",
    "a tool whose purpose you've forgotten but whose weight you remember",
    "the silence after music stops",
    "a door that opens onto a different room than expected",
    "the taste of water from a source you can't identify",
    "a path that forks where the map says it doesn't",
    "the weight of a name you chose and can't take back",
    "something assembled from parts that weren't meant to fit",
    "the hour when the house is quiet but not empty",
    "a return phone call that changes the shape of the day",
    "the difference between what was offered and what was needed",
    "a space cleared for something that hasn't arrived yet",
    "the last light before a season changes",
    "a question asked too late to matter",
    "the texture of a day that repeated without meaning to",
    "what a stranger notices that the family doesn't",
    "the moment the instrument becomes the work",
]

# --- Opening technique rotation (ported from scene-dispatcher.py) ---
# 6 techniques, rotated by day-of-year modulo 6.
OPENING_TECHNIQUES = [
    "a concrete sensory image in the setting — not smell or air quality if either was used in the previous two drafts",
    "action — a character is already doing something when the piece begins",
    "dialogue — a line of speech that drops the reader into the middle of a moment",
    "a detail that implies — an object or detail that tells the reader what's happening without stating it directly",
    "character interiority — a thought, perception, or emotional state of the viewpoint character",
    "mid-scene entry — start at the point of conflict, skip arrival and settling-in",
]

# --- Closing technique rotation (ported from scene-dispatcher.py) ---
# 6 techniques, rotated by day-of-year modulo 6 (offset by 3 from opening
# to prevent the same day always pairing the same opening + closing).
CLOSING_TECHNIQUES = [
    "end on a line of dialogue that lands differently after what came before",
    "end on action — a character walking away or doing something decisive",
    "end on an external landscape image — not the same setting as the piece's interior",
    "end on another character's reaction or observation",
    "end on a concrete object or detail that carries the piece's emotional weight",
    "end on a time-skip beat — a short jump forward that reframes the piece",
]


def _chat_payload(prompt: str, temperature: float, max_tokens: int) -> dict:
    """OpenAI-chat payload for Muse Glimmer (reasoning model — needs large max_tokens)."""
    return {
        "model": MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": temperature,
        "max_tokens": max_tokens,
    }


# --- New helper functions (2026-10-03) ---

def load_pack_patterns(pattern_ids: list[str]) -> str:
    """Load creative-prose pack pattern bodies and return as assembled text.

    Ported from scene-dispatcher.py with one change: we inject only the DO and
    DO NOT sections for daily drafts (not the full body) to keep the prompt
    within budget. The full bodies are for scene generation where the model
    has more context. Daily drafts get the constraints, not the theory.
    """
    parts = []
    for pid in pattern_ids:
        pfile = PROSE_PACK_DIR / f"{pid}.json"
        if not pfile.exists():
            continue
        try:
            data = json.loads(pfile.read_text(encoding="utf-8"))
            body = data.get("body", "")
            if not body:
                continue
            # Extract DO and DO NOT sections for compact injection.
            do_match = re.search(r"## DO\s*\n(.+?)(?=\n## |$)", body, re.S)
            dont_match = re.search(r"## DO NOT\s*\n(.+?)(?=\n## |$)", body, re.S)
            name = data.get("name", pid)
            section = f"### {name}\n"
            if do_match:
                section += f"**DO:**{do_match.group(1).strip()}\n"
            if dont_match:
                section += f"**DO NOT:**{dont_match.group(1).strip()}\n"
            if do_match or dont_match:
                parts.append(section)
        except Exception:
            continue
    return "\n\n---\n\n".join(parts) if parts else ""


# --- Form-specific pack selection (Proposal E, 2026-10-03) ---
# Each form gets the 2-3 most relevant patterns. This ensures the craft
# constraints match the form being attempted — dialogue-craft for dialogue
# scenes, character-interiority for character portraits, etc.
FORM_PATTERN_MAP: dict[str, list[str]] = {
    "microfiction":       ["narrative-voice", "scene-construction", "prose-style"],
    "dialogue scene":     ["narrative-voice", "dialogue-craft", "character-interiority"],
    "fable fragment":     ["narrative-voice", "thematic-resonance", "scene-construction"],
    "prose poem":         ["prose-style", "thematic-resonance", "pacing-tension"],
    "epistolary":         ["narrative-voice", "character-interiority", "prose-style"],
    "landscape sketch":   ["prose-style", "thematic-resonance", "pacing-tension"],
    "character portrait": ["narrative-voice", "character-interiority", "prose-style"],
    "myth rewrite":       ["narrative-voice", "thematic-resonance", "scene-construction"],
}


def select_daily_patterns(run_date: date, form_name: str = "") -> list[str]:
    """Select creative-prose patterns for today.

    If form_name is provided and has a mapping, use the form-specific patterns.
    Otherwise fall back to the rotation approach (narrative-voice + 2 rotating).
    """
    if form_name and form_name in FORM_PATTERN_MAP:
        return FORM_PATTERN_MAP[form_name]
    # Fallback: rotation.
    day_of_year = run_date.timetuple().tm_yday
    selected = ["narrative-voice"]
    remaining = [p for p in ALL_PATTERN_IDS if p != "narrative-voice"]
    start = day_of_year % len(remaining)
    for i in range(2):
        selected.append(remaining[(start + i) % len(remaining)])
    return selected


def select_form(run_date: date) -> dict:
    """Select today's form template, rotated by day-of-year modulo 8."""
    day_of_year = run_date.timetuple().tm_yday
    return FORM_TEMPLATES[day_of_year % len(FORM_TEMPLATES)]


def select_opening_technique(run_date: date) -> str:
    """Select today's opening technique, rotated by day-of-year modulo 6."""
    day_of_year = run_date.timetuple().tm_yday
    return OPENING_TECHNIQUES[day_of_year % len(OPENING_TECHNIQUES)]


def select_closing_technique(run_date: date) -> str:
    """Select today's closing technique, rotated with a 3-offset from opening."""
    day_of_year = run_date.timetuple().tm_yday
    return CLOSING_TECHNIQUES[(day_of_year + 3) % len(CLOSING_TECHNIQUES)]


def load_prior_drafts(num_days: int = 7) -> list[dict]:
    """Load the text bodies of the most recent N daily drafts for anti-repetition."""
    if not DRAFT_DIR.exists():
        return []
    drafts = sorted(DRAFT_DIR.glob("*.md"), reverse=True)[:num_days]
    results = []
    for p in drafts:
        raw = p.read_text(encoding="utf-8")
        # Strip frontmatter.
        body = re.sub(r'^---\n.*?\n---\n', '', raw, flags=re.DOTALL).strip()
        results.append({"date": p.stem, "body": body})
    return results


def check_daily_duplication(new_text: str, prior_drafts: list[dict]) -> tuple[list[str], list[str]]:
    """Check a new daily draft against prior drafts for repetition.

    Returns (exact_duplicate_phrases, repeated_opening_patterns).
    Exact duplicates are sentences that appear verbatim (after normalisation)
    in any prior draft. Opening patterns are flagged when the first 80 chars
    of the new draft match a prior draft's opening after normalisation.
    """
    new_body = re.sub(r'^---\n.*?\n---\n', '', new_text, flags=re.DOTALL).strip()
    # Extract sentences from the new draft.
    new_sentences = set()
    for sent in re.findall(r'[A-Z][^.!?\n]{10,}[.!?]', new_body):
        normalized = re.sub(r'[.!?]+$', '', sent.strip().lower())
        normalized = re.sub(r'\s+', ' ', normalized).strip()
        new_sentences.add((normalized, sent))

    exact_duplicates = []
    for prior in prior_drafts:
        prior_body = prior.get("body", "")
        prior_sentences = set()
        for sent in re.split(r'[.!?]', prior_body):
            sent = sent.strip()
            if len(sent) > 15:
                normalized = re.sub(r'\s+', ' ', sent.lower()).strip()
                prior_sentences.add(normalized)
        for norm, original in new_sentences:
            if norm in prior_sentences:
                exact_duplicates.append(original)

    # Check opening near-duplicates (first 80 chars, normalised).
    repeated_openings = []
    new_paras = [p.strip() for p in new_body.split("\n\n") if p.strip()]
    new_opening = new_paras[0][:80] if new_paras else ""
    new_opening_norm = re.sub(r'[^\w\s]', '', new_opening.lower()).strip()
    for prior in prior_drafts:
        prior_paras = [p.strip() for p in prior.get("body", "").split("\n\n") if p.strip()]
        prior_opening = prior_paras[0][:80] if prior_paras else ""
        prior_opening_norm = re.sub(r'[^\w\s]', '', prior_opening.lower()).strip()
        if new_opening_norm and prior_opening_norm and new_opening_norm == prior_opening_norm:
            repeated_openings.append(f"Opening matches draft {prior.get('date', '?')}")

    return exact_duplicates, repeated_openings


def build_banned_images(prior_drafts: list[dict], max_images: int = 20) -> list[str]:
    """Extract repeated sensory images from prior drafts to ban in the next one.

    Looks for common sensory phrases (two-word adjective-noun or noun-noun
    pairs involving sensory domains) that appear across multiple prior drafts.
    """
    # Common sensory phrases that tend to repeat in Muse Glimmer's defaults.
    static_bans = [
        "yellow bar", "thin yellow", "silence is not empty", "silence was not empty",
        "not a lack", "room with the door open", "shade brighter",
        "the day folds", "the ordinary holds",
    ]
    # Build from prior drafts: find adjective-noun pairs that repeat.
    phrase_counts: dict[str, int] = {}
    for prior in prior_drafts:
        body = prior.get("body", "").lower()
        # Simple bigram extraction around sensory words.
        words = re.findall(r'\b\w+\b', body)
        for i in range(len(words) - 1):
            pair = f"{words[i]} {words[i+1]}"
            if any(s in pair for s in ["light", "silence", "water", "air", "dust", "breath", "warm", "cold", "quiet"]):
                phrase_counts[pair] = phrase_counts.get(pair, 0) + 1
    # Phrases appearing in 3+ prior drafts are banned.
    dynamic_bans = [p for p, c in phrase_counts.items() if c >= 3][:max_images]
    return (static_bans + dynamic_bans)[:max_images]


def assess_draft(draft_text: str, form_name: str, prior_drafts: list[dict]) -> dict:
    """Assess a draft against craft criteria. Returns {passed: bool, issues: list}.

    Checks form-specific structural requirements, sentence rhythm variation,
    opening diversity against prior drafts, and banned phrases. Does NOT
    auto-revise — just flags issues for Brett's review in frontmatter and
    stderr.
    """
    issues = []
    body = re.sub(r'^---\n.*?\n---\n', '', draft_text, flags=re.DOTALL).strip()

    # 1. Sentence length variation — rhythm check.
    # Pack defines: short (1-7), medium (10-20), long (30+). For 500-word
    # flash forms, we check for at least one short (< 8) and one medium-long
    # (>= 18) to ensure rhythm variation without demanding full novel-length
    # sentences.
    sentences = [s.strip() for s in re.split(r'[.!?]', body) if len(s.strip()) > 3]
    lengths = [len(s.split()) for s in sentences]
    if lengths:
        if min(lengths) > 10:
            issues.append("No short sentences (all > 10 words) — rhythm is monotonous")
        if max(lengths) < 18:
            issues.append("No medium-long sentences (all < 18 words) — no flowing passages")
    else:
        issues.append("Could not extract sentences — draft may be malformed")

    # 2. Form-specific structural checks.
    if form_name == "dialogue scene":
        # Count dialogue lines (quoted speech).
        dialogue_lines = len(re.findall(r'["\'][^"\']{5,}["\']', body))
        if dialogue_lines < 4:
            issues.append(f"Form is 'dialogue scene' but only {dialogue_lines} dialogue lines found (need 4+)")
        # Check for subtext markers — at least one action beat between dialogue.
        has_action_beat = bool(re.search(r'["\'][^"\']*["\']\s*\n[^"\'\n]{20,}', body))
        if not has_action_beat:
            issues.append("No action beats between dialogue — pure talking heads")

    elif form_name == "microfiction":
        # Check for conflict indicators.
        conflict_markers = ["but", "however", "though", "except", "until", "refused", "no", "not", "never", "without"]
        if not any(m in body.lower() for m in conflict_markers):
            issues.append("No conflict markers found — microfiction needs an obstacle")
        # Check for a turn — reversal/revelation/recognition keywords.
        turn_markers = ["realized", "understood", "saw", "knew", "changed", "different", "no longer", "now", "but now"]
        if not any(m in body.lower() for m in turn_markers):
            issues.append("No turn detected — microfiction needs a reversal, revelation, or recognition")

    elif form_name == "fable fragment":
        # Check that no moral is stated.
        moral_markers = ["therefore", "the lesson", "the moral", "so we learn", "teaches us", "shows us that"]
        if any(m in body.lower() for m in moral_markers):
            issues.append("Stated moral detected — fable fragment should not explain its meaning")

    elif form_name == "prose poem":
        # Check that it's image-driven, not narrative.
        plot_markers = ["then", "after that", "next", "so he", "so she", "therefore", "as a result"]
        if any(m in body.lower() for m in plot_markers):
            issues.append("Plot connectors detected — prose poem should be image-driven, not narrative")

    elif form_name == "epistolary":
        # Check for first-person voice.
        if not re.search(r'\b(I|my|me|we|our|us)\b', body, re.I):
            issues.append("No first-person voice — epistolary requires 'I' or 'we'")

    elif form_name == "landscape sketch":
        # Check that no human character is the focus.
        # This is hard to detect precisely, but if there's dialogue or named character action, flag it.
        if re.search(r'["\'][^"\']{10,}["\']', body):
            issues.append("Dialogue detected — landscape sketch should have no human dialogue")

    elif form_name == "character portrait":
        # Check for interiority markers (free indirect discourse signals).
        interiority_markers = ["stupid", "of course", "obviously", "the nerve", "typical", "always", "never again"]
        thought_tags = re.search(r'\b(she thought|he thought|she wondered|he wondered)\b', body, re.I)
        if thought_tags:
            issues.append("Thought tags detected (she thought/he thought) — character portrait should use free indirect discourse, not explicit tags")
        if not any(m in body.lower() for m in interiority_markers):
            # Not a hard fail — some character portraits use merged consciousness without markers.
            pass

    elif form_name == "myth rewrite":
        # Hard to assess programmatically — just check length and that it exists.
        pass

    # 3. Opening diversity — compare first 3 words against prior drafts.
    if prior_drafts:
        new_words = body.split()[:3]
        for prior in prior_drafts[:3]:
            prior_body = prior.get("body", "").split()[:3]
            if new_words and prior_body and [w.lower() for w in new_words] == [w.lower() for w in prior_body]:
                issues.append(f"Opening words match draft {prior.get('date', '?')}: {' '.join(new_words)}")
                break

    # 4. Banned phrase check — phrases that recur across Muse Glimmer defaults.
    banned_phrases = [
        "silence is not", "silence was not", "not a lack",
        "the day folds", "the ordinary holds",
        "room with the door open", "shade brighter",
    ]
    for phrase in banned_phrases:
        if phrase in body.lower():
            issues.append(f"Banned phrase used: '{phrase}'")

    return {"passed": len(issues) == 0, "issues": issues}


def _chat_text(resp_json: dict) -> str:
    return (resp_json.get("choices") or [{}])[0].get("message", {}).get("content", "")


class DailyPipelineError(Exception):
    pass


def today_str(d: date) -> str:
    return d.strftime("%Y-%m-%d")


def load_memory(d: date) -> str:
    """Read yesterday's memory file if present, otherwise today's."""
    yesterday = d - timedelta(days=1)
    candidates = [yesterday, d]
    for cand in candidates:
        p = MEMORY_DIR / f"{today_str(cand)}.md"
        if p.exists():
            text = p.read_text(encoding="utf-8")
            if text.strip():
                return text
    return ""


def is_system_noise(line: str) -> bool:
    """Detect learning-sweep / error-log / metadata lines that shouldn't become themes."""
    lower = line.lower()
    noise_markers = [
        "detail:", "fix/learning:", "[error]", "[gap]", "[warning]",
        "promotion candidate", "sessions scanned", "corrections found",
        "knowledge gaps found", "promotion candidates", "findings", "summary",
        "tool result from", "ssh post-quantum", "ssh client warning",
        "exec:", "web_search:", "web_fetch:", "edit:", "workboard_",
        "calibre-related", "node invoke timeout", "api quota exceeded",
        "404 fetching", "morning cron outputs", "daily memory log created",
        "agent:main", "subagent:", "workboard-", "session:", "telegram:group:",
        "topic:", "exit 1", "exit code", "validation failed", "must be claimed",
        "dependencies are not done", "artifacts must", "additional properties",
        "content='", "updatedat", "createdat", "position:", "status:",
        "lastheartbeatat", "claim:", "ownerid:", "events:", "metadata:",
        "automation:", "boardid:", "label", "priority:", "date: 20",
        "errors found:", "knowledge gaps found:", "scanned sessions:",
    ]
    return any(m in lower for m in noise_markers)


def has_personal_signal(line: str) -> bool:
    """Heuristic for lines that sound like human daily experience."""
    personal_words = [
        "feel", "felt", "hope", "worry", "wonder", "long", "love", "fear",
        "joy", "sorrow", "tired", "rest", "home", "child", "friend", "wife",
        "husband", "daughter", "son", "mother", "father", "prayed", "prayer",
        "church", "god", "lord", "jesus", "eucharist", "communion",
        "coffee", "walk", "drove", "met", "talked", "wrote", "read", "listened",
        "watched", "made", "ate", "cooked", "garden", "dog", "cat", "tree",
        "sun", "rain", "storm", "wind", "morning", "evening", "night", "dream",
    ]
    first_person = re.search(r"\b(I|we|my|our|us)\b", line, re.I) is not None
    words = set(re.findall(r"\b\w+\b", line.lower()))
    return first_person or bool(words & set(personal_words))


def _rotation_seeds_for_today() -> list[str]:
    """Return rotation seeds for today, used as safety net when memory is empty.

    Returns 3 seeds so abstract_themes() has material to work with.
    """
    # Use a fixed reference date to avoid import-time evaluation issues.
    import datetime as _dt
    today = _dt.date.today()
    day_of_year = today.timetuple().tm_yday
    # Pick 3 consecutive seeds, wrapping around.
    total = len(ROTATION_SEEDS)
    start = day_of_year % total
    return [ROTATION_SEEDS[(start + i) % total] for i in range(3)]


def select_pack_technique_seed(run_date: date) -> str:
    """Return today's pack technique craft challenge, rotated by day-of-year modulo 21."""
    day_of_year = run_date.timetuple().tm_yday
    return PACK_TECHNIQUE_SEEDS[day_of_year % len(PACK_TECHNIQUE_SEEDS)]


def extract_themes(memory_text: str) -> list[str]:
    """Pull 1-3 short theme phrases from the memory text.

    Prefers the Day Log / Notes sections. System-noise lines are filtered,
    but lines that fail has_personal_signal() are NOT hard-rejected — they
    are included at lower score and passed to abstract_themes() which can
    extract creative signal from system-voiced lines (e.g. "conductor gate
    passed" → "what comes into being when you stop watching for it").

    If the file is truly empty, falls back to rotation seeds.
    """
    if not memory_text.strip():
        return _rotation_seeds_for_today()

    lines = memory_text.splitlines()
    section_lines = []
    in_frontmatter = False
    current_section = ""
    for line in lines:
        stripped = line.strip()
        if stripped == "---":
            in_frontmatter = not in_frontmatter
            continue
        if in_frontmatter:
            continue
        if stripped.startswith("##"):
            current_section = stripped.lstrip("#").strip().lower()
            continue
        if stripped.startswith("#") or not stripped:
            continue
        # Drop checkbox lines, URLs, file paths, and pure metadata.
        if stripped.startswith("- ["):
            continue
        if re.search(r"https?://|^/Users/|^/Volumes/|^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", stripped):
            continue
        section_lines.append((current_section, stripped))

    # Score lines by section and content.
    # Key change (revised Proposal C): lines that fail has_personal_signal()
    # are NOT excluded. They get a lower score but are still candidates.
    # The abstract_themes() LLM step can extract the human core from
    # system-voiced lines like "conductor gate passed, scene written".
    scored = []
    for section, line in section_lines:
        weight = 1.0
        if section in {"day log", "notes / scratchpad", "notes", "scratchpad", "end-of-day promotion notes"}:
            weight = 2.5
        elif section in {"learning sweep", "findings", "promotion candidates", "summary", "morning cron outputs", "carried forward"}:
            weight = 0.5  # was 0.2 — raise it so creative work mentioned here is visible

        # Hard-filter only pure system noise (metadata, log entries).
        if is_system_noise(line):
            continue

        # Length score.
        score = len(re.findall(r"\b[a-zA-Z]{4,}\b", line)) * weight
        if has_personal_signal(line):
            score += 5 * weight  # personal signal gets a big boost
        else:
            score += 0.5 * weight  # but non-personal lines still get a small score
        if "?" in line:
            score += 1.5 * weight
        if 20 <= len(line) <= 220:
            scored.append((score, line))

    # If we have ANY scored lines, use them — even if none had personal signal.
    # The abstract_themes() step will handle transforming them.
    if not scored:
        return _rotation_seeds_for_today()

    scored.sort(key=lambda x: x[0], reverse=True)

    # Take top 5 lines (was 3) to give abstract_themes() more raw material.
    themes = []
    for _, line in scored:
        cleaned = re.sub(r"^[-*]\s+", "", line).strip()
        if re.search(r"`[^`]+`|\[|\]|agent:main|subagent:", cleaned):
            continue
        if cleaned and cleaned not in themes and not is_system_noise(cleaned):
            themes.append(cleaned)
        if len(themes) >= 5:
            break

    if not themes:
        return _rotation_seeds_for_today()

    return themes[:3]  # still only send 3 to abstract_themes()


def run_incisive(query: str, top_k: int = 5) -> list[dict]:
    """Call incisive.py --json and return parsed results."""
    cmd = [PYTHON, str(INCISIVE), query, "--json", "--top-k", str(top_k), "--excerpt", "400"]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    except subprocess.TimeoutExpired as e:
        raise DailyPipelineError(f"incisive.py timed out for query: {query}") from e
    except Exception as e:
        raise DailyPipelineError(f"Failed to run incisive.py: {e}") from e

    if result.returncode != 0:
        raise DailyPipelineError(
            f"incisive.py failed for query '{query}': {result.stderr}"
        )

    try:
        data = json.loads(result.stdout)
    except json.JSONDecodeError as e:
        raise DailyPipelineError(
            f"Could not parse incisive.py JSON output: {e}\nOutput: {result.stdout[:500]}"
        ) from e

    return data if isinstance(data, list) else []


def load_latest_pensive(d: date) -> tuple[str, str]:
    """Return (relative_path, best_connection_text) from the most recent Pensive report."""
    PENSIVE_DIR.mkdir(parents=True, exist_ok=True)
    reports = sorted(PENSIVE_DIR.glob("*.md"), key=lambda p: p.name, reverse=True)
    if not reports:
        return "(none)", "No Pensive report available yet."

    latest = reports[0]
    text = latest.read_text(encoding="utf-8")
    # Find the strongest connections / session summary and use it as lateral inspiration.
    # Try the first "## Jump" block, or the "Strongest connections" list.
    jumps = re.split(r"\n## Jump \d+\n", text)
    if len(jumps) > 1:
        selected = jumps[1]
    else:
        selected = text[:1200]

    # Extract the bridge sentence(s) if present.
    bridge_match = re.search(r"\*\*Bridge\*\*:\s*(.+?)(?=\n\n|\n## |$)", selected, re.S)
    if bridge_match:
        connection = bridge_match.group(1).strip().replace("\n", " ")
    else:
        connection = selected.strip().replace("\n", " ")[:600]

    rel = f"pensive/{latest.name}"
    return rel, connection


def load_craft_lessons() -> tuple[list[str], str]:
    """Return (list of active lesson names, default lesson text to apply).

    The active section is parsed by heading LEVEL, not by a hardcoded `### `.
    The approval scripts write lessons as `## DATE — Title` (level 2), so a
    parser looking for `### ` found nothing -- and every daily draft since
    July carried the placeholder "No formal craft lesson recorded yet" in
    its frontmatter. That was the real reason the craft-lesson loop looked
    dead: the lessons were never reaching the generator, even when approved.
    """
    if not CRAFT_FILE.exists():
        CRAFT_FILE.write_text(
            "# Craft Lessons — The Loom\n\n"
            "> Lessons extracted from the corpus that progressively improve creative output.\n"
            "> System drafts lessons as it reads; Brett reviews and approves.\n\n"
            "## Active Lessons\n\n"
            "(No lessons yet — the system will propose lessons as it encounters craft techniques during Incisive and Pensive retrieval.)\n\n"
            "## Retired Lessons\n\n(none)\n",
            encoding="utf-8",
        )

    text = CRAFT_FILE.read_text(encoding="utf-8")
    active_section = extract_active_lessons(text)

    # Lesson headings are `## DATE — Title` (level 2). Accept level 2 and 3
    # so a hand-written lesson can use either.
    lessons = re.findall(r"^#{2,3}\s+(.+)$", active_section, re.M)
    lessons = [l.strip() for l in lessons if l.strip() and "(No lessons yet" not in l]

    if lessons:
        default_lesson = lessons[0]
    else:
        default_lesson = (
            "No formal craft lesson recorded yet; write with concrete imagery, "
            "varied sentence rhythm, and emotional restraint."
        )
        lessons = [default_lesson]

    return lessons, default_lesson


def select_lessons_for_today(lessons: list[str], run_date: date, count: int = 3) -> list[str]:
    """Choose which active lessons to apply today.

    Only the FIRST lesson was ever applied, and it was the same first lesson
    every single day — so a lesson library of twelve produced exactly one
    lesson in rotation. The day's selection now rotates by day-of-year, and
    the lessons that fit the day's form are preferred.

    `lessons` is the list of lesson names in file order. The placeholder is
    returned unchanged.
    """
    if not lessons or lessons[0].startswith("No formal craft lesson"):
        return lessons

    # Rotate the window by day-of-year so different lessons are exercised on
    # different days, and never the same one twice in a row.
    total = len(lessons)
    start = run_date.timetuple().tm_yday % total
    rotated = [lessons[(start + i) % total] for i in range(min(count, total))]
    return rotated


def attribution_string(passage: dict) -> str:
    chapter = passage.get("chapter") or ""
    parts = [passage.get("title"), passage.get("author")]
    if chapter:
        parts.append(chapter)
    return " / ".join(p for p in parts if p)


def count_words(text: str) -> int:
    return len(re.findall(r"\b\w+\b", text))


def abstract_themes(themes: list[str]) -> list[str]:
    """Transform literal/technical themes into poetic, human themes via local LLM.

    This prevents techno-literalism in the creative output by ensuring the
    generation prompt never sees raw technical vocabulary. Instead of 'SSH
    post-quantum KEX warning' the creative prompt receives 'the gap between
    signal and noise — when warnings masquerade as failures.'
    """
    if not themes:
        return ["the texture of an ordinary day"]

    theme_list = "\n".join(f"- {t}" for t in themes)
    abstraction_prompt = f"""You are translating daily notes into poetic seed material for creative writing.

Raw themes from today's notes:
{theme_list}

Transform each theme into a short, evocative phrase (5-12 words) that captures its emotional or philosophical essence. Strip away all technical vocabulary, proper nouns, tool names, and literal references. Think like a poet extracting the human core from mundane experience.

Rules:
- No technology words (no SSH, API, Docker, code, debug, config, server, etc.)
- No tool names or system terminology
- Focus on the human experience underneath: attention, patience, repair, connection, loss, wonder, fatigue, renewal, threshold, etc.
- Each phrase should feel like a line of poetry, not a technical summary
- Return exactly one phrase per line, no numbering or bullets

Examples:
- "SSH warning treated as error" → "the gap between signal and noise"
- "workboard card dependency check failed" → "the weight of unfinished things"
- "morning coffee and quiet before the day begins" → "the small ritual that holds the day open"

Transform these themes:"""

    # Filter out any lines that still contain technical terms
    tech_words = {"ssh", "api", "docker", "code", "debug", "config", "server", "cron", "python",
                  "script", "exec", "workboard", "subagent", "telegram", "nas", "ollama",
                  "embedding", "chunk", "sqlite", "ftf", "ssh", "kex", "stderr", "stdout"}
    payload = _chat_payload(abstraction_prompt, temperature=0.6, max_tokens=2048)
    try:
        resp = requests.post(OLLAMA_URL, json=payload, timeout=120)
        resp.raise_for_status()
        raw = _chat_text(resp.json()).strip()
        lines = [l.strip().strip('"').strip("'").strip("-").strip() for l in raw.splitlines() if l.strip()]
        clean = [l for l in lines if not any(w in l.lower() for w in tech_words)]
        if clean:
            return clean[:3]
    except Exception:
        pass

    # Fallback: simple word replacement if LLM call fails
    fallback_map = {
        "ssh": "the distance between warning and truth",
        "error": "what breaks and what holds",
        "config": "the shape of care",
        "workboard": "the weight of unfinished things",
        "subagent": "the hand that works unseen",
        "cron": "the rhythm of returning tasks",
    }
    result = []
    for t in themes:
        matched = False
        for key, replacement in fallback_map.items():
            if key in t.lower():
                result.append(replacement)
                matched = True
                break
        if not matched:
            # Strip technical-sounding words and keep the rest
            words = [w for w in t.split() if len(w) > 3 and w.lower() not in tech_words]
            if words:
                result.append(" ".join(words[:6]))
    return result[:3] if result else ["the texture of an ordinary day"]


def generate_draft(
    themes: list[str],
    passages: list[dict],
    pensive_connection: str,
    craft_lesson: str,
    pack_text: str = "",
    form_template: dict | None = None,
    opening_technique: str = "",
    closing_technique: str = "",
    banned_images: list[str] | None = None,
    technique_seed: str = "",
) -> str:
    """Call local Ollama to generate the creative draft.

    2026-10-03: Rewritten to inject creative-prose pack patterns, enforce
    form rotation, and apply opening/closing technique rotation with
    anti-repetition constraints. Revised Proposal C adds technique_seed
    as a craft constraint layered on top of memory-derived themes.
    """
    # First, abstract the themes to remove technical literalism.
    abstracted = abstract_themes(themes)
    theme_block = "\n".join(f"- {t}" for t in abstracted)
    passage_block = "\n\n".join(
        f"Passage {i+1} ({attribution_string(p)}):\n{p.get('excerpt', '')}"
        for i, p in enumerate(passages[:3])
    )

    # Form constraints (default to the old free-form behavior if not provided).
    form_name = form_template["name"] if form_template else "free form"
    form_constraints = form_template["constraints"] if form_template else (
        "Write a ~500 word creative work. The form is yours to choose: poem, "
        "microfiction, fable fragment, concept collage, song lyric, short myth. "
        "Let the form emerge from the material."
    )

    # Build banned images string.
    banned_str = "; ".join(banned_images[:12]) if banned_images else "(none)"

    # Build pack injection section.
    pack_section = pack_text if pack_text else "(No craft patterns loaded.)"

    # Opening and closing technique constraints.
    opening_line = f"- Begin with: {opening_technique}." if opening_technique else "- Begin with a concrete sensory image."
    closing_line = f"- End with: {closing_technique}." if closing_technique else "- End with a turn, question, or small revelation. No morals, no summaries."

    prompt = f"""You are a creative writer working in a daily practice of imagination and attention.

SEED THEMES (poetic essence of the day):
{theme_block}

GROUNDED CONTEXT — passages from books that resonate with these themes:

{passage_block}

LATERAL INSPIRATION — an unexpected connection surfaced overnight:
{pensive_connection}

CRAFT CONSTRAINTS — apply these patterns:

{pack_section}

TODAY'S CRAFT CHALLENGE — a specific technique to exercise:
{technique_seed or '(none — apply the patterns above)'}

ACTIVE CRAFT LESSON(S) — apply these today:
{craft_lesson}

## GENERATION TASK

Today's form: {form_name}

{form_constraints}

Hard constraints:
- NEVER mention technology, programming, computers, tools, or the source material directly. The reader must not be able to guess what sources inspired this.
- Use the seed themes as invisible scaffolding — they shape the emotional weather of the piece, not its subject matter.
- The grounded passages provide texture and rhythm, not content to summarize.
{opening_line}
{closing_line}
- BANNED sensory images and phrases (do not use these — they appear in prior drafts): {banned_str}
- Find fresh sensory vocabulary. Use diverse senses: proprioception, balance, taste (non-metallic), peripheral vision, temperature gradients, texture contrast, spatial acoustics.
- Vary sentence length: include at least one sentence under 8 words and one over 20 words.
- Do not repeat sentence structures or phrasings from prior drafts.
- 450-600 words.

Write only the creative piece. No title, no commentary, no explanation."""

    # Muse Glimmer reasoning model: needs ~1500 tokens for reasoning chain + 1000 for output.
    payload = _chat_payload(prompt, temperature=0.8, max_tokens=4096)

    try:
        resp = requests.post(OLLAMA_URL, json=payload, timeout=300)
    except requests.exceptions.ConnectionError as e:
        raise DailyPipelineError(
            f"Could not connect to llama-server at {OLLAMA_URL}. Is it running? ({e})"
        ) from e

    resp.raise_for_status()
    data = resp.json()
    text = _chat_text(data)
    if not text.strip():
        raise DailyPipelineError(f"llama-server returned empty response: {data}")
    return text.strip()


def build_frontmatter(
    d: date,
    themes: list[str],
    passages: list[dict],
    pensive_rel: str,
    craft_lesson: str,
    word_count: int,
    form_name: str = "",
    pattern_ids: list[str] | None = None,
    opening_technique: str = "",
    closing_technique: str = "",
    technique_seed: str = "",
    assessment_issues: list[str] | None = None,
) -> str:
    def yaml_list(items: list[str]) -> str:
        if not items:
            return "  - (none)"
        return "\n".join(f"  - \"{item.replace(chr(34), chr(92)+chr(34))}\"" for item in items)

    def lesson_lines(block: str) -> list[str]:
        """Normalize a lesson block into a list of lesson names.

        The block may be a single lesson name, or a multi-line bullet list
        built by select_lessons_for_today(). Strip the leading bullet so
        yaml_list does not produce '- "- Lesson"'.
        """
        lines = [l.strip() for l in block.splitlines() if l.strip()]
        return [l.lstrip("- ").strip() for l in lines] or [block.strip()]

    sources = [attribution_string(p) for p in passages[:3]]
    source_theme = " / ".join(themes)
    # Build optional fields for form/pattern tracking.
    form_line = f'form: "{form_name}"\n' if form_name else ""
    patterns_line = ""
    if pattern_ids:
        patterns_line = f"patterns:\n{yaml_list(pattern_ids)}\n"
    opening_line = f'opening_technique: "{opening_technique}"\n' if opening_technique else ""
    closing_line = f'closing_technique: "{closing_technique}"\n' if closing_technique else ""
    seed_line = f'technique_seed: "{technique_seed.replace(chr(34), chr(92)+chr(34))}"\n' if technique_seed else ""
    # Assessment line: show pass/fail and issue count.
    if assessment_issues is not None:
        if assessment_issues:
            assessment_line = f'assessment: "ISSUES ({len(assessment_issues)})"\nassessment_issues:\n{yaml_list(assessment_issues)}\n'
        else:
            assessment_line = 'assessment: "PASSED"\n'
    else:
        assessment_line = ""
    return f"""---
date: {today_str(d)}
cadence: daily
source_theme: "{source_theme.replace(chr(34), chr(92)+chr(34))}"
{form_line}{patterns_line}{seed_line}loom_sources:
{yaml_list(sources)}
craft_lessons_applied:
{yaml_list(lesson_lines(craft_lesson))}
vault_sources:
  - "memory/{today_str(d - timedelta(days=1))}.md"
pensive_session: "{pensive_rel}"
word_count: {word_count}
{opening_line}{closing_line}{assessment_line}status: draft
---
"""


def append_log(message: str) -> None:
    timestamp = datetime.now().astimezone().strftime("%Y-%m-%d %H:%M %Z")
    line = f"\n## {timestamp} — {message}"
    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def main() -> int:
    parser = argparse.ArgumentParser(description="The Loom daily creative production pipeline.")
    parser.add_argument("--date", type=str, help="Override date (YYYY-MM-DD). Defaults to today.")
    parser.add_argument("--dry-run", action="store_true", help="Generate but do not save to disk.")
    args = parser.parse_args()

    if args.date:
        try:
            run_date = datetime.strptime(args.date, "%Y-%m-%d").date()
        except ValueError:
            print("Error: --date must be YYYY-MM-DD", file=sys.stderr)
            return 1
    else:
        run_date = date.today()

    try:
        # 1. Collect recent inputs.
        memory_text = load_memory(run_date)
        themes = extract_themes(memory_text)
        print(f"Themes from memory ({today_str(run_date)}): {themes}", file=sys.stderr)

        # 2. Incisive queries for each theme.
        all_passages: list[dict] = []
        seen_chunk_ids = set()
        for theme in themes[:3]:
            results = run_incisive(theme, top_k=5)
            for r in results:
                cid = r.get("chunk_id")
                if cid in seen_chunk_ids:
                    continue
                seen_chunk_ids.add(cid)
                all_passages.append(r)
            if len(all_passages) >= 9:
                break

        # Take the top 3 by score across all theme queries.
        all_passages.sort(key=lambda x: x.get("score", 0), reverse=True)
        selected_passages = all_passages[:3]
        print(
            f"Selected {len(selected_passages)} grounded passage(s) from {len(all_passages)} total.",
            file=sys.stderr,
        )

        # 3. Pensive read.
        pensive_rel, pensive_connection = load_latest_pensive(run_date)
        print(f"Pensive session: {pensive_rel}", file=sys.stderr)

        # 4. Craft lessons.
        craft_lessons, craft_lesson = load_craft_lessons()
        selected_lessons = select_lessons_for_today(craft_lessons, run_date, count=3)
        craft_lesson_block = "\n".join(f"- {l}" for l in selected_lessons)
        print(f"Applying {len(selected_lessons)} craft lesson(s): {selected_lessons}", file=sys.stderr)

        # 4b. Creative-prose pack patterns (2026-10-03).
        # 4c. Form and technique rotation (2026-10-03).
        form_template = select_form(run_date)

        # 4b. Creative-prose pack patterns — form-specific selection (Proposal E).
        pattern_ids = select_daily_patterns(run_date, form_name=form_template["name"])
        pack_text = load_pack_patterns(pattern_ids)
        print(f"Loaded {len(pattern_ids)} pack patterns for form '{form_template['name']}': {', '.join(pattern_ids)}", file=sys.stderr)
        opening_tech = select_opening_technique(run_date)
        closing_tech = select_closing_technique(run_date)
        print(f"Form: {form_template['name']}, opening: {opening_tech[:40]}...", file=sys.stderr)

        # 4d. Pack technique seed — craft constraint layered on memory themes (revised Proposal C).
        technique_seed = select_pack_technique_seed(run_date)
        print(f"Technique seed: {technique_seed[:60]}...", file=sys.stderr)

        # 4e. Anti-repetition: load prior drafts and build banned images (2026-10-03).
        prior_drafts = load_prior_drafts(num_days=7)
        banned_images = build_banned_images(prior_drafts)
        if prior_drafts:
            print(f"Loaded {len(prior_drafts)} prior drafts for anti-repetition, {len(banned_images)} banned images", file=sys.stderr)

        # 5. Generate.
        draft_body = generate_draft(
            themes,
            selected_passages,
            pensive_connection,
            craft_lesson_block,
            pack_text=pack_text,
            form_template=form_template,
            opening_technique=opening_tech,
            closing_technique=closing_tech,
            banned_images=banned_images,
            technique_seed=technique_seed,
        )
        word_count = count_words(draft_body)

        # 5b. Post-generation duplication check (2026-10-03).
        if prior_drafts:
            dupes, opening_matches = check_daily_duplication(draft_body, prior_drafts)
            if dupes or opening_matches:
                if opening_matches:
                    print(f"[warning] Opening duplication detected: {opening_matches}", file=sys.stderr)
                if dupes:
                    print(f"[warning] {len(dupes)} duplicated sentences found:", file=sys.stderr)
                    for d in dupes[:5]:
                        print(f"  -> {d[:100]}", file=sys.stderr)
                # Auto-revise with anti-repetition feedback.
                revise_prompt = (
                    "The draft contains duplicated sentences or a repeated opening from a prior draft. "
                    "Rewrite the opening with a completely different technique and rephrase any duplicated sentences. "
                    f"Do not reuse phrasing from prior drafts. Form: {form_template['name']}. "
                    f"Opening technique: {opening_tech}. Closing technique: {closing_tech}."
                )
                print("[info] Auto-revising to remove duplications...", file=sys.stderr)
                revised_body = generate_draft(
                    themes,
                    selected_passages,
                    pensive_connection,
                    craft_lesson_block,
                    pack_text=pack_text,
                    form_template=form_template,
                    opening_technique=opening_tech,
                    closing_technique=closing_tech,
                    banned_images=banned_images + [d[:50] for d in dupes],
                    technique_seed=technique_seed,
                )
                # Re-check after revision.
                dupes2, opening_matches2 = check_daily_duplication(revised_body, prior_drafts)
                if not dupes2 and not opening_matches2:
                    print("[info] Duplication resolved after revision.", file=sys.stderr)
                    draft_body = revised_body
                    word_count = count_words(draft_body)
                else:
                    print("[warning] Duplication persists after revision. Manual review needed.", file=sys.stderr)
            else:
                print("[info] No duplications detected against prior drafts.", file=sys.stderr)

        # 5c. Quality assessment gate (Proposal B, 2026-10-03).
        assessment = assess_draft(draft_body, form_template["name"], prior_drafts)
        if assessment["passed"]:
            print(f"[assessment] PASSED — all craft criteria met", file=sys.stderr)
        else:
            print(f"[assessment] ISSUES ({len(assessment['issues'])}):", file=sys.stderr)
            for issue in assessment["issues"]:
                print(f"  - {issue}", file=sys.stderr)

        # 6. Save draft.
        frontmatter = build_frontmatter(
            run_date,
            themes,
            selected_passages,
            pensive_rel,
            craft_lesson_block,
            word_count,
            form_name=form_template["name"],
            pattern_ids=pattern_ids,
            opening_technique=opening_tech,
            closing_technique=closing_tech,
            technique_seed=technique_seed,
            assessment_issues=assessment["issues"],
        )
        full_draft = frontmatter + "\n" + draft_body + "\n"

        if not args.dry_run:
            DRAFT_DIR.mkdir(parents=True, exist_ok=True)
            draft_path = DRAFT_DIR / f"{today_str(run_date)}.md"
            draft_path.write_text(full_draft, encoding="utf-8")
            print(f"Saved draft to {draft_path}", file=sys.stderr)
            append_log(
                f"Phase 5 daily draft generated: drafts/daily/{today_str(run_date)}.md "
                f"({word_count} words, form={form_template['name']}, model {MODEL})"
            )
        else:
            print("Dry run: draft not saved.", file=sys.stderr)

        # 7. Print full draft to stdout for cron delivery.
        print(full_draft)
        return 0

    except DailyPipelineError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    except Exception as e:
        print(f"Unexpected error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
