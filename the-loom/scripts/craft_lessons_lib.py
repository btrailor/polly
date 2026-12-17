"""
The Loom — shared craft-lesson parsing.

One parser, used by every generator, so a lesson that is approved actually
reaches the prompt.

THE BUG THIS FIXES
------------------
Three scripts each parsed `craft-lessons.md` differently, and all three
disagreed with the format the approval scripts write:

  * `craft-lessons-promote.py` and `approve-craft-lessons.py` write lessons
    as `## DATE — Title` (heading level 2).
  * `daily.py` looked for `### ` (level 3) to find lesson titles.
  * `scene-dispatcher.py` cut the Active Lessons section at the first `\n## `,
    which is the FIRST LESSON HEADING -- so it always loaded an empty
    section.

The net effect: the craft-lesson loop was not slow, it was disconnected.
Lessons could be approved, promoted, and appear in the vault, and still
never reach a generation prompt. Every daily draft since July carried the
placeholder "No formal craft lesson recorded yet" in its frontmatter.

THE RULE
--------
A lesson is a level-2 heading inside the `## Active Lessons` section, and
the section ends at the next level-2 heading that is NOT a lesson heading
(i.e. `## Retired Lessons`). We stop at a heading that is not a lesson
rather than at the first heading of any kind.
"""

import re
from pathlib import Path

# A lesson heading looks like: `## 2026-07-27 — Free Indirect Discourse`
LESSON_HEADING_RE = re.compile(r"^##\s+(\d{4}-\d{2}-\d{2})\s*[-–—]\s*(.+?)\s*$")

# Section headings that end the Active Lessons block.
SECTION_ENDINGS = {"retired lessons", "inactive lessons", "archived lessons", "candidates"}


def extract_active_lessons(text: str) -> str:
    """Return the body of the '## Active Lessons' section.

    Robust to:
      * level-2 and level-3 lesson headings
      * the section being the last thing in the file (no Retired section)
      * prose paragraphs inside the section (they don't terminate it)
      * lesson headings that are NOT dated (a hand-written lesson)
    """
    # Find the Active Lessons heading.
    m = re.search(r"^##\s*Active Lessons\s*$", text, re.M | re.I)
    if not m:
        # Fall back to the whole file so a malformed file still yields content.
        return text

    body_start = m.end()

    # Walk forward and find the terminating heading.
    # A heading terminates the section only if it is NOT a lesson heading.
    for line_m in re.finditer(r"^##\s+(.+?)\s*$", text[body_start:], re.M):
        heading = line_m.group(1).strip()
        if LESSON_HEADING_RE.match(f"## {heading}"):
            continue  # this is a lesson, keep going
        if heading.lower() in SECTION_ENDINGS:
            return text[body_start: body_start + line_m.start()].strip()
        # Any other level-2 heading also ends the section (it is a new section).
        return text[body_start: body_start + line_m.start()].strip()

    return text[body_start:].strip()


def parse_lessons(text: str) -> list[dict]:
    """Parse the active lessons into dicts with title, date, source, lesson, application.

    Returns a list of lesson dicts. Empty list means no active lessons.
    """
    section = extract_active_lessons(text)
    if not section.strip():
        return []

    # Split into lesson blocks on level-2 headings.
    blocks = re.split(r"\n(?=##\s+\d{4}-\d{2}-\d{2}\s*[-–—])", section)
    lessons = []
    for block in blocks:
        block = block.strip()
        if not block:
            continue
        head = re.match(r"^##\s+(\d{4}-\d{2}-\d{2})\s*[-–—]\s*(.+?)\s*$", block, re.M)
        if not head:
            continue
        date_str = head.group(1)
        title = head.group(2).strip()

        def field(label: str) -> str:
            fm = re.search(rf"\*\*{re.escape(label)}\*\*:\s*(.+?)\n", block)
            return fm.group(1).strip() if fm else ""

        lessons.append({
            "date": date_str,
            "title": title,
            "source": field("Source"),
            "passage": field("Passage"),
            "lesson": field("Lesson") or field("Why it works"),
            "application": field("Application") or field("How to apply"),
        })
    return lessons


def lesson_names(lessons: list[dict]) -> list[str]:
    """Return the display names of parsed lessons."""
    return [f"{l['date']} — {l['title']}" for l in lessons]


def format_lesson_for_prompt(lesson: dict, max_chars: int = 900) -> str:
    """Render one lesson as a compact block for a generation prompt."""
    lines = [f"### {lesson['date']} — {lesson['title']}"]
    if lesson.get("lesson"):
        lines.append(f"**Lesson**: {lesson['lesson']}")
    if lesson.get("application"):
        lines.append(f"**Apply it when**: {lesson['application']}")
    if lesson.get("source"):
        lines.append(f"**Source**: {lesson['source']}")
    text = "\n".join(lines)
    if len(text) > max_chars:
        text = text[:max_chars].rstrip() + "…"
    return text


def load_lessons_from_file(path: Path) -> list[dict]:
    """Load and parse the active lessons from a craft-lessons.md file."""
    if not path.exists():
        return []
    try:
        return parse_lessons(path.read_text(encoding="utf-8"))
    except OSError:
        return []
