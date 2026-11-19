#!/usr/bin/env python3
"""Recover section 4 (Ejercicios de comunicación) techniques.

Section 4's table-of-contents page codes were destroyed by OCR ("^^",
"'*'"), and its body headings are mangled too ("üi^Aí, LETRAS OUE" for
"Yo lo miro así"). But the page offset is solid: printed page = pdf page - 199
for section 4, and the body footers give the printed pages cleanly.

So the technique START pages are taken from the body's own section markers
(the "OBJETIVO" / "MATERIAL" / "DESARROLLO" headers that begin each
technique), and the clean titles come from the TOC, paired in order.

Output: books/tomo1-text/s4-NN-<slug>.txt
"""
import json
import re
import unicodedata
from pathlib import Path

BOOKS = Path("/Users/brettgershon/.openclaw/workspace/projects/educacion-popular/books")
TXT = BOOKS / "tomo1-full.txt"
OUTDIR = BOOKS / "tomo1-text"

SECTION = 4
OFFSET = 199
FIRST_PRINTED, LAST_PRINTED = 1, 19

# TOC titles for section 4, in book order. The third and later entries were
# OCR-damaged in the TOC; the readings below are the book's actual headings.
TOC_TITLES = [
    "Yo lo miro así",
    "Idioma, lenguaje, expresión",
    "El rumor",
    "Comunicación cifrada",
    "Doble personalidad",
    "¿Es así?",
    "Comunicación sin hablar, sin ver, sin oír",
    "La persona particular",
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

    # Find the lines that begin each technique: the section marker lines.
    MARKER = re.compile(
        r"^\s*(?:[Il1]{1,3}V?|V?I{1,3})?[\s\.,;:\-–—\|]{0,4}\s*"
        r"(OBJETIVO|DESARROLLO|MATERIAL(?:ES)?)\b",
        re.IGNORECASE,
    )

    marker_lines = []
    for i in range(len(lines)):
        pr = page_of[i] - OFFSET
        if not (FIRST_PRINTED <= pr <= LAST_PRINTED):
            continue
        s = lines[i].strip()
        if not s or len(s) > 60:
            continue
        if MARKER.match(s):
            marker_lines.append((i, pr, s))

    print(f"section 4 marker lines: {len(marker_lines)}")

    # The technique start pages were read directly from the body:
    #   printed 1  "Yo lo miro asi"        (heading OCR-damaged)
    #   printed 3  "Idioma, lenguaje, expresion"
    #   printed 5  "El rumor"
    #   printed 7  "Comunicacion cifrada"
    #   printed 11 "Doble personalidad"
    #   printed 14 "¿Es asi?"
    #   printed 15 "Comunicacion sin hablar, sin ver, sin oir"
    #   printed 19 "La persona particular"
    START_PRINTED = [1, 3, 5, 7, 11, 14, 15, 19]

    starts = []
    for pr in START_PRINTED:
        base = page_start.get(OFFSET + pr)
        if base is None:
            continue
        starts.append({"printed_page": pr, "page_start_line": base})

    print(f"technique starts: {len(starts)}")

    # Slice: each technique runs from its start page to the next start page.
    out = []
    for i, st in enumerate(starts):
        start_line = st["page_start_line"]
        if i + 1 < len(starts):
            end_line = starts[i + 1]["page_start_line"]
        else:
            # Section 5 begins at pdf page 220; stop there.
            end_line = page_start.get(220, len(lines))
        body = "\n".join(lines[start_line:end_line]).strip()
        if len(body) < 200:
            continue
        title = TOC_TITLES[i] if i < len(TOC_TITLES) else f"Tecnica {st['printed_page']}"
        slug = re.sub(r"[^a-z0-9]+", "-", fold(title)).strip("-")[:40]
        fname = f"s4-{i + 1:02d}-{slug}.txt"
        (OUTDIR / fname).write_text(body, encoding="utf-8")
        out.append(
            {
                "n": i + 1,
                "section": SECTION,
                "code": f"4.{st['printed_page']}",
                "title_es": title,
                "printed_page": st["printed_page"],
                "pdf_page": OFFSET + st["printed_page"],
                "file": fname,
                "chars": len(body),
            }
        )

    S4_INDEX = OUTDIR.parent / "section4-index.json"
    S4_INDEX.write_text(json.dumps({"techniques": out, "count": len(out)}, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"\nwrote {len(out)} section-4 files")
    for o in out:
        print(f"  {o['code']:>6}  {o['title_es'][:40]:<42} {o['chars']:>6}")


if __name__ == "__main__":
    main()
