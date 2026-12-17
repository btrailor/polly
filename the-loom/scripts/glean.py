#!/usr/bin/env python3
"""
The Loom — Craft Lesson Gleaner (Option B: targeted Incisive pass).

Deliberately hunts technique-rich passages in the ebook corpus, extracts craft
lessons from them using a local LLM, and writes candidate lessons to a pending
review file. Nothing is promoted to the active craft-lessons.md without Brett's
approval.

Usage:
    python3 scripts/glean.py [--queries N] [--per-query K] [--dry-run]

Recommended cron: run once per day after the index update and after Pensive,
since Pensive already exercises the index. This script does not depend on
Pensive output; it issues its own targeted Incisive queries.
"""

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from datetime import date, datetime
from pathlib import Path
from typing import Optional

import requests

from loom_config import load_config

PROJECT_DIR = Path(__file__).resolve().parent.parent
CRAFT_FILE = PROJECT_DIR / "craft-lessons.md"
PENDING_FILE = PROJECT_DIR / "pending" / "craft-lessons-pending.md"
FICTION_PENDING_FILE = PROJECT_DIR / "pending" / "fiction-exemplars-pending.md"
MINED_HISTORY_FILE = PROJECT_DIR / "pending" / "mined-history.json"
LOG_FILE = PROJECT_DIR / "index" / "build-log.md"
CLASSIFICATION_FILE = PROJECT_DIR / "index" / "book-classification.json"
INCISIVE = PROJECT_DIR / "scripts" / "incisive.py"
PYTHON = "/Library/Frameworks/Python.framework/Versions/3.11/bin/python3"

# Load generation endpoint from config (Polly-Router by default)
_cfg = load_config()
OLLAMA_URL = _cfg.get("generation_url", "http://localhost:4200/v1/chat/completions")
MODEL = _cfg.get("generation_model", "auto")

# Expanded roster of 56 craft-technique queries. Each run cycles the start index
# so the whole corpus is gradually explored without overwhelming one session.
# The more queries, the more passages get explored before repeats.
TECHNIQUE_QUERIES = [
    # Narration & POV
    "first-person narration voice and distance",
    "third-person limited narration and emotional distance",
    "point of view shifts and limited omniscience",
    "unreliable narrator and narrative trust",
    "second-person narration and reader immersion",
    # Show vs tell
    "show don't tell concrete sensory imagery",
    "gesture as interiority and character revelation",
    "body language and physical tells in fiction",
    # Dialogue
    "dialogue subtext and unspoken tension",
    "interruption and overlapping dialogue",
    "dialect and register shifting in dialogue",
    # Prose style
    "sentence rhythm and cadence in prose",
    "fragment sentences and staccato pacing",
    "long flowing sentences and sustained prose",
    "parallel syntax for contrast and rhythm",
    "metaphorical verb choice and active verbs",
    # Scene structure
    "scene structure beginning middle end",
    "three-act scene structure and turning points",
    "transition between scenes and time jumps",
    "entry late exit early in scene craft",
    # Emotional craft
    "emotional restraint and understatement",
    "pathos and bathos in fiction",
    "yearning and longing expressed indirectly",
    "grief and loss conveyed through objects",
    # Symbol & image
    "metaphor and symbol in literary fiction",
    "objective correlative and emotion through objects",
    "recurring images and motif in narrative",
    "defamiliarization and making the familiar strange",
    # Character
    "character interiority and free indirect discourse",
    "character revealed through small actions",
    "contradiction and complexity in characterization",
    "vulnerability and weakness as character depth",
    # Setting & world
    "setting as emotional atmosphere",
    "landscape as mirror of interior state",
    "worldbuilding through casual detail not exposition",
    # Pacing & tension
    "pacing through paragraph breaks and white space",
    "suspense through delayed revelation",
    "tension through what characters don't say",
    "quiet moments before dramatic climax",
    # Openings & endings
    "opening hook and narrative promise",
    "ending with resonance or reverberation",
    "circular ending returning to opening image",
    # Repetition & contrast
    "repetition and refrain for emphasis",
    "contrast and juxtaposition for meaning",
    "juxtaposition of sacred and profane",
    # Silence & space
    "humility and silence in storytelling",
    "silence as narrative tool and tension",
    "white space and what is left unsaid",
    # Theme & philosophy
    "spiritual longing expressed indirectly",
    "the sacred in ordinary daily life",
    "community and belonging in narrative",
    "resistance and autonomy as theme",
    "parable and fable structure",
    # Structure & form
    "negative capability and ambiguity in fiction",
    "dramatic irony and reader knowledge gap",
    "frame narrative and nested storytelling",
    "nonlinear chronology and memory in fiction",
]

