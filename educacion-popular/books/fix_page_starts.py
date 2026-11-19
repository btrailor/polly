#!/usr/bin/env python3
"""Fix page-start mapping in the slicer scripts.

Two distinct problems, both visible in the extracted text:

1. A line may contain MULTIPLE form feeds: `\\x0c\\x0c  pre^í^eniaeíón piir
   p a r e j a s`. The text sits BETWEEN two breaks, so it belongs to the
   page that follows the first break - not to the page after the last one.

   Rule: the page of a line is determined by the form feed that PRECEDES its
   text. Text before the first form feed on a line belongs to the current
   page; text after it belongs to the next page.

2. `page_start` must map a page number to the index of the line where that
   page's TEXT begins - which, when a line carries the break and the text
   together, is that same line.

The corrected rule, applied uniformly:

    for each line:
        if the line starts with form feeds:
            the page advances by the number of leading breaks
        the line's page = current page
        any remaining (trailing) breaks advance the counter after the line

A line's own leading breaks advance the page BEFORE the line is assigned, and
its trailing breaks advance it AFTER. That handles the
`\\x0c\\x0c  text` case correctly: two breaks, then text on the new page.
"""
import re
from pathlib import Path

BOOKS = Path("/Users/brettgershon/.openclaw/workspace/projects/educacion-popular/books")
TARGETS = ["slice_final.py", "extract_section4.py", "extract_missing.py", "build_page_map.py"]

OLD = """    for ln in lines:
        # A line that begins with a form feed starts the NEXT page.
        # pdftotext emits the break at the start of the next page's first
        # line, so counting after the line would shift every page by one
        # and drop each technique's heading.
        if ln.startswith("\\x0c"):
            page += 1
        page_of.append(page)
        page += ln.count("\\x0c") - (1 if ln.startswith("\\x0c") else 0)
"""

NEW = """    for ln in lines:
        # pdftotext emits page breaks as form feeds, sometimes several on one
        # line and sometimes wrapping the line's text:
        #   "\\x0c\\x0c  heading text"
        # Leading breaks advance the page BEFORE this line's text is assigned;
        # trailing breaks advance it AFTER. The text between two breaks
        # therefore belongs to the page that follows the first break.
        leading = len(ln) - len(ln.lstrip("\\x0c"))
        page += leading
        page_of.append(page)
        page += ln.count("\\x0c") - leading
"""


def main():
    for name in TARGETS:
        p = BOOKS / name
        if not p.exists():
            print(f"skip {name}: not found")
            continue
        s = p.read_text(encoding="utf-8")
        if "leading = len(ln) - len(ln.lstrip" in s:
            print(f"{name}: already fixed")
            continue
        if OLD not in s:
            print(f"{name}: PATTERN NOT FOUND - patch manually")
            continue
        p.write_text(s.replace(OLD, NEW, 1), encoding="utf-8")
        print(f"{name}: patched")


if __name__ == "__main__":
    main()
