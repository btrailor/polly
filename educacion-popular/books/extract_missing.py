#!/usr/bin/env python3
"""Extract the techniques the TOC-driven slicer missed.

The table of contents drives most of the slicing, but eight techniques are
missed because their TOC titles were OCR-damaged beyond automatic repair, or
because their TOC page codes were garbage:

    Baile de presentación      - title split by layout
    Canasta revuelta           - title OCR-damaged ("eanaífi^ta revuelta")
    El sociodrama              - TOC code damaged
    Juego de roles             - TOC title OCR-damaged
    Idioma, lenguaje, expresión - TOC title OCR-damaged
    Tareas                     - TOC code damaged
    + 2 undecodable TOC rows

Each is located by reading the body directly, then merged into the master
index.

Output: books/tomo1-text/*.txt plus a merged notes/TOMO1-INDEX.json
"""
import json
import re
import unicodedata
from pathlib import Path

BOOKS = Path("/Users/brettgershon/.openclaw/workspace/projects/educacion-popular/books")
TXT = BOOKS / "tomo1-full.txt"
OUTDIR = BOOKS / "tomo1-text"
INDEX = Path("/Users/brettgershon/.openclaw/workspace/projects/educacion-popular/notes/TOMO1-INDEX.json")

# title -> (pdf start page, pdf end page exclusive, section)
# (title, pdf start page, pdf end page exclusive, section)
# Boundaries read directly from the body. The letter-spaced heading
# "b a i l e d e preiífientacióii" is the LAST line of pdf p21, so the
# technique's content begins on p22. "Los nombres escritos" opens on p23
# and "Canasta revuelta" on p24.
# Manual recoveries: techniques whose TOC titles or codes were too damaged
# to slice automatically. Boundaries are given as PDF page numbers; the
# "Baile de presentacion" heading is letter-spaced and sits at the very top
# of pdf p21.
MANUAL = [
    # Read from the body: pdf p21 ends with the letter-spaced heading
    # "b a i l e d e preiífientacioii"; pdf p22 carries "Los nombres
    # escritos" (names pinned on the back, music, matching partners) and
    # ends with footer "Animacion 1 5"; pdf p23 is its continuation
    # (footer "Animacion 1 6") and ends with the "eanaifita revuelta"
    # heading; pdf p24 is Canasta revuelta (footer "Animacion 1 7").
    ("Baile de presentación", 21, 22, 1),
    ("Los nombres escritos", 22, 24, 1),
    ("Canasta revuelta", 24, 25, 1),
    ("El sociodrama", 82, 84, 2),
    ("Juego de roles", 84, 87, 2),
    ("Idioma, lenguaje, expresión", 202, 203, 4),
    ("Tareas", 243, 246, 5),
    # Display headings that the TOC page arithmetic could not reach because
    # their footers were damaged. "CAD6WA DE ASOCIACIONES" heads pdf p189;
    # "El tiro al blanco" (the whiteboards technique) runs pdf p265-268.
    ("Cadena de asociaciones", 189, 190, 3),
    ("El tiro al blanco", 265, 269, 5),
]


def fold(text):
    up = unicodedata.normalize("NFD", text.lower())
    up = "".join(c for c in up if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z]", "", up)


def clean_title(name):
    t = re.sub(r"\s+", " ", name.strip())
    t = re.sub(
        r"\b(?:[A-Za-z\u00c0-\u017f]\s){2,}[A-Za-z\u00c0-\u017f]\b",
        lambda m: re.sub(r"\s+", "", m.group(0)),
        t,
    )
    return t.strip().strip("|").strip()


def main():
    lines = TXT.read_text(encoding="utf-8", errors="replace").split("\n")

    page_of = []
    page = 1
    for ln in lines:
        # pdftotext emits page breaks as form feeds, sometimes several on one
        # line and sometimes wrapping the line's text:
        #   "\x0c\x0c  heading text"
        # Leading breaks advance the page BEFORE this line's text is assigned;
        # trailing breaks advance it AFTER. The text between two breaks
        # therefore belongs to the page that follows the first break.
        leading = len(ln) - len(ln.lstrip("\x0c"))
        page += leading
        page_of.append(page)
        page += ln.count("\x0c") - leading

    page_start = {}
    for i, p in enumerate(page_of):
        page_start.setdefault(p, i)

    index = json.loads(INDEX.read_text(encoding="utf-8"))
    existing_files = {t["file"] for t in index["techniques"]}
    added = []

    for title, p_start, p_end, section in MANUAL:
        if p_start not in page_start:
            print(f"skip {title!r}: page {p_start} not found")
            continue
        start_line = page_start[p_start]
        end_line = page_start.get(p_end, len(lines))

        # When the technique's heading is the first line of its page, the
        # slice should begin there rather than at the page top.
        first_line = lines[start_line].strip()
        if first_line and len(first_line) <= 70:
            # keep it - the heading IS part of the technique
            pass

        body = "\n".join(lines[start_line:end_line]).strip()
        if len(body) < 200:
            print(f"skip {title!r}: only {len(body)} chars")
            continue
        slug = re.sub(r"[^a-z0-9]+", "-", fold(title)).strip("-")[:40]
        fname = f"s{section}-x-{slug}.txt"
        if fname in existing_files:
            continue
        (OUTDIR / fname).write_text(body, encoding="utf-8")
        added.append(
            {
                "n": 0,
                "section": section,
                "code": None,
                "title_es": title,
                "printed_page": None,
                "pdf_page": p_start,
                "file": fname,
                "chars": len(body),
                "recovered": "manual body read",
            }
        )
        print(f"recovered {title!r}: pdf p{p_start}-{p_end}, {len(body)} chars")

    # Drop any technique already present at the same section and page: the
    # section-specific extractors may already have claimed it.
    existing_keys = {
        (t["section"], t.get("pdf_page")) for t in index["techniques"]
    }
    added = [
        a for a in added
        if (a["section"], a.get("pdf_page")) not in existing_keys
    ]

    index["techniques"].extend(added)
    index["techniques"].sort(key=lambda t: (t["section"], t.get("pdf_page") or 0))
    for i, t in enumerate(index["techniques"]):
        t["n"] = i + 1
    index["count"] = len(index["techniques"])
    index["chars_covered"] = sum(t.get("chars", 0) for t in index["techniques"])
    INDEX.write_text(json.dumps(index, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nindex: {index['count']} techniques, {index['chars_covered']} chars")


if __name__ == "__main__":
    main()