DEFAULT_QUERIES_PER_RUN = 4
DEFAULT_PER_QUERY = 5
DEFAULT_MAX_CANDIDATES = 6

# Size of the ranked result pool fetched per query.
#
# The old scheme used an OFFSET into the result list, and that had a fatal
# property: run_incisive() fell back to `results[:top_k]` whenever the offset
# ran past the end of the list. Every chunk in that fallback had already been
# mined, so the caller skipped all of them, mined_for_query never grew, the
# offset never advanced, and the query was permanently dead -- producing
# "no new candidates" on every run, forever.
#
# A POOL has no such ceiling: we fetch the top N ranked results, skip the ones
# already mined, and the pool GROWS as the query gets mined, so each run
# reaches deeper into the ranking.
POOL_BASE = 40
POOL_MAX = 250

# Rephrased queries for fiction mode: find *demonstrations* of technique,
# not passages *about* technique. Same 56 territories, phrased to match scenes
# and passages in novels/poetry rather than craft manuals.
FICTION_QUERIES = [
    # Narration & POV
    "a first-person narrator whose voice reveals their personality",
    "close third-person narration showing a character s inner state",
    "a scene where the narrative perspective shifts between characters",
    "a narrator whose account cannot be fully trusted",
    "second-person narration placing the reader inside the scene",
    # Show vs tell
    "a passage that conveys emotion through concrete sensory detail without naming the emotion",
    "a character s gesture or movement that reveals their inner state",
    "body language that contradicts what a character says",
    # Dialogue
    "a conversation where what is unsaid matters more than what is said",
    "dialogue where characters interrupt or talk past each other",
    "a character whose speech changes register depending on who they address",
    # Prose style
    "a passage where sentence rhythm mirrors the emotional content",
    "fragment sentences used to convey urgency or shock",
    "a long sustained sentence that builds emotional intensity",
    "parallel syntax used to contrast two ideas or images",
    "unexpected verb choices that animate a scene",
    # Scene structure
    "a complete scene with clear beginning middle and end",
    "a scene with a turning point that changes the stakes",
    "a time transition between scenes that conveys passage of time",
    "a scene that begins in the middle of action and ends before resolution",
    # Emotional craft
    "a passage that conveys powerful emotion through understatement",
    "a passage that evokes pity or sadness through specific detail",
    "a character s longing expressed through objects or actions",
    "grief conveyed through a character s interaction with an object",
    # Symbol & image
    "a metaphor that deepens the meaning of a scene",
    "objects that carry the emotional weight of a scene",
    "an image that recurs and accumulates meaning across a passage",
    "a passage that makes an ordinary object or action feel strange",
    # Character
    "free indirect discourse blending narrator and character thought",
    "a character revealed through a small specific action",
    "a character acting in contradiction with their stated beliefs",
    "a moment of vulnerability that deepens a character",
    # Setting & world
    "a setting that establishes emotional atmosphere",
    "landscape that mirrors a character s inner state",
    "worldbuilding conveyed through casual detail rather than exposition",
    # Pacing & tension
    "paragraph breaks used to control pacing and emphasis",
    "suspense created by withholding information from the reader",
    "tension in a scene from what characters withhold",
    "a quiet domestic moment before a dramatic turn",
    # Openings & endings
    "an opening that establishes narrative promise in a few sentences",
    "an ending that resonates beyond its immediate context",
    "an ending that returns to the opening image or scene",
    # Repetition & contrast
    "repetition used for emphasis or emotional accumulation",
    "juxtaposition of contrasting images to create meaning",
    "the sacred and the profane placed side by side",
    # Silence & space
    "a passage where narrative restraint creates emotional power",
    "silence between characters that creates tension",
    "what a passage leaves unsaid that gives it power",
    # Theme & philosophy
    "spiritual longing expressed through mundane detail",
    "the sacred discovered within an ordinary daily act",
    "a scene depicting belonging or exclusion within a community",
    "a character s resistance to authority or expectation",
    "a passage with parable-like structure carrying a moral weight",
    # Structure & form
    "a passage that sustains ambiguity without resolving it",
    "dramatic irony where the reader knows more than the character",
    "a frame narrative or nested story structure",
    "nonlinear chronology that mimics the movement of memory",
]


