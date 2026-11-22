#!/usr/bin/env python3
"""Audit the front-matter translation against the 1st-edition scan.

The text layer's OCR misread "un proceso de formación" as "mi proceso de
formación", and the translator faithfully translated the corrupted source, so
the published front matter says "only instruments in MY training process"
where the book says "in A training process".

The 1st-edition scan is a cleaner witness for these passages. This script
compares the front-matter source text against OCR of the 1st edition for a set
of key passages, so other OCR-induced errors can be caught.

Output: notes/FRONTMATTER-AUDIT.md
"""
import re
import subprocess
import unicodedata
from pathlib import Path

BOOKS = Path("/Users/brettgershon/.openclaw/workspace/projects/educacion-popular/books")
OUT = Path("/Users/brettgershon/.openclaw/workspace/projects/educacion-popular/notes/FRONTMATTER-AUDIT.md")
SCAN = BOOKS / "tomo1-8ed-neuquen.pdf"
OURS = BOOKS / "tomo1-full.txt"

# Pages of the 1st edition that carry the introduction and "Uso y papel".
SCAN_PAGES = [8, 9, 10, 11, 12]

# Key Spanish phrases worth checking, with the English sense they must carry.
CHECKS = [
    ("sólo instrumentos en un proceso de formación",
     "only instruments in A training process (not 'my')"),
    ("son instrumentos en un proceso de formación",
     "only instruments in A training process"),
]


def norm(text):
    up = unicodedata.normalize("NFD", text.lower())
    up = "".join(c for c in up if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", " ", up).strip()


def ocr_pages(pages):
    tmp = BOOKS / "audit-ocr"
    tmp.mkdir(exist_ok=True)
    chunks = []
    for p in pages:
        subprocess.run(
            ["pdftoppm", "-r", "200", "-jpeg", "-f", str(p), "-l", str(p),
             str(SCAN), str(tmp / f"s{p}")],
            capture_output=True, timeout=300,
        )
        for jpg in sorted(tmp.glob(f"s{p}-*.jpg")) + sorted(tmp.glob(f"s{p}.jpg")):
            r = subprocess.run(
                ["tesseract", str(jpg), "stdout", "-l", "spa"],
                capture_output=True, text=True, timeout=300,
            )
            chunks.append((p, r.stdout))
    return chunks


def main():
    ours = OURS.read_text(encoding="utf-8", errors="replace")
    ours_norm = norm(ours)
    chunks = ocr_pages(SCAN_PAGES)
    scan_text = "\n".join(c for _, c in chunks)
    scan_norm = norm(scan_text)

    lines = ["# Front-matter audit against the 1st-edition scan", "",
             "The text layer's OCR is not always faithful. Where the 1st-edition",
             "scan is legible, it is the better witness. This compares key",
             "passages of the front matter.", ""]

    for phrase, expectation in CHECKS:
        p = norm(phrase)
        in_ours = p in ours_norm
        in_scan = p in scan_norm
        lines.append(f"### {phrase}")
        lines.append(f"- expected sense: {expectation}")
        lines.append(f"- present in our text layer: {in_ours}")
        lines.append(f"- present in the 1st-edition scan: {in_scan}")
        lines.append("")

    # Show the actual sentences around the key phrase in both witnesses.
    for label, text in (("OUR TEXT LAYER", ours), ("1st-EDITION SCAN", scan_text)):
        i = text.lower().find("instrumentos")
        if i == -1:
            i = text.lower().find("instrument")
        if i != -1:
            lines.append(f"### {label}")
            lines.append("```")
            lines.append(text[max(0, i - 120):i + 220].strip())
            lines.append("```")
            lines.append("")

    OUT.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
