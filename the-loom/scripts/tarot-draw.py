#!/usr/bin/env python3
"""
The Loom — Tarot Daily Draw.

Draws cards from the encoded 78-card tarot deck, assigns them to spread
positions, determines orientation (upright/inverted), and produces an
LLM-synthesized reading. The reading incorporates current story state
(via story-tracker) and thematic corpus resonance (via Incisive).

Output is printed to stdout for OpenClaw cron session delivery.
Readings are also archived to projects/the-loom/draws/YYYY-MM-DD.md.

Usage:
    python3 tarot-draw.py                          # Daily Loom (default)
    python3 tarot-draw.py --spread daily            # Daily Loom (explicit)
    python3 tarot-draw.py --spread weekly           # The Crossing (5-card)
    python3 tarot-draw.py --spread monthly          # The Story Mirror (7-card)
    python3 tarot-draw.py --spread daily --project quarry  # With story state
    python3 tarot-draw.py --spread daily --no-story  # Skip story-tracker
    python3 tarot-draw.py --spread daily --no-corpus # Skip Incisive query
    python3 tarot-draw.py --spread daily --dry-run   # Draw only, no synthesis
    python3 tarot-draw.py --seed 42                  # Deterministic draw for testing
"""

import argparse
import json
import os
import random
import subprocess
import sys
from datetime import date
from pathlib import Path

import requests

# ─── Paths ──────────────────────────────────────────────────────────────
PROJECT_DIR = Path(__file__).resolve().parent.parent
TAROT_DIR = PROJECT_DIR / "tarot"
DRAWS_DIR = PROJECT_DIR / "draws"
SCRIPTS_DIR = PROJECT_DIR / "scripts"

# ─── Config ─────────────────────────────────────────────────────────────
CONFIG_PATH = SCRIPTS_DIR / "loom-config.json"

def load_config() -> dict:
    if not CONFIG_PATH.exists():
        return {}
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)

_CFG = load_config()

# LLM endpoint for synthesis — Ollama direct (more reliable for long-form generation)
# Polly-Router (4200) sometimes routes to reasoning models that consume tokens without
# producing output. For tarot synthesis we want a chat model that returns content directly.
#
# 2026-11-15: the default model was `qwen2.5-coder:32b`, which is NOT installed
# on this machine — `ollama list` has only qwen3:8b-ctx40k, qwen3-coder:30b-ctx131k
# and nomic-embed-text. Every tarot draw failed synthesis with a 404 and wrote a
# draw file containing only the card positions. Default is now
# qwen3-coder:30b-ctx131k, which is installed and produces the full synthesis.
GEN_URL = os.environ.get(
    "TAROT_GEN_URL",
    "http://localhost:11434/v1/chat/completions",
)
GEN_MODEL = os.environ.get("TAROT_GEN_MODEL", "qwen3-coder:30b-ctx131k")

# Story-tracker
STORY_TRACKER = SCRIPTS_DIR / "story-tracker.py"
INCISIVE = SCRIPTS_DIR / "incisive.py"
PYTHON = sys.executable

