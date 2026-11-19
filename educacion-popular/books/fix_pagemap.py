#!/usr/bin/env python3
"""Fix the page-numbering convention in the slicer scripts.

`pdftotext` marks page breaks with a form feed that sometimes lands at the
start of the next page's first line. Counting the form feed AFTER the line
assigns that first line to the page it actually terminates, so every page
starts one line late and the technique heading is lost.

The corrected convention: a line that BEGINS with a form feed belongs to the
next page.

Verified empirically against the running footers: under the old convention
the letter-spaced heading "pre^í^eniaeíón piir p a r e j a s" (Presentación
por parejas) landed on page 16; under the corrected convention it lands on
page 17, and the footers still land on their own pages.

This script patches the four scripts that build page maps.
"""
import re
from pathlib import Path

BOOKS = Path("/Users/brettgershon/.openclaw/workspace/projects/educacion-popular/books")
TARGETS = ["slice_final.py", "extract_section4.py", "extract_missing.py", "build_page_map.py"]

OLD = """    for ln in lines:
        page_of.append(page)
        page += ln.count("\\x0c")
"""

NEW = """    for ln in lines:
        # A line that begins with a form feed starts the NEXT page.
        # pdftotext emits the break at the start of the next page's first
        # line, so counting after the line would shift every page by one
        # and drop each technique's heading.
        if ln.startswith("\\x0c"):
            page += 1
        page_of.append(page)
        page += ln.count("\\x0c") - (1 if ln.startswith("\\x0c") else 0)
"""


def main():
    for name in TARGETS:
        p = BOOKS / name
        if not p.exists():
            print(f"skip {name}: not found")
            continue
        s = p.read_text(encoding="utf-8")
        if NEW in s:
            print(f"{name}: already fixed")
            continue
        if OLD not in s:
            print(f"{name}: PATTERN NOT FOUND - patch manually")
            continue
        p.write_text(s.replace(OLD, NEW), encoding="utf-8")
        print(f"{name}: patched")


if __name__ == "__main__":
    main()
