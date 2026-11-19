#!/usr/bin/env python3
"""Extract the technique inventory from OCR'd Tomo I pages.

The OCR merges the section headers ("I. OBJETIVO", "II. DESARROLLO") into
body lines and mangles their roman numerals, so header matching is unreliable.
What IS reliable is the running footer printed at the bottom of every page:
"Animación 1.1", "Análisis General 2.25", "Organización y Planificación 5.54".
The footer carries both the category and the technique's page code.

So: one technique per distinct footer code. The title is the heading line of
the technique block, which sits at the top of the page where the code changes
(or immediately above the "OBJETIVO" text). Page blocks are usually introduced
by a short lowercase-ish title line.

Output: JSON list of {order, title, category, code, page}.
"""
import json
import re
from pathlib import Path

TXT_DIR = Path("/Users/brettgershon/.openclaw/workspace/projects/educacion-popular/books/ocr-tomo1-txt")
OUT = Path("/Users/brettgershon/.openclaw/workspace/projects/educacion-popular/notes/TOMO1-TECHNIQUES.json")

FOOTER_RE = re.compile(
    r"^(Animaci[oó]n|An[aá]lisis(?:\s+General)?|Abstracci[oó]n|Comunicaci[oó]n|"
    r"Organizaci[oó]n(?:\s+y\s+Plan\w+)?|Presentaci[oó]n)\s+(\d+\.\d+)\s*$",
    re.IGNORECASE,
)

# Lines that are section markers even when OCR mangles the numerals
MARKER_RE = re.compile(
    r"^(I{1,3}[Il1]{0,3}V?|V?I{1,3})[\s\.,—\-–:|]*\s*"
    r"(OBJETIVO|DESARROLLO|MATERIAL|PROCEDIMIENTO|RECOMENDACIONES|"
    r"CUANDO\s+SE\s+UTILIZA|VARIACIONES|EJEMPLO|NOTA|INTRODUCCION|"
    r"ANEXO|PARTICIPANTES|DISCUSION|CUANDO\s+NO)",
    re.IGNORECASE,
)

# A technique title: short, alphabetic, no terminal sentence punctuation
TITLE_RE = re.compile(r"^[A-Za-zÀ-ÿ¿¡][A-Za-zÀ-ÿ0-9¿¡\s'’\"()\-–—.,:!?]{2,60}$")


def load_pages():
    out = []
    for p in sorted(TXT_DIR.glob("p-*.txt")):
        n = int(p.stem.split("-")[1])
        out.append((n, p.read_text(encoding="utf-8", errors="replace")))
    return out


def is_title_like(cand):
    cand = cand.strip()
    if not cand or len(cand) < 4:
        return False
    if not TITLE_RE.match(cand):
        return False
    if MARKER_RE.match(cand):
        return False
    if FOOTER_RE.match(cand):
        return False
    # Too many words = prose, not a heading
    if len(cand.split()) > 7:
        return False
    # Heading-like lines have no lowercase run of sentence words
    if re.search(r"\b(de|la|el|que|en|y|los|las|un|una|para|con|por|se|su)\b", cand, re.IGNORECASE):
        return False
    return True


def main():
    pages = load_pages()
    techniques = []
    seen = set()

    for pageno, text in pages:
        lines = [ln.rstrip() for ln in text.split("\n")]

        footer = None
        for line in reversed(lines):
            m = FOOTER_RE.match(line.strip())
            if m:
                footer = (m.group(1).strip(), m.group(2))
                break
        if not footer:
            continue
        category, code = footer
        if code in seen:
            continue

        # The title is the first title-like line near the top of the page,
        # before the body starts. Scan the first 25 lines.
        title = None
        for line in lines[:25]:
            cand = line.strip()
            if is_title_like(cand):
                title = cand
                break

        seen.add(code)
        techniques.append(
            {
                "order": len(techniques) + 1,
                "title": title,
                "category": category,
                "code": code,
                "page": pageno,
            }
        )

    result = {
        "source": "Tecnicas participativas para la educacion popular, Tomo I, 8th ed. (ALFORJA, 1999)",
        "pages_ocrd": len(pages),
        "techniques_found": len(techniques),
        "techniques": techniques,
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"techniques={len(techniques)} -> {OUT}\n")
    for t in techniques:
        mark = "" if t["title"] else "   <-- NO TITLE"
        print(f"{t['order']:>3}. [{t['code']:>6}] {t['category'][:20]:<20} {t['title']}{mark}")


if __name__ == "__main__":
    main()