# ─── Spread Definitions ─────────────────────────────────────────────────
SPREADS = {
    "daily": {
        "name": "The Daily Loom",
        "positions": [
            {
                "name": "The Thread",
                "meaning": "The active energy already in motion — the current pulse of the work.",
                "question": "What is already alive in the work — and what does this card say about its texture?",
            },
            {
                "name": "The Friction",
                "meaning": "The complicating force that creates productive tension with the Thread.",
                "question": "What is pushing against the work — and what does that pressure want to produce?",
            },
            {
                "name": "The Loom",
                "meaning": "What the meeting of Thread and Friction can produce — not a prediction, but a possibility.",
                "question": "What can the meeting of these forces produce — and am I willing to write toward it?",
            },
        ],
        "relational_note": (
            "Thread and Friction are in direct tension. Read their elemental relationship, "
            "numerological resonance, and thematic overlap. The Loom is what the tension produces, "
            "not a resolution. An inverted card in the Friction position means the complicating "
            "force is internalized or blocked."
        ),
    },
    "weekly": {
        "name": "The Crossing",
        "positions": [
            {
                "name": "The Thread",
                "meaning": "The active energy already in motion. The current pulse of the work.",
                "question": "What is already alive in the work?",
            },
            {
                "name": "The Friction",
                "meaning": "The complicating force that creates productive tension with the Thread.",
                "question": "What is pushing against the work?",
            },
            {
                "name": "What Is Beneath",
                "meaning": "The unconscious material — the hidden engine driving the work without the writer's awareness.",
                "question": "What is moving beneath the work that I haven't named yet?",
            },
            {
                "name": "What Is Above",
                "meaning": "The larger context — the story's relationship to the world outside itself.",
                "question": "What is the story's relationship to the world it's trying to enter — and what does that ask of me?",
            },
            {
                "name": "The Loom",
                "meaning": "What the meeting of all four positions can produce. Richer than the Daily Loom because it synthesizes four cards.",
                "question": "What can this full picture produce — and what am I willing to commit to this week?",
            },
        ],
        "relational_note": (
            "The five positions form a cross: Thread and Friction are horizontal, "
            "Beneath and Above are vertical, Loom is the center. What Is Beneath feeds or "
            "distorts the Thread. What Is Above contextualizes or constrains the Friction. "
            "The Loom synthesizes all four."
        ),
    },
    "monthly": {
        "name": "The Story Mirror",
        "positions": [
            {
                "name": "Protagonist",
                "meaning": "The driving force of the story right now — the character or energy that is moving the narrative forward.",
                "question": "Who or what is driving the story right now?",
            },
            {
                "name": "Antagonist",
                "meaning": "The opposing force — not necessarily a villain, but whatever creates the central tension.",
                "question": "What is the central tension the story is wrestling with?",
            },
            {
                "name": "Ground",
                "meaning": "The foundation — the setting, world, or established ground the story is built on.",
                "question": "What ground is the story standing on — and is that ground stable?",
            },
            {
                "name": "Wound",
                "meaning": "The wound at the heart of the story — the thing that hurts, the thing that needs healing or cannot be healed.",
                "question": "What is the wound the story is circling?",
            },
            {
                "name": "Turn",
                "meaning": "The upcoming turning point — what is about to shift, what pivot is approaching.",
                "question": "What turn is coming — and is the story ready for it?",
            },
            {
                "name": "Price",
                "meaning": "What the story costs — what must be given up, what cannot be kept, what the narrative demands.",
                "question": "What does the story ask me to give up or let go?",
            },
            {
                "name": "Echo",
                "meaning": "What the story is ultimately about — the resonance beneath the plot, the theme that will linger after the last page.",
                "question": "What will this story echo in the reader — and in me?",
            },
        ],
        "relational_note": (
            "The seven positions form a story architecture mirror: Protagonist and Antagonist "
            "frame the central conflict. Ground and Wound define the stakes. Turn and Price "
            "describe what must happen and what it costs. Echo is the deep theme that the "
            "entire architecture is built to express."
        ),
    },
}


# ─── Deck Loading ──────────────────────────────────────────────────────
def load_deck() -> list[dict]:
    """Load all 78 cards from the JSON encoding files."""
    cards = []
    for fname in [
        "major-arcana-1.json",
        "major-arcana-2.json",
        "minor-wands.json",
        "minor-cups.json",
        "minor-swords.json",
        "minor-pentacles.json",
    ]:
        path = TAROT_DIR / fname
        with open(path, "r", encoding="utf-8") as f:
            cards.extend(json.load(f))
    assert len(cards) == 78, f"Expected 78 cards, got {len(cards)}"
    return cards


# ─── Draw ───────────────────────────────────────────────────────────────
def draw_cards(deck: list[dict], spread_type: str, seed: int | None = None) -> list[dict]:
    """Draw cards for the given spread and assign orientations.

    Returns a list of draw entries, one per spread position.
    Each entry has: position, position_meaning, position_question, card, orientation.
    """
    spread = SPREADS[spread_type]
    n = len(spread["positions"])

    rng = random.Random(seed) if seed is not None else random.Random()

    # Draw n unique cards from the 78-card deck
    drawn = rng.sample(deck, n)

    entries = []
    for i, (card, pos) in enumerate(zip(drawn, spread["positions"])):
        orientation = rng.choice(["upright", "inverted"])
        entries.append({
            "position": pos["name"],
            "position_meaning": pos["meaning"],
            "position_question": pos["question"],
            "card_id": card["id"],
            "card_name": card["name"],
            "arcana": card["arcana"],
            "number": card["number"],
            "suit": card["suit"],
            "element": card["element"],
            "orientation": orientation,
            "keywords": card["keywords"],
            "thematic_domains": card["thematic_domains"],
            "meaning": card["meaning_upright"] if orientation == "upright" else card["meaning_inverted"],
            "prose_description": card["prose_description"],
            "numerological_correspondence": card.get("numerological_correspondence"),
            "court_personality_mode": card.get("court_personality_mode"),
        })

    return entries, spread


