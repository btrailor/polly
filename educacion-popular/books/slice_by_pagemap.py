#!/usr/bin/env python3
"""Slice the book into per-technique files using page arithmetic.

Title matching is unreliable: OCR damages the titles in both the table of
contents and the body ("e l amigo secreto", "Chocoljít'jtio"), so fuzzy
similarity cannot connect them reliably.

Page arithmetic is reliable. The running footer on every body page carries
"<Category> <section>.<page>", where the number is the printed page. The
table of contents lists each technique with the code of the page it starts on.
So:

  * build code -> pdf page from the footers (last occurrence wins, because
    earlier matches are cross-references in the prose)
  * each technique's content runs from its start page to the next
    technique's start page
  * the technique's own title is whatever short heading line sits at the top
    of its start page

Output: books/tomo1-text/section-<n>-<NN>-<slug>.txt plus notes/TOMO1-INDEX.json
"""
import json
import re
import unicodedata
from pathlib import Path

BOOKS = Path("/Users/brettgershon/.openclaw/workspace/projects/educacion-popular/books")
TXT = BOOKS / "tomo1-full.txt"
OUTDIR = BOOKS / "tomo1-text"
INDEX = Path("/Users/brettgershon/.openclaw/workspace/projects/educacion-popular/notes/TOMO1-INDEX.json")

SECTION_KEYS = {
    "DINAMICASDEANIMACION": (1, "1. Dinamicas de animacion"),
    "TECNICASDEANALISISGENERAL": (2, "2. Tecnicas de analisis general"),
    "EJERCICIOSDEABSTRACCION": (3, "3. Ejercicios de abstraccion"),
    "EJERCICIOSDECOMUNICACION": (4, "4. Ejercicios de comunicacion"),
    "DINAMICASDEORGANIZACIONVPLANIFICACION": (5, "5. Dinamicas de organizacion y planificacion"),
    "DINAMICASDEORGANIZACIONYPLANIFICACION": (5, "5. Dinamicas de organizacion y planificacion"),
}

FOOTER_RE = re.compile(
    r"^(?:[A-Za-z\u00c0-\u017f][\w\u00c0-\u017f'. ]{2,30}?)\s+(\d{1,2})\s*[.\s]\s*(\d{1,2})\s*$"
)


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

    # pdf page per line
    page_of = []
    page = 1
    for ln in lines:
        page_of.append(page)
        page += ln.count("\x0c")

    # line index per pdf page (first line of each page)
    page_start = {}
    for i, p in enumerate(page_of):
        page_start.setdefault(p, i)

    # ---------- TOC ----------
    toc_start = None
    for i, ln in enumerate(lines):
        if re.match(r"^\s*[\u00cdI]NDICE\s*$", ln):
            toc_start = i
            break
    if toc_start is None:
        raise SystemExit("no INDICE heading found")

    toc = []
    current_sec = None
    for ln in lines[toc_start:]:
        if not ln.strip():
            continue
        sq = fold(ln).upper()
        matched = None
        for key, (order, label) in SECTION_KEYS.items():
            if sq.startswith(key):
                matched = order
                break
        if matched:
            current_sec = matched
            continue
        if current_sec is None:
            continue
        m = re.match(r"^(.*?)\s{2,}(\S+)\s*$", ln)
        if not m:
            continue
        title = clean_title(m.group(1))
        if not title or len(title) < 2 or len(title) > 80:
            continue
        raw = m.group(2).strip().replace(",", ".").replace("-", ".").replace(" ", ".").replace("T", "")
        cm = re.match(r"^(\d{1,2})\.(\d{1,2})$", raw)
        code = f"{int(cm.group(1))}.{int(cm.group(2))}" if cm else None
        toc.append({"section": current_sec, "code": code, "title_es": title})

    # ---------- footer page map ----------
    last_page = {}
    for i, ln in enumerate(lines):
        s = ln.strip()
        if not s or len(s) > 45:
            continue
        m = FOOTER_RE.match(s)
        if not m:
            continue
        sec, pg = int(m.group(1)), int(m.group(2))
        if not (1 <= sec <= 5) or not (1 <= pg <= 99):
            continue
        code = f"{sec}.{pg}"
        p = page_of[i]
        if code not in last_page or p > last_page[code]:
            last_page[code] = p

    # ---------- locate each technique by its start page ----------
    placed = []
    for entry in toc:
        code = entry["code"]
        if code is None:
            continue
        pdf_page = last_page.get(code)
        if pdf_page is None:
            continue
        placed.append({**entry, "pdf_page": pdf_page})

    # sort by pdf page, then slice
    placed.sort(key=lambda e: e["pdf_page"])
    print(f"TOC={len(toc)} locatable={len(placed)}")

    # ---------- build slices ----------
    if OUTDIR.exists():
        for f in OUTDIR.glob("*.txt"):
            f.unlink()
    OUTDIR.mkdir(parents=True, exist_ok=True)

    index = []
    for i, e in enumerate(placed):
        start_line = page_start.get(e["pdf_page"], 0)
        end_line = page_start.get(placed[i + 1]["pdf_page"], len(lines)) if i + 1 < len(placed) else len(lines)
        body = "\n".join(lines[start_line:end_line]).strip()
        if len(body) < 150:
            print(f"  skip {e['code']} {e['title_es']!r} (only {len(body)} chars)")
            continue
        slug = re.sub(r"[^a-z0-9]+", "-", fold(e["title_es"])).strip("-")[:44]
        fname = f"s{e['section']}-{len(index) + 1:02d}-{slug}.txt"
        (OUTDIR / fname).write_text(body, encoding="utf-8")
        index.append(
            {
                "n": len(index) + 1,
                "section": e["section"],
                "code": e["code"],
                "title_es": e["title_es"],
                "pdf_page": e["pdf_page"],
                "file": fname,
                "chars": len(body),
            }
        )

    INDEX.write_text(
        json.dumps(
            {
                "source": "Tecnicas participativas para la educacion popular, Tomo I. "
                "2da edicion, CIDE Santiago de Chile, 1989. 279 pp.",
                "techniques": index,
                "count": len(index),
                "unplaced": [
                    {"section": t["section"], "code": t["code"], "title_es": t["title_es"]}
                    for t in toc
                    if t not in placed
                ],
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"\nwrote {len(index)} technique files -> {OUTDIR}")
    for t in index:
        print(f"  {t['n']:>3}. [{t['section']} p{t['pdf_page']:>3}] {t['title_es'][:46]:<48} {t['chars']:>6}")


if __name__ == "__main__":
    main()
