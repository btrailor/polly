#!/usr/bin/env python3
"""Patch slice_final.py so a technique's slice includes its display heading.

In this edition the technique names are set as large display type. Often that
heading occupies a page of its own - e.g. "pre^í^eniaeíón piir p a r e j a s"
sits alone on PDF page 17, while the technique's content ("I. OBJETIVO:
PRESENTACION, ANIMACION" ... footer "Animacion 1.1") begins on PDF page 18.

The printed page in the footer refers to the CONTENT page, so slicing from
printed + offset starts one page after the heading and loses the technique's
name.

Fix: before slicing, look back up to two pages for a line that fuzzy-matches
the TOC title; if one is found, start the slice there instead.
"""
import re
from pathlib import Path

BOOKS = Path("/Users/brettgershon/.openclaw/workspace/projects/educacion-popular/books")
TARGET = BOOKS / "slice_final.py"

OLD_PLACE = '''    print(f"located: {len(placed)}")
'''

NEW_PLACE = '''    print(f"located: {len(placed)}")

    # Display headings often sit on a page of their own, one page BEFORE the
    # printed page the footer refers to. Look back for the title so the slice
    # includes the technique's name.
    def find_heading(entry, start_line, lookback_lines=170):
        target = fold(entry["title_es"])
        if len(target) < 5:
            return None
        best = None
        best_score = 0.0
        for j in range(max(0, start_line - lookback_lines), start_line):
            s = lines[j].strip()
            if not s or len(s) > 70:
                continue
            f = fold(s)
            if len(f) < 5:
                continue
            score = difflib.SequenceMatcher(None, target, f).ratio()
            if len(target) >= 7 and any(target[i:i + 7] in f for i in range(len(target) - 6)):
                score = max(score, 0.80)
            if score > best_score:
                best_score = score
                best = j
        if best is not None and best_score >= 0.78:
            return best
        return None

    heading_hits = 0
    for p in placed:
        content_start = page_start.get(p["pdf_page"], 0)
        h = find_heading(p, content_start)
        if h is not None and h < content_start:
            p["content_line"] = content_start
            p["pdf_page"] = page_of[h]
            placed.sort(key=lambda x: x["pdf_page"])
            heading_hits += 1
    print(f"headings pulled in from the preceding page: {heading_hits}")
'''

OLD_SLICE = '''    for i, p in enumerate(placed):
        start_line = page_start.get(p["pdf_page"], 0)
'''

NEW_SLICE = '''    for i, p in enumerate(placed):
        start_line = p.get("content_line", page_start.get(p["pdf_page"], 0))
'''


def main():
    s = TARGET.read_text(encoding="utf-8")

    if "find_heading" in s:
        print("already patched")
        return

    if OLD_PLACE not in s:
        raise SystemExit("PLACE anchor not found")
    if OLD_SLICE not in s:
        raise SystemExit("SLICE anchor not found")

    s = s.replace(OLD_PLACE, NEW_PLACE, 1)
    s = s.replace(OLD_SLICE, NEW_SLICE, 1)

    # difflib import
    if "import difflib" not in s:
        s = s.replace("import json\n", "import difflib\nimport json\n", 1)

    TARGET.write_text(s, encoding="utf-8")
    print("patched slice_final.py")


if __name__ == "__main__":
    main()