# ─── Story State ───────────────────────────────────────────────────────
def get_story_state(project_slug: str | None) -> str:
    """Get current story state as markdown via story-tracker.py."""
    if not project_slug:
        return ""

    vault_ok, msg = check_vault()
    if not vault_ok:
        return f"(Vault not available: {msg})\n\nStory state skipped."

    try:
        result = subprocess.run(
            [PYTHON, str(STORY_TRACKER), "--project", project_slug],
            capture_output=True, text=True, timeout=30,
        )
        if result.returncode == 0:
            return result.stdout
        else:
            return f"(Story tracker error: {result.stderr.strip()})"
    except subprocess.TimeoutExpired:
        return "(Story tracker timed out)"
    except Exception as e:
        return f"(Story tracker failed: {e})"


def check_vault() -> tuple[bool, str]:
    """Check if the vault mount is available."""
    stories_base = _CFG.get("stories_base", "")
    if not stories_base:
        return False, "No stories_base in config"
    p = Path(os.path.expanduser(stories_base))
    if p.exists():
        return True, str(p)
    return False, f"Vault path not accessible: {p}"


# ─── Corpus Resonance ──────────────────────────────────────────────────
def get_corpus_resonance(draw_entries: list[dict], max_results: int = 3) -> str:
    """Query Incisive for corpus passages resonant with the draw's themes."""
    # Build a query from the drawn cards' keywords and thematic domains
    all_keywords = []
    all_domains = []
    for entry in draw_entries:
        all_keywords.extend(entry.get("keywords", []))
        all_domains.extend(entry.get("thematic_domains", []))

    # Deduplicate and pick a representative sample
    unique_kw = list(dict.fromkeys(all_keywords))[:5]
    query = ", ".join(unique_kw)

    try:
        result = subprocess.run(
            [PYTHON, str(INCISIVE), query, "--top-k", str(max_results),
             "--excerpt", "200", "--json"],
            capture_output=True, text=True, timeout=30,
        )
        if result.returncode == 0:
            data = json.loads(result.stdout)
            passages = data.get("results", [])
            if not passages:
                return ""
            lines = ["### Corpus resonance (Incisive)"]
            for p in passages:
                lines.append(f"- **{p.get('title', '?')}** — {p.get('author', '?')}")
                excerpt = p.get("excerpt", "")[:200]
                lines.append(f"  > {excerpt}")
            return "\n".join(lines)
        else:
            return ""
    except Exception:
        return ""


