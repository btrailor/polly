#!/usr/bin/env python3
"""Build the complete technique inventory for Tomo I from the body text.

The table of contents is unusable for this: its page codes were damaged by the
scan (section 4's codes came through as OCR garbage) and the codes it prints
are page numbers, not technique identifiers, so they cannot be used to align it
with the body.

The body is far more reliable. Every technique block opens with the technique
name, immediately followed by a section marker such as "I. OBJETIVO:" or
"OBJETIVO:". The running footer at the bottom of the page gives the
category.

So: find the OBJETIVO anchors, take the nearest preceding short line as the
title, and use the page footer for the category.

Output: JSON with the five sections and every technique + title + page code.
"""
import json
import re
import unicodedata
from pathlib import Path

BOOKS = Path("/Users/brettgershon/.openclaw/workspace/projects/educacion-popular/books")
TXT = BOOKS / "tomo1-full.txt"
OUT = Path("/Users/brettgershon/.openclaw/workspace/projects/educacion-popular/notes/TOMO1-TOC.json")

SECTIONS = [
    (1, "1. Dinamicas de animacion", ["animaci"]),
    (2, "2. Tecnicas de analisis general", ["lisis general", "n lisis general", "an lisis"]),
    (3, "3. Ejercicios de abstraccion", ["abstracci", "stracci"]),
    (4, "4. Ejercicios de comunicacion", ["comunicaci", "municaci", "miiicaci", "micaci"]),
    (5, "5. Dinamicas de organizacion y planificacion", ["organizaci", "rganizaci"]),
]

# Section markers that open a technique block
ANCHOR_RE = re.compile(
    r"^(?:[Il1]{1,3}V?|V?I{1,3})[\s\.,;:\-–—\|]*\s*(OBJETIVO|DESARROLLO|MATERIAL)\b",
    re.IGNORECASE,
)
BARE_ANCHOR_RE = re.compile(r"^\(?OBJETIVO\b", re.IGNORECASE)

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


def title_like(s):
    if not s or not (3 <= len(s) <= 60):
        return False
    if s.endswith((".", ",", ";")) and " " in s:
        return False
    if re.search(r"\b(de|la|el|los|las|que|para|con|se|su|una|por)\b", s, re.IGNORECASE):
        return False
    if len(s.split()) > 7:
        return False
    return bool(re.search(r"[A-Za-z\u00c0-\u017f]", s))


def main():
    lines = TXT.read_text(encoding="utf-8", errors="replace").split("\n")

    # Page boundaries: form feed characters separate pages.
    page_of = []
    page = 1
    for ln in lines:
        page_of.append(page)
        page += ln.count("\x0c")

    # Footer category per line: scan forward for the next footer-like line.
    footers = []  # (line_index, category_number)
    for i, ln in enumerate(lines):
        s = ln.strip()
        if not s or len(s) > 45:
            continue
        m = FOOTER_RE.match(s)
        if not m:
            continue
        f = fold(s[: s.rfind(m.group(1))]) if m.group(1) in s else fold(s)
        cat = None
        for num, _label, keys in SECTIONS:
            if any(k in f for k in keys):
                cat = num
                break
        if cat:
            footers.append((i, cat))

    def category_near(idx):
        best = None
        for i, cat in footers:
            if i >= idx:
                if best is None or i < best[0]:
                    best = (i, cat)
                break
        return best[1] if best else None

    # Find technique blocks via OBJETIVO anchors.
    techniques = []
    seen_titles = set()

    for i, ln in enumerate(lines):
        s = ln.strip()
        if len(s) > 45:
            continue
        if not (ANCHOR_RE.match(s) or BARE_ANCHOR_RE.match(s)):
            continue

        title = None
        for j in range(i - 1, max(-1, i - 10), -1):
            cand = lines[j].strip()
            if not cand:
                continue
            if FOOTER_RE.match(cand):
                continue
            if title_like(cand):
                title = clean_title(cand)
                break

        if not title:
            continue
        key = fold(title)
        if key in seen_titles:
            continue
        seen_titles.add(key)

        techniques.append(
            {
                "title_es": title,
                "category": category_near(i),
                "line": i,
                "page": page_of[i],
            }
        )

    techniques.sort(key=lambda t: (t["line"]))

    sections = []
    for num, label, _keys in SECTIONS:
        entries = [t for t in techniques if t["category"] == num]
        sections.append(
            {
                "order": num,
                "section_es": label,
                "count": len(entries),
                "techniques": [
                    {"n": i + 1, "title_es": t["title_es"], "page": t["page"]}
                    for i, t in enumerate(entries)
                ],
            }
        )

    unmatched = [t for t in techniques if t["category"] is None]
    total = sum(s["count"] for s in sections)

    result = {
        "source": "Tecnicas participativas para la educacion popular, Tomo I. "
        "2da edicion, CIDE Santiago de Chile, 1989. ISBN 9977-926-00-X. 279 pp.",
        "sections": sections,
        "total_techniques": total,
        "unmatched": len(unmatched),
        "unmatched_titles": [t["title_es"] for t in unmatched],
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"total={total} unmatched={len(unmatched)} -> {OUT}\n")
    for s in sections:
        print(f"=== {s['section_es']} ({s['count']}) ===")
        for t in s["techniques"]:
            print(f"  p{t['page']:>3}  {t['title_es']}")
        print()
    if unmatched:
        print("UNMATCHED:")
        for t in unmatched:
            print(f"  p{t['page']}  {t['title_es']}")


if __name__ == "__main__":
    main()
