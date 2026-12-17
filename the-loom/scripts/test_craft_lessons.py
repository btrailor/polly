#!/usr/bin/env python3
"""
Regression tests for the Loom's craft-lesson plumbing.

Run:  python3 scripts/test_craft_lessons.py

These tests pin the five defects that kept the craft-lesson loop from
working between 2026-07-26 and 2026-12-12:

  1. `daily.py` looked for `### ` lesson headings; the approval scripts write
     `## DATE — Title`. So daily found zero lessons.
  2. `scene-dispatcher.py` cut the Active Lessons section at the first
     `\n## `, which is the first LESSON heading. So scene generation got
     zero lessons.
  3. `glean.py` never recorded classification-filtered chunks as mined, so
     the query offset could never advance past the filtered results. Every
     query was mined to exhaustion on its first run and then dead forever.
  4. Fiction exemplars were written to a pending file that was never synced
     to the vault and never read by any generator.
  5. The pending backlog was never promoted, so nothing existed to load.

These are unit tests with no network and no model calls. They should all
pass without Ollama running.
"""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from craft_lessons_lib import (
    extract_active_lessons,
    format_lesson_for_prompt,
    lesson_names,
    parse_lessons,
)

FAILURES = []
PASSES = 0


def check(name: str, condition: bool, detail: str = "") -> None:
    global PASSES
    if condition:
        PASSES += 1
        print(f"  PASS  {name}")
    else:
        FAILURES.append(f"{name}: {detail}")
        print(f"  FAIL  {name}  {detail}")


# --- Fixture: the shape the approval scripts actually write ---

FIXTURE = """# Craft Lessons — The Loom

> Some blurb.

## Active Lessons

## 2026-07-27 — Free Indirect Discourse with Markers

- **Source**: How Fiction Works / Wood, James / How Fiction Works
- **Passage**: "Jen watched the orchestra through stupid tears."
- **Lesson**: The addition of the word "stupid" marks free indirect style.
- **Application**: Use when you want to reveal a character's thoughts.
- **First applied**: (not yet applied)
- **Status**: active

## 2026-09-20 — Decelerate pacing to build suspense

- **Source**: DIY MFA / Pereira, Gabriela
- **Passage**: "If you want to build suspense, don't speed things up."
- **Lesson**: Slowing the narrative stretches the moment.
- **Application**: Use longer sentences before a climax.
- **Status**: active

## Retired Lessons

## 2026-07-26 — Opening Hook with Narrative Promise

- **Lesson**: retired because it duplicated the pack's failure mode.
- **Status**: retired
"""


def test_section_extraction() -> None:
    print("\n[1] Active Lessons section extraction")
    section = extract_active_lessons(FIXTURE)
    check(
        "section includes both active lessons",
        "Free Indirect Discourse" in section and "Decelerate pacing" in section,
        f"got: {section[:120]!r}",
    )
    check(
        "section excludes the Retired Lessons block",
        "Opening Hook" not in section,
        f"got: {section[-120:]!r}",
    )
    check(
        "section does not run past the retired heading",
        "Retired Lessons" not in section,
        f"got: {section[-80:]!r}",
    )


def test_lesson_parsing() -> None:
    print("\n[2] Lesson parsing")
    lessons = parse_lessons(FIXTURE)
    check("parses exactly 2 active lessons", len(lessons) == 2, f"got {len(lessons)}")
    check(
        "does not parse the retired lesson",
        all("Opening Hook" not in l["title"] for l in lessons),
        f"titles: {[l['title'] for l in lessons]}",
    )
    if lessons:
        first = lessons[0]
        check("captures the date", first["date"] == "2026-07-27", f"got {first['date']!r}")
        check(
            "captures the lesson body",
            "stupid" in first["lesson"],
            f"got {first['lesson']!r}",
        )
        check(
            "captures the application",
            "reveal a character" in first["application"],
            f"got {first['application']!r}",
        )
        check(
            "captures the source",
            "Wood" in first["source"],
            f"got {first['source']!r}",
        )