# ─── Synthesis ─────────────────────────────────────────────────────────
def build_synthesis_prompt(
    draw_entries: list[dict],
    spread: dict,
    story_state: str,
    corpus_resonance: str,
) -> str:
    """Build the prompt for the LLM synthesis layer.

    The prompt is designed to give the LLM enough card texture to produce
    a relational reading without drowning it in metadata. We send only
    the fields the LLM needs for synthesis: name, orientation, position,
    meaning, keywords, and prose. We omit raw IDs, court modes, and
    numerological correspondence strings (those are used by the draw
    mechanism, not the reader).
    """
    spread_name = spread["name"]
    n_positions = len(spread["positions"])
    spread_type = "daily" if n_positions == 3 else "weekly" if n_positions == 5 else "monthly"

    # Format the draw — concise but rich
    draw_lines = []
    for i, entry in enumerate(draw_entries, 1):
        orient_arrow = "upright" if entry["orientation"] == "upright" else "inverted"
        draw_lines.append(f"**Position {i} — {entry['position']} ({orient_arrow})**")
        draw_lines.append(f"Card: {entry['card_name']} [{entry['arcana']}]" + (f", {entry['suit']} ({entry['element']})" if entry["suit"] else ""))
        draw_lines.append(f"Position meaning: {entry['position_meaning']}")
        draw_lines.append(f"Keywords: {', '.join(entry['keywords'])}")
        draw_lines.append(f"Meaning ({entry['orientation']}): {entry['meaning']}")
        draw_lines.append(f"Texture: {entry['prose_description']}")
        draw_lines.append("")

    draw_block = "\n".join(draw_lines)

    # Relational structure
    relational = spread.get("relational_note", "")

    # Story state (trimmed if very long)
    story_block = ""
    if story_state:
        # Trim story state if it's too long — keep the first 3000 chars
        trimmed = story_state[:3000]
        if len(story_state) > 3000:
            trimmed += "\n...[story state trimmed]"
        story_block = f"## Current Story State\n{trimmed}\n\n"

    # Corpus resonance
    corpus_block = ""
    if corpus_resonance:
        corpus_block = f"## Corpus Resonance\n{corpus_resonance}\n\n"

    prompt = f"""You are a tarot reader for a creative writer. You have drawn {n_positions} cards for the "{spread_name}" spread. Synthesize a reading that serves as a creative prompt.

## The Draw

{draw_block}
## Relational Structure
{relational}

{story_block}{corpus_block}
## Instructions

Write a tarot reading for this creative writer. The reading must:

1. **Open with the draw line.** List cards with positions and orientations, e.g.: "The Thread: The Tower (upright) · The Friction: 4 of Wands (inverted) · The Loom: The Star (upright)"

2. **Read the cards relationally.** Not independent meanings — a conversation between these specific cards. How does the Thread's energy meet the Friction's resistance? What does their elemental relationship (fire meeting water? earth meeting air?) create? What does the Loom position say about what this meeting can produce?

3. **Honor the positions.** Each position modulates the card. The Tower in The Thread means something different from The Tower in The Friction.

4. **Bridge to story state** if provided. Connect the reading to what is actually happening in the writer's current work. The draw is pure; the synthesis bridges it. Do not force connections — let the cards speak, then let the story context shape the speech.

5. **End with a generative question** on its own line, prefixed with "→".

Write in the voice of a reader, not an analyst. Warm but not soft. Precise but not clinical. 400-800 words. No headers in the body — let it flow as a living reading.

Now write the reading."""

    return prompt


def call_llm(prompt: str, temperature: float = 0.8, max_tokens: int = 2000) -> str:
    """Call the LLM for the synthesis. Defaults to Ollama qwen2.5-coder:32b."""
    payload = {
        "model": GEN_MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": temperature,
        "max_tokens": max_tokens,
    }

    for attempt in range(2):
        try:
            resp = requests.post(
                GEN_URL, json=payload, timeout=300,
                headers={"Content-Type": "application/json"},
            )
            resp.raise_for_status()
            data = resp.json()
            content = (data.get("choices") or [{}])[0].get("message", {}).get("content", "")
            if content.strip():
                return content.strip()
            # Empty content — retry once
            if attempt == 0:
                continue
            return "(Synthesis returned empty content from model.)"
        except requests.exceptions.ConnectionError:
            if attempt == 0:
                # Retry once after a brief pause
                import time
                time.sleep(2)
                continue
            return f"(Synthesis failed: could not connect to {GEN_URL})"
        except requests.exceptions.ReadTimeout:
            if attempt == 0:
                import time
                time.sleep(2)
                continue
            return f"(Synthesis failed: read timeout on {GEN_URL})"
        except Exception as e:
            if attempt == 0:
                import time
                time.sleep(2)
                continue
            return f"(Synthesis failed: {e})"
    return "(Synthesis failed after retries.)"