class GleanError(Exception):
    pass


# --- Classification loading for mode-based filtering ---

def load_classification() -> dict[str, list[str]]:
    """Load book-classification.json and return book_id sets by subcategory.

    Returns a dict mapping subcategory names to lists of book_id strings:
      {"craft-reference": [...], "fiction-poetry": [...]}

    If the classification file is missing or unparseable, returns empty sets
    and a warning is printed. The gleaner will fall back to unfiltered mode.
    """
    if not CLASSIFICATION_FILE.exists():
        print(f"[warning] {CLASSIFICATION_FILE} not found — no category filtering", file=sys.stderr)
        return {}
    try:
        data = json.loads(CLASSIFICATION_FILE.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as e:
        print(f"[warning] Could not parse classification file: {e}", file=sys.stderr)
        return {}

    result: dict[str, list[str]] = {}
    for book in data:
        sub = book.get("subcategory")
        if not sub:
            continue
        bid = str(book.get("book_id", ""))
        if bid:
            result.setdefault(sub, []).append(bid)
    return result


def _chat_payload(prompt: str, temperature: float = 0.4, max_tokens: int = 2048) -> dict:
    # Muse Glimmer is a reasoning model — needs large max_tokens for reasoning + output.
    return {
        "model": MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": temperature,
        "max_tokens": max_tokens,
    }


def _chat_text(resp_json: dict) -> str:
    return (resp_json.get("choices") or [{}])[0].get("message", {}).get("content", "")


def today_str(d: date) -> str:
    return d.strftime("Y%-%m-%d")


def append_log(message: str) -> None:
    timestamp = datetime.now().astimezone().strftime("%Y-%m-%d %H:%M %Z")
    line = f"\n## {timestamp} — {message}"
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def load_existing_lessons() -> set[str]:
    """Return normalized dedup keys for all lessons already active or pending."""
    keys: set[str] = set()
    for path in (CRAFT_FILE, PENDING_FILE):
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        # Extract Source lines and the ### lesson title to form a dedup key.
        # We normalize by lowercasing technique + source attribution.
        # A lesson entry starts with '### ' and ends before the next '### ' or '## '.
        for block in re.split(r"\n(?=###\s+)", text):
            title_match = re.search(r"^###\s+(.+?)\s*$", block, re.M)
            source_match = re.search(r"\*\*Source\*\*:\s*(.+?)\n", block)
            if title_match and source_match:
                title = title_match.group(1).strip().lower()
                source = source_match.group(1).strip().lower()
                key = f"{title}::{source}"
                keys.add(_dedup_key(key))
    return keys


def load_existing_from_file(path: Path) -> set[str]:
    """Load dedup keys from a single pending/exemplar file."""
    keys: set[str] = set()
    if not path.exists():
        return keys
    text = path.read_text(encoding="utf-8")
    for block in re.split(r"\n(?=###\s+)", text):
        title_match = re.search(r"^###\s+(.+?)\s*$", block, re.M)
        source_match = re.search(r"\*\*Source\*\*:\s*(.+?)\n", block)
        if title_match and source_match:
            title = title_match.group(1).strip().lower()
            source = source_match.group(1).strip().lower()
            keys.add(_dedup_key(f"{title}::{source}"))
    return keys


def _dedup_key(text: str) -> str:
    """Normalize a technique+source string for deduplication."""
    # Drop dates, punctuation, and collapse whitespace.
    text = re.sub(r"^\d{4}-\d{2}-\d{2}\s*[-–—]\s*", "", text)
    text = re.sub(r"[^\w\s]", " ", text)
    text = re.sub(r"\s+", " ", text).strip().lower()
    return text


def load_mined_history() -> dict[str, list[str]]:
    """Load the persisted (query -> [chunk_id]) mined history.

    Returns a dict mapping query strings to lists of chunk_ids that have
    already been mined for that query. If the file doesn't exist, returns {}.
    """
    if not MINED_HISTORY_FILE.exists():
        return {}
    try:
        return json.loads(MINED_HISTORY_FILE.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}


def save_mined_history(history: dict[str, list[str]]) -> None:
    """Persist the mined history to disk."""
    MINED_HISTORY_FILE.parent.mkdir(parents=True, exist_ok=True)
    MINED_HISTORY_FILE.write_text(
        json.dumps(history, indent=2, sort_keys=True), encoding="utf-8"
    )


def get_mined_chunks(history: dict[str, list[str]], query: str) -> set[str]:
    """Return the set of chunk_ids already mined for a given query."""
    return set(history.get(query, []))


def record_mined_chunk(history: dict[str, list[str]], query: str, chunk_id: str) -> None:
    """Record a chunk_id as mined for a given query."""
    if query not in history:
        history[query] = []
    if chunk_id not in history[query]:
        history[query].append(chunk_id)


def load_existing_chunk_ids() -> set[str]:
    """Return all chunk_ids already present in active or pending lessons.

    This provides a global dedup: even if a chunk was mined under a different
    query, we don't re-extract from the same passage.
    """
    chunk_ids: set[str] = set()
    for path in (CRAFT_FILE, PENDING_FILE):
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        for m in re.finditer(r"\*\*Chunk\*\*:\s*`([^`]+)`", text):
            chunk_ids.add(m.group(1))
    return chunk_ids


def _deprecated_run_incisive_offset(query: str, top_k: int = 5, offset: int = 0) -> list[dict]:
    """Call incisive.py --json and return parsed results.

    DEPRECATED: superseded by run_incisive_pool(). The offset scheme here
    could not advance past the end of the result list, which is what starved
    the gleaner. Kept only for reference; nothing calls it.
    """
    fetch_k = top_k + offset
    cmd = [
        PYTHON,
        str(INCISIVE),
        query,
        "--json",
        "--top-k",
        str(fetch_k),
        "--excerpt",
        "700",
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    except subprocess.TimeoutExpired as e:
        raise GleanError(f"incisive.py timed out for query: {query}") from e
    except Exception as e:
        raise GleanError(f"Failed to run incisive.py: {e}") from e

    if result.returncode != 0:
        raise GleanError(
            f"incisive.py failed for query '{query}': {result.stderr[:500]}"
        )

    try:
        data = json.loads(result.stdout)
    except json.JSONDecodeError as e:
        raise GleanError(
            f"Could not parse incisive.py JSON output: {e}\nOutput: {result.stdout[:500]}"
        ) from e

    results = data if isinstance(data, list) else []
    # Apply offset: return a different slice of the ranked results each run.
    if offset > 0 and len(results) > offset:
        return results[offset : offset + top_k]
    return results[:top_k]


def run_incisive_pool(query: str, top_k: int = POOL_BASE) -> list[dict]:
    """Fetch the top `top_k` ranked results for a query, with no offset slicing.

    Replaces the offset scheme, which could not advance past the end of the
    result list and therefore froze on the same top results forever.
    """
    cmd = [
        PYTHON,
        str(INCISIVE),
        query,
        "--json",
        "--top-k",
        str(top_k),
        "--excerpt",
        "700",
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    except subprocess.TimeoutExpired as e:
        raise GleanError(f"incisive.py timed out for query: {query}") from e
    except Exception as e:
        raise GleanError(f"Failed to run incisive.py: {e}") from e

    if result.returncode != 0:
        raise GleanError(
            f"incisive.py failed for query '{query}': {result.stderr[:500]}"
        )

    try:
        data = json.loads(result.stdout)
    except json.JSONDecodeError as e:
        raise GleanError(
            f"Could not parse incisive.py JSON output: {e}\nOutput: {result.stdout[:500]}"
        )

    return data if isinstance(data, list) else []


def rank_passages(passages: list[dict]) -> list[dict]:
    """Boost passages that look technique-rich (has examples, concrete actions)."""
    scored = []
    for p in passages:
        text = p.get("excerpt", "")
        score = p.get("score", 0.0)
        # Heuristic boosts.
        boost = 0.0
        lower = text.lower()
        # Concrete craft markers.
        if any(w in lower for w in ["image", "sentence", "scene", "dialogue", "voice", "point of view"]):
            boost += 0.03
        # Passages that contain an example or quotation.
        if '"' in text or "'" in text or "for example" in lower:
            boost += 0.02
        # Prefer medium-length excerpts that are substantial but not whole chapters.
        length = len(text)
        if 300 <= length <= 1200:
            boost += 0.02
        scored.append({**p, "glean_score": round(score + boost, 4)})
    scored.sort(key=lambda x: x["glean_score"], reverse=True)
    return scored


def extract_lesson(passage: dict, query: str) -> Optional[dict]:
    """Prompt the local LLM to extract a craft lesson from one passage.

    Returns a dict with keys: technique, source, passage, lesson, application.
    Returns None if the model decides the passage is not technique-rich.
    """
    attribution = " / ".join(
        p for p in [passage.get("title"), passage.get("author"), passage.get("chapter")] if p
    )
    excerpt = passage.get("excerpt", passage.get("text", ""))
    if len(excerpt) < 120:
        return None

    prompt = f"""You are a creative-writing craft analyst reading an ebook corpus.

The search query was: "{query}"

Source: {attribution}
Passage:
{excerpt}

If this passage clearly illustrates a specific storytelling or craft technique, extract a lesson in this exact format:

TECHNIQUE: short name of the technique (e.g., "Show, don't tell through gesture")
PASSAGE: a single sentence or short paragraph from the source that best demonstrates it
WHY_IT_WORKS: one concise sentence explaining the effect
HOW_TO_APPLY: one concise sentence telling a writer when to use this

If the passage is NOT a clear demonstration of a craft technique — if it is only summary, abstract philosophy, plot exposition, or a table of contents — reply exactly with: NOT_TECHNIQUE

Your response:"""

    try:
        resp = requests.post(OLLAMA_URL, json=_chat_payload(prompt, temperature=0.35, max_tokens=2048), timeout=120)
    except requests.exceptions.ConnectionError as e:
        raise GleanError(f"Could not connect to llama-server at {OLLAMA_URL}: {e}") from e
    resp.raise_for_status()
    text = _chat_text(resp.json()).strip()

    if not text or "NOT_TECHNIQUE" in text.upper():
        return None

    fields = {}
    for label in ["TECHNIQUE", "PASSAGE", "WHY_IT_WORKS", "HOW_TO_APPLY"]:
        pattern = rf"(?:^|\n)\s*{label}\s*[:\-]\s*(.+?)(?=\n(?:TECHNIQUE|PASSAGE|WHY_IT_WORKS|HOW_TO_APPLY):|\Z)"
        m = re.search(pattern, text, re.S | re.I)
        if m:
            fields[label.lower()] = m.group(1).strip()

    if not fields.get("technique") or not fields.get("passage"):
        return None

    return {
        "technique": fields["technique"],
        "source": attribution,
        "source_title": passage.get("title"),
        "source_author": passage.get("author"),
        "source_chapter": passage.get("chapter"),
        "chunk_id": passage.get("chunk_id"),
        "book_id": passage.get("book_id"),
        "passage": fields["passage"],
        "why_it_works": fields.get("why_it_works", ""),
        "how_to_apply": fields.get("how_to_apply", ""),
        "extracted_from_query": query,
        "extracted_date": date.today().isoformat(),
    }


def extract_exemplar(passage: dict, query: str) -> Optional[dict]:
    """Prompt the local LLM to extract a technique demonstration from a fiction passage.

    Unlike extract_lesson (which asks 'is this passage explaining a technique?'),
    this asks 'is this passage demonstrating a technique?' The prompt references
    the pack's technique categories so the LLM maps demonstrations to known
    territory rather than inventing new labels.

    Returns a dict with keys: technique, source, passage, why_it_works, how_to_apply.
    Returns None if the model decides the passage is not a technique demonstration.
    """
    attribution = " / ".join(
        p for p in [passage.get("title"), passage.get("author"), passage.get("chapter")] if p
    )
    excerpt = passage.get("excerpt", passage.get("text", ""))
    if len(excerpt) < 120:
        return None

    prompt = f"""You are a craft analyst reading a work of fiction or poetry.

The search query was: "{query}"

Source: {attribution}
Passage:
{excerpt}

Does this passage demonstrate a specific creative-writing technique? The technique categories are:
- narrative-voice (POV, distance, reliability, voice)
- scene-construction (entry/exit, turning points, structure)
- prose-style (rhythm, syntax, verb choice, imagery)
- dialogue-craft (subtext, interruption, register)
- pacing-tension (suspense, delay, quiet-before-storm)
- thematic-resonance (symbol, motif, objective correlative)
- character-interiority (free indirect discourse, gesture, contradiction)

If this passage clearly demonstrates one of these techniques in action, extract it in this exact format:

TECHNIQUE: short name of the technique demonstrated (e.g., "Free indirect discourse with judgmental markers")
CATEGORY: one of the seven categories listed above
PASSAGE: the specific sentence or short paragraph from the source that best demonstrates it
WHY_IT_WORKS: one concise sentence explaining how the technique creates its effect in this specific context
HOW_TO_APPLY: one concise sentence telling a writer when to use this technique

If the passage does NOT clearly demonstrate a craft technique — if it is pure plot summary, worldbuilding exposition, or descriptive filler — reply exactly with: NOT_TECHNIQUE

Your response:"""

    try:
        resp = requests.post(OLLAMA_URL, json=_chat_payload(prompt, temperature=0.35, max_tokens=2048), timeout=120)
    except requests.exceptions.ConnectionError as e:
        raise GleanError(f"Could not connect to llama-server at {OLLAMA_URL}: {e}") from e
    resp.raise_for_status()
    text = _chat_text(resp.json()).strip()

    if not text or "NOT_TECHNIQUE" in text.upper():
        return None

    fields = {}
    for label in ["TECHNIQUE", "CATEGORY", "PASSAGE", "WHY_IT_WORKS", "HOW_TO_APPLY"]:
        pattern = rf"(?:^|\n)\s*{label}\s*[:\-]\s*(.+?)(?=\n(?:TECHNIQUE|CATEGORY|PASSAGE|WHY_IT_WORKS|HOW_TO_APPLY):|\Z)"
        m = re.search(pattern, text, re.S | re.I)
        if m:
            fields[label.lower()] = m.group(1).strip()

    if not fields.get("technique") or not fields.get("passage"):
        return None

    return {
        "technique": fields["technique"],
        "category": fields.get("category", ""),
        "source": attribution,
        "source_title": passage.get("title"),
        "source_author": passage.get("author"),
        "source_chapter": passage.get("chapter"),
        "chunk_id": passage.get("chunk_id"),
        "book_id": passage.get("book_id"),
        "passage": fields["passage"],
        "why_it_works": fields.get("why_it_works", ""),
        "how_to_apply": fields.get("how_to_apply", ""),
        "extracted_from_query": query,
        "extracted_date": date.today().isoformat(),
    }


def partition_by_book_ids(passages: list[dict], allowed_ids: set[str]) -> tuple[list[dict], list[dict]]:
    """Split passages into (kept, dropped) by book_id.

    Returns both lists so the caller can record the dropped chunks as mined.
    """
    if not allowed_ids:
        return passages, []
    kept, dropped = [], []
    for p in passages:
        if str(p.get("book_id", "")) in allowed_ids:
            kept.append(p)
        else:
            dropped.append(p)
    return kept, dropped


def filter_by_book_ids(passages: list[dict], allowed_ids: set[str]) -> list[dict]:
    """Post-filter incisive results to only include allowed book_ids."""
    if not allowed_ids:
        return passages
    return [p for p in passages if str(p.get("book_id", "")) in allowed_ids]


def dedup_key(lesson: dict) -> str:
    """Deduplicate by normalized technique + source attribution."""
    return _dedup_key(f"{lesson['technique']}::{lesson['source']}")


def _quote(text: str) -> str:
    """Wrap passage text in one pair of typographic quotes."""
    text = text.strip()
    # Strip any surrounding straight quotes first.
    while (text.startswith('"') and text.endswith('"')) or (text.startswith("'") and text.endswith("'")):
        if len(text) < 2:
            break
        text = text[1:-1].strip()
    return f'"{text}"'


def format_pending_entry(lesson: dict) -> str:
    date_str = lesson.get("extracted_date", date.today().isoformat())
    lines = [
        f"### {date_str} — {lesson['technique']}",
        "",
        f"- **Source**: {lesson['source']}",
        f"- **Chunk**: `{lesson.get('chunk_id', '')}`",
        f"- **Passage**: {_quote(lesson['passage'])}",
        f"- **Lesson**: {lesson['why_it_works']}",
        f"- **Application**: {lesson['how_to_apply']}",
        f"- **Extracted from query**: {lesson.get('extracted_from_query', '')}",
        f"- **Status**: pending",
        "",
    ]
    return "\n".join(lines)


def format_exemplar_entry(lesson: dict) -> str:
    """Format a fiction exemplar entry for the fiction-exemplars pending file."""
    date_str = lesson.get("extracted_date", date.today().isoformat())
    category = lesson.get("category", "")
    lines = [
        f"### {date_str} — {lesson['technique']}",
        "",
        f"- **Source**: {lesson['source']}",
        f"- **Category**: {category}",
        f"- **Chunk**: `{lesson.get('chunk_id', '')}`",
        f"- **Passage**: {_quote(lesson['passage'])}",
        f"- **Why it works**: {lesson['why_it_works']}",
        f"- **How to apply**: {lesson['how_to_apply']}",
        f"- **Extracted from query**: {lesson.get('extracted_from_query', '')}",
        f"- **Status**: pending",
        "",
    ]
    return "\n".join(lines)


def ensure_pending_file() -> None:
    PENDING_FILE.parent.mkdir(parents=True, exist_ok=True)
    if not PENDING_FILE.exists():
        PENDING_FILE.write_text(
            "# Craft Lesson Candidates — Pending Review\n\n"
            "> These lessons were extracted by the Loom gleaner from craft-reference books.\n"
            "> Review and approve entries before they enter `../craft-lessons.md`.\n\n"
            "Use `scripts/approve-craft-lessons.py` to promote approved candidates.\n\n",
            encoding="utf-8",
        )


def ensure_fiction_pending_file() -> None:
    FICTION_PENDING_FILE.parent.mkdir(parents=True, exist_ok=True)
    if not FICTION_PENDING_FILE.exists():
        FICTION_PENDING_FILE.write_text(
            "# Fiction Exemplar Candidates — Pending Review\n\n"
            "> These exemplars were extracted by the Loom gleaner from fiction and poetry.\n"
            "> Each entry shows a technique *demonstrated* in a real passage, not defined.\n"
            "> Review and promote entries to `../fiction-exemplars.md` for use in generation prompts.\n\n",
            encoding="utf-8",
        )


def select_query_subset(run_date: date, total: int, per_run: int, queries: list[str] | None = None) -> list[str]:
    """Rotate the query roster deterministically by date."""
    roster = queries if queries is not None else TECHNIQUE_QUERIES
    # Use day-of-year as offset so each day gets a different slice.
    offset = run_date.timetuple().tm_yday % total
    extended = roster * 2
    return extended[offset : offset + per_run]


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Extract craft-lesson candidates from the Loom ebook corpus."
    )
    parser.add_argument(
        "--queries",
        type=int,
        default=DEFAULT_QUERIES_PER_RUN,
        help=f"Number of technique queries to run this session (default: {DEFAULT_QUERIES_PER_RUN}).",
    )
    parser.add_argument(
        "--per-query",
        type=int,
        default=DEFAULT_PER_QUERY,
        help=f"Top-K results per query to examine (default: {DEFAULT_PER_QUERY}).",
    )
    parser.add_argument(
        "--max-candidates",
        type=int,
        default=DEFAULT_MAX_CANDIDATES,
        help=f"Maximum new candidates to write per run (default: {DEFAULT_MAX_CANDIDATES}).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Generate and print candidates but do not write to pending file.",
    )
    parser.add_argument(
        "--date",
        type=str,
        help="Override date for query rotation (YYYY-MM-DD). Defaults to today.",
    )
    parser.add_argument(
        "--mode",
        type=str,
        default="all",
        choices=["craft", "fiction", "all"],
        help="Filter corpus: craft = craft-reference books only, fiction = fiction/poetry only, all = no filter (default: all).",
    )
    args = parser.parse_args()

    run_date = date.today()
    if args.date:
        try:
            run_date = datetime.strptime(args.date, "%Y-%m-%d").date()
        except ValueError:
            print("Error: --date must be YYYY-MM-DD", file=sys.stderr)
            return 1

    try:
        existing_keys = load_existing_lessons()
        existing_chunk_ids = load_existing_chunk_ids()
        mined_history = load_mined_history()

        # --- Mode-based configuration ---
        # craft: query craft-reference books, use definition-extraction prompt
        # fiction: query fiction/poetry books, use demonstration-extraction prompt
        # all: query everything, use definition-extraction prompt (legacy)
        classification = load_classification()
        allowed_ids: set[str] | None = None
        query_roster: list[str] = TECHNIQUE_QUERIES
        extraction_fn = extract_lesson
        format_fn = format_pending_entry
        output_file = PENDING_FILE
        ensure_fn = ensure_pending_file
        mode_label = args.mode

        if args.mode == "craft":
            allowed_ids = set(classification.get("craft-reference", []))
            query_roster = TECHNIQUE_QUERIES
            extraction_fn = extract_lesson
            if not allowed_ids:
                print("[warning] No craft-reference books in classification — falling back to unfiltered", file=sys.stderr)
            else:
                print(f"[mode] craft: filtering to {len(allowed_ids)} craft-reference books", file=sys.stderr)

        elif args.mode == "fiction":
            allowed_ids = set(classification.get("fiction-poetry", []))
            query_roster = FICTION_QUERIES
            extraction_fn = extract_exemplar
            format_fn = format_exemplar_entry
            output_file = FICTION_PENDING_FILE
            ensure_fn = ensure_fiction_pending_file
            # Also load existing exemplars for dedup
            if FICTION_PENDING_FILE.exists():
                existing_keys |= load_existing_from_file(FICTION_PENDING_FILE)
            if not allowed_ids:
                print("[warning] No fiction-poetry books in classification — falling back to unfiltered", file=sys.stderr)
            else:
                print(f"[mode] fiction: filtering to {len(allowed_ids)} fiction/poetry books", file=sys.stderr)

        queries = select_query_subset(run_date, len(query_roster), args.queries, queries=query_roster)
        print(f"Running {len(queries)} targeted queries ({mode_label} mode): {queries}", file=sys.stderr)

        candidates: list[dict] = []
        seen_chunk_ids: set[str] = set()

        for query in queries:
            print(f"[glean] query: {query}", file=sys.stderr)

            # Fetch a ranked POOL, not an offset slice. The pool grows as the
            # query is mined (mined_for_query grows -> pool_size grows), so
            # each run reaches deeper into the ranking instead of re-reading
            # the same top results forever.
            mined_for_query = get_mined_chunks(mined_history, query)
            pool_size = min(POOL_MAX, POOL_BASE + len(mined_for_query))

            try:
                results = run_incisive_pool(query, top_k=pool_size)
            except GleanError as e:
                print(f"[warning] {e}", file=sys.stderr)
                continue

            # Post-filter by book classification if mode requires it.
            #
            # The filtered-out chunks must ALSO be recorded as mined. If they
            # are not, the pool for this query never grows past the same
            # handful of in-corpus hits: the query is mined to exhaustion on
            # its first run and is then dead forever. That is exactly what the
            # daily "no new candidates" log showed for every fiction query.
            if allowed_ids is not None:
                kept, dropped = partition_by_book_ids(results, allowed_ids)
                if dropped:
                    print(f"[filter] removed {len(dropped)} results outside {args.mode} corpus", file=sys.stderr)
                for p in dropped:
                    cid = p.get("chunk_id")
                    if cid:
                        record_mined_chunk(mined_history, query, cid)
                results = kept

            ranked = rank_passages(results)
            for passage in ranked:
                cid = passage.get("chunk_id")
                if not cid:
                    continue

                # Dedup by chunk_id: skip if already mined for this query
                # or already present in active/pending lessons.
                if cid in mined_for_query:
                    print(f"[skip] already mined for this query: {cid}", file=sys.stderr)
                    continue
                if cid in existing_chunk_ids or cid in seen_chunk_ids:
                    print(f"[skip] chunk already in lessons: {cid}", file=sys.stderr)
                    continue

                lesson = extraction_fn(passage, query)
                if not lesson:
                    # Record as mined even if LLM rejected it — we don't want
                    # to re-extract from the same passage for the same query.
                    record_mined_chunk(mined_history, query, cid)
                    continue

                # Secondary dedup: technique+source name (catches same passage
                # mined under a different query that produced a similar lesson).
                key = dedup_key(lesson)
                if key in existing_keys:
                    print(
                        f"[skip] duplicate lesson: {lesson['technique']} from {lesson['source']}",
                        file=sys.stderr,
                    )
                    record_mined_chunk(mined_history, query, cid)
                    continue

                existing_keys.add(key)
                existing_chunk_ids.add(cid)
                seen_chunk_ids.add(cid)
                record_mined_chunk(mined_history, query, cid)
                candidates.append(lesson)
                if len(candidates) >= args.max_candidates:
                    break
            if len(candidates) >= args.max_candidates:
                break

        # Persist mined history regardless of whether we found candidates,
        # so future runs don't re-examine rejected passages.
        save_mined_history(mined_history)

        if not candidates:
            print("No new craft-lesson candidates found this run.", file=sys.stderr)
            append_log("Glean pass: no new candidates")
            return 0

        print(f"Found {len(candidates)} new candidate(s).", file=sys.stderr)

        if args.dry_run:
            for lesson in candidates:
                print(format_fn(lesson))
                print("---")
            return 0

        ensure_fn()
        with output_file.open("a", encoding="utf-8") as f:
            for lesson in candidates:
                f.write(format_fn(lesson))

        append_log(
            f"Glean pass ({mode_label}): {len(candidates)} candidate(s) written to {output_file.relative_to(PROJECT_DIR)}"
        )
        print(str(output_file))
        return 0

    except GleanError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    except Exception as e:
        print(f"Unexpected error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