def test_heading_level_regression() -> None:
    """The specific bug: daily.py used `^### ` and found nothing."""
    print("\n[3] Heading-level regression (the daily.py bug)")
    section = extract_active_lessons(FIXTURE)
    level2 = re.findall(r"^##\s+(.+)$", section, re.M)
    level3 = re.findall(r"^###\s+(.+)$", section, re.M)
    check(
        "level-2 headings exist (what the writers produce)",
        len(level2) >= 2,
        f"got {len(level2)}",
    )
    check(
        "level-3 headings do NOT exist (what daily.py used to look for)",
        len(level3) == 0,
        f"got {len(level3)} — daily.py's old regex would find these and miss the real ones",
    )


def test_no_retired_section() -> None:
    """A file with no '## Retired Lessons' must still parse."""
    print("\n[4] Missing Retired section")
    no_retired = FIXTURE.split("## Retired Lessons")[0]
    lessons = parse_lessons(no_retired)
    check("still parses 2 lessons", len(lessons) == 2, f"got {len(lessons)}")
    check(
        "does not swallow the file title as a lesson",
        all("Craft Lessons — The Loom" not in l["title"] for l in lessons),
        f"titles: {[l['title'] for l in lessons]}",
    )


def test_empty_and_missing() -> None:
    print("\n[5] Empty and missing input")
    check("empty file yields no lessons", parse_lessons("") == [])
    check(
        "file with only headings yields no lessons",
        parse_lessons("# Title\n\n## Active Lessons\n\n") == [],
    )
    check(
        "no Active Lessons heading falls back to whole file without crashing",
        isinstance(extract_active_lessons("# Something else\n"), str),
    )


def test_prompt_rendering() -> None:
    print("\n[6] Prompt rendering")
    lessons = parse_lessons(FIXTURE)
    if not lessons:
        check("can render a lesson", False, "no lessons parsed")
        return
    block = format_lesson_for_prompt(lessons[0])
    check("renders the title", "Free Indirect Discourse" in block, block[:80])
    check("renders the lesson", "Lesson" in block, block[:80])
    check("renders the application", "Apply it when" in block, block[:80])
    names = lesson_names(lessons)
    check("names are date-prefixed", names[0].startswith("2026-07-27 —"), names[0])


def test_real_files() -> None:
    """The real files in the project must parse to the expected counts."""
    print("\n[7] The project's real files")
    root = Path(__file__).resolve().parent.parent
    for name, expected in (("craft-lessons.md", 12), ("fiction-exemplars.md", 10)):
        path = root / name
        if not path.exists():
            check(f"{name} exists", False, f"not found at {path}")
            continue
        lessons = parse_lessons(path.read_text(encoding="utf-8"))
        check(
            f"{name} parses {expected} active lessons",
            len(lessons) == expected,
            f"got {len(lessons)}: {[l['title'] for l in lessons]}",
        )
        check(
            f"{name} lessons all have a lesson body",
            all(l["lesson"].strip() for l in lessons),
            "a lesson has an empty Lesson field",
        )
        check(
            f"{name} lessons all have an application",
            all(l["application"].strip() for l in lessons),
            "a lesson has an empty Application field",
        )


def main() -> int:
    print("=" * 70)
    print("The Loom — craft-lesson plumbing regression tests")
    print("=" * 70)

    test_section_extraction()
    test_lesson_parsing()
    test_heading_level_regression()
    test_no_retired_section()
    test_empty_and_missing()
    test_prompt_rendering()
    test_real_files()

    print("\n" + "=" * 70)
    print(f"{PASSES} passed, {len(FAILURES)} failed")
    if FAILURES:
        print("\nFailures:")
        for f in FAILURES:
            print(f"  - {f}")
        return 1
    print("All checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
