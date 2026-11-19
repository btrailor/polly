#!/usr/bin/env python3
"""Compare the 1st-edition scan (282 pp) against our text-layer copy.

The 282-page neuquen PDF is the 1st edition (1984, ALFORJA) as published in
Chile by CIDE with a "PRESENTACION A LA EDICION CHILENA" foreword. Our
text-layer copy is the CIDE 2nd/3rd printing (1989/1990) of the same Chilean
edition.

The Chilean foreword states the book is published "respetando su versión
original tal como ha sido conocido en sus primeras ediciones" - so the body
text should be essentially the same, with the later printings correcting
typos and updating the apparatus.

This script OCRs a sample of pages from the 1st edition and compares the
normalized text against our copy, to establish whether the body differs and
by how much. It reports per-page similarity rather than a single verdict.

Output: notes/EDITION-COMPARISON.md
"""
import difflib
import re
import subprocess
import unicodedata
from pathlib import Path

BOOKS = Path("/Users/brettgershon/.openclaw/workspace/projects/educacion-popular/books")
OURS = BOOKS / "tomo1-full.txt"
SCAN = BOOKS / "tomo1-8ed-neuquen.pdf"
OUT = Path("/Users/brettgershon/.openclaw/workspace/projects/educacion-popular/notes/EDITION-COMPARISON.md")

# Sample PDF pages spread across the book, chosen to land in technique
# sections rather than front matter.
SAMPLE_PAGES = [10, 14, 20, 30, 44, 60, 90, 120, 150, 180, 210, 240, 265]


def norm(text):
    """Lowercase, strip accents and punctuation, collapse whitespace."""
    up = unicodedata.normalize("NFD", text.lower())
    up = "".join(c for c in up if unicodedata.category(c) != "Mn")
    up = re.sub(r"[^a-z0-9]+", " ", up)
    return re.sub(r"\s+", " ", up).strip()


def ocr_page(pdf, page, tmpdir):
    out_base = tmpdir / f"pg{page:03d}"
    subprocess.run(
        ["pdftoppm", "-r", "200", "-jpeg", "-f", str(page), "-l", str(page),
         str(pdf), str(out_base)],
        capture_output=True, timeout=300,
    )
    jpgs = sorted(tmpdir.glob(f"pg{page:03d}-*.jpg")) + sorted(tmpdir.glob(f"pg{page:03d}.jpg"))
    if not jpgs:
        return None
    r = subprocess.run(
        ["tesseract", str(jpgs[0]), "stdout", "-l", "spa"],
        capture_output=True, text=True, timeout=300,
    )
    return r.stdout


def main():
    ours_text = OURS.read_text(encoding="utf-8", errors="replace")
    ours_norm = norm(ours_text)
    ours_words = ours_norm.split()

    tmpdir = BOOKS / "cmp-tmp"
    tmpdir.mkdir(exist_ok=True)

    rows = []
    for page in SAMPLE_PAGES:
        ocr = ocr_page(SCAN, page, tmpdir)
        if ocr is None:
            rows.append((page, None, None, None))
            continue
        o = norm(ocr)
        if len(o) < 120:
            rows.append((page, 0, len(o), 0.0))
            continue
        # Best matching window in our copy. Compare the OCR page against a
        # window of similar length, so the ratio reflects real local overlap
        # rather than the size difference between the two.
        o_words = o.split()
        win = max(40, len(o_words))
        best = 0.0
        best_pos = -1
        step = max(1, win // 2)
        for start in range(0, max(1, len(ours_words) - win + 1), step):
            window = " ".join(ours_words[start:start + win])
            r = difflib.SequenceMatcher(None, window, o, autojunk=False).ratio()
            if r > best:
                best, best_pos = r, start
            if best > 0.85:
                break
        rows.append((page, len(o), best_pos, best))

    # Report
    lines = ["# Edition comparison", "",
             "Our source of record: CIDE (Chile) 2nd/3rd printing, 1989/1990,",
             "279 pp, text layer.",
             "",
             "Comparison scan: ALFORJA 1st edition (1984) as published in Chile by",
             "CIDE with the 'Presentacion a la edicion chilena' foreword, 282 pp,",
             "image-only (OCR'd here for comparison).", "",
             "The Chilean foreword states the book is published 'respetando su",
             "version original tal como ha sido conocido en sus primeras",
             "ediciones' - i.e. respecting the original version, with Marfan and",
             "Colomer adjusting some idiom for Chilean readers.", "",
             "## Per-page similarity (sampled pages)", "",
             "| PDF page | OCR chars | best match ratio in our copy |", "|---|---|---|"]
    for page, chars, pos, score in rows:
        if chars is None:
            lines.append(f"| {page} | (render failed) | - |")
        elif score is None:
            lines.append(f"| {page} | {chars} | - |")
        else:
            lines.append(f"| {page} | {chars} | {score:.3f} |")

    scored = [s for _, c, _, s in rows if s is not None and c and c > 200]
    if scored:
        lines += ["",
                  f"Mean similarity over {len(scored)} scored pages: "
                  f"{sum(scored)/len(scored):.3f}"]
    lines += ["",
              "A high ratio means the page text is present in our copy - the two",
              "editions carry the same body text. A low ratio on a technique page",
              "means that edition has content ours does not.", ""]

    OUT.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
