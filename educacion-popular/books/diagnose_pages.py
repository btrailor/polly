#!/usr/bin/env python3
"""Diagnose the page-boundary bug in the extracted text.

`pdftotext` emits a form feed at the END of a page, as a separate line
sometimes and sometimes at the START of the next page's first line. Counting
`\\x0c` occurrences per line and incrementing AFTER the line assigns a
leading form feed to the page it actually terminates - so every page boundary
in the text shifts by one from that point on.

This script compares both counting conventions against the PDF's real page
count and against known footer positions, so the correct convention is chosen
from evidence rather than assumed.

Output: a short report on stdout.
"""
import re
import subprocess
from pathlib import Path

BOOKS = Path("/Users/brettgershon/.openclaw/workspace/projects/educacion-popular/books")
TXT = BOOKS / "tomo1-full.txt"
PDF = BOOKS / "tomo1-COMPLETE.pdf"


def count_conventions(lines):
    # A: increment after the line (form feed terminates the line's page)
    a = []
    p = 1
    for ln in lines:
        a.append(p)
        p += ln.count("\x0c")
    # B: increment before the line when the line STARTS with a form feed
    b = []
    p = 1
    for ln in lines:
        if ln.startswith("\x0c"):
            p += 1
        b.append(p)
        p += ln.count("\x0c") - (1 if ln.startswith("\x0c") else 0)
    return a, b


def main():
    lines = TXT.read_text(encoding="utf-8", errors="replace").split("\n")

    total_ff = sum(ln.count("\x0c") for ln in lines)
    leading_ff = sum(1 for ln in lines if ln.startswith("\x0c"))
    pdf_pages = subprocess.run(
        ["pdfinfo", str(PDF)], capture_output=True, text=True
    ).stdout
    m = re.search(r"Pages:\s+(\d+)", pdf_pages)
    real_pages = int(m.group(1)) if m else None

    a, b = count_conventions(lines)
    print(f"PDF pages           : {real_pages}")
    print(f"form feeds in text  : {total_ff}")
    print(f"lines starting w/ FF: {leading_ff}")
    print(f"convention A max page: {max(a)}")
    print(f"convention B max page: {max(b)}")

    # The TOC page reference is the check that matters: the technique
    # "Presentacion por parejas" is printed page 1.1, i.e. the first page of
    # section 1. With offset +17 that must be PDF page 18. Find the line with
    # the footer "Animacion 1.1" and see which convention puts it on 18.
    for conv_name, conv in (("A", a), ("B", b)):
        pages_of_11 = [
            conv[i] for i, ln in enumerate(lines)
            if re.search(r"^\s*Animaci\w*\s+1\.1\s*$", ln.strip())
        ]
        pages_of_49 = [
            conv[i] for i, ln in enumerate(lines)
            if re.search(r"^\s*Animaci\w*\s+1\.9\s*$", ln.strip())
        ]
        pages_of_21 = [
            conv[i] for i, ln in enumerate(lines)
            if re.search(r"^\s*Com\w*\s+2\.1\s*$", ln.strip())
        ]
        print(f"\nconvention {conv_name}:")
        print(f"  'Animacion 1.1' on pages {sorted(set(pages_of_11))}  (expect 18)")
        print(f"  'Animacion 1.9' on pages {sorted(set(pages_of_49))}  (expect 26)")
        print(f"  'Comunicacion 2.1' on pages {sorted(set(pages_of_21))} (expect 82)")


if __name__ == "__main__":
    main()