# ─── Archive ────────────────────────────────────────────────────────────
def archive_draw(
    draw_entries: list[dict],
    spread: dict,
    reading: str,
    spread_type: str,
    today: date,
) -> Path:
    """Archive the draw + reading to draws/YYYY-MM-DD.md (or YYYY-MM-DD-weekly.md)."""
    DRAWS_DIR.mkdir(parents=True, exist_ok=True)

    suffix = "" if spread_type == "daily" else f"-{spread_type}"
    filename = f"{today.strftime('%Y-%m-%d')}{suffix}.md"
    path = DRAWS_DIR / filename

    # Build the draw line
    draw_line_parts = []
    for entry in draw_entries:
        orient = "↑" if entry["orientation"] == "upright" else "↓"
        draw_line_parts.append(f"{entry['position']}: {entry['card_name']} ({orient})")
    draw_line = " · ".join(draw_line_parts)

    # Build the full archive entry
    lines = [
        f"# Tarot Draw — {today.strftime('%Y-%m-%d')}",
        f"",
        f"**Spread:** {spread['name']} ({spread_type})",
        f"**Draw:** {draw_line}",
        f"",
        f"---",
        f"",
        reading,
        f"",
        f"---",
        f"",
        f"## Raw Draw Data",
        f"",
    ]

    for i, entry in enumerate(draw_entries, 1):
        lines.append(f"### Position {i}: {entry['position']}")
        lines.append(f"- **Card:** {entry['card_name']} ({entry['card_id']})")
        lines.append(f"- **Orientation:** {entry['orientation']}")
        lines.append(f"- **Keywords:** {', '.join(entry['keywords'])}")
        if entry["suit"]:
            lines.append(f"- **Suit/Element:** {entry['suit']} / {entry['element']}")
        lines.append("")

    path.write_text("\n".join(lines), encoding="utf-8")
    return path


# ─── Main ───────────────────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(
        description="Draw tarot cards and synthesize a reading for the Loom."
    )
    parser.add_argument(
        "--spread", choices=["daily", "weekly", "monthly"], default="daily",
        help="Spread type (default: daily)"
    )
    parser.add_argument(
        "--project", default=None,
        help="Story project slug for story-tracker integration (e.g., 'quarry')"
    )
    parser.add_argument(
        "--no-story", action="store_true",
        help="Skip story-tracker integration"
    )
    parser.add_argument(
        "--no-corpus", action="store_true",
        help="Skip Incisive corpus query"
    )
    parser.add_argument(
        "--dry-run", action="store_true",
        help="Draw only, no LLM synthesis"
    )
    parser.add_argument(
        "--seed", type=int, default=None,
        help="Random seed for deterministic draw (testing)"
    )
    parser.add_argument(
        "--json", action="store_true",
        help="Output draw data as JSON instead of reading text"
    )
    args = parser.parse_args()

    # Load deck and draw
    deck = load_deck()
    draw_entries, spread = draw_cards(deck, args.spread, seed=args.seed)

    if args.json:
        output = {
            "spread": args.spread,
            "spread_name": spread["name"],
            "date": date.today().isoformat(),
            "draw": draw_entries,
        }
        print(json.dumps(output, indent=2, ensure_ascii=False))
        return

    # Build the draw line for display
    draw_line_parts = []
    for entry in draw_entries:
        orient = "↑" if entry["orientation"] == "upright" else "↓"
        draw_line_parts.append(f"{entry['position']}: {entry['card_name']} ({orient})")
    draw_line = " · ".join(draw_line_parts)

    if args.dry_run:
        print(f"# {spread['name']} — {date.today().strftime('%Y-%m-%d')}")
        print(f"\n**Draw:** {draw_line}\n")
        for i, entry in enumerate(draw_entries, 1):
            print(f"### {i}. {entry['position']} — {entry['card_name']} ({entry['orientation']})")
            print(f"   {', '.join(entry['keywords'])}")
            print(f"   {entry['meaning'][:200]}...")
            print()
        return

    # Get story state
    story_state = ""
    if not args.no_story and args.project:
        story_state = get_story_state(args.project)

    # Get corpus resonance
    corpus_resonance = ""
    if not args.no_corpus:
        corpus_resonance = get_corpus_resonance(draw_entries)

    # Build synthesis prompt and call LLM
    prompt = build_synthesis_prompt(draw_entries, spread, story_state, corpus_resonance)

    # Adjust max_tokens based on spread
    max_tokens = {"daily": 2000, "weekly": 3000, "monthly": 4000}.get(args.spread, 2000)

    reading = call_llm(prompt, temperature=0.8, max_tokens=max_tokens)

    # Archive
    archive_path = archive_draw(draw_entries, spread, reading, args.spread, date.today())

    # Print to stdout for cron delivery
    print(f"# {spread['name']} — {date.today().strftime('%Y-%m-%d')}")
    print(f"\n**Draw:** {draw_line}\n")
    print(reading)
    print(f"\n---\n*Archived to `{archive_path.relative_to(PROJECT_DIR)}`*")


if __name__ == "__main__":
    main()