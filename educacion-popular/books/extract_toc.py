#!/usr/bin/env python3
"""Parse the table of contents out of the extracted text layer.

The TOC lines are "<Technique name>   <page code>", but the text layer has
two complications:

  * Section headers are letter-spaced: "D I N Á M I C A S DE A N I M A C I Ó N"
    and the same for the other four sections.
  * Page codes come in several shapes, including OCR damage:
    "1.1", "2.24", "5-29", "1,32", "1 43", "T.5", "17".

Strategy: compare accent-folded, whitespace-stripped forms so letter-spacing
and accents never block a match, and split the trailing code with a
permissive pattern that tolerates a missing separator and a leading T.

Output: JSON with the five sections and every technique + page code.
"""
import json
import re
import unicodedata
from pathlib import Path

BOOKS = Path("/Users/brettgershon/.openclaw/workspace/projects/educacion-popular/books")
TXT = BOOKS / "tomo1-full.txt"
OUT = Path("/Users/brettgershon/.openclaw/workspace/projects/educacion-popular/notes/TOMO1-TOC.json")

SECTION_KEYS = {
    "DINAMICASDEANIMACION": ("1. Dinamicas de animacion", 1),
    "TECNICASDEANALISISGENERAL": ("2. Tecnicas de analisis general", 2),
    "EJERCICIOSDEABSTRACCION": ("3. Ejercicios de abstraccion", 3),
    "EJERCICIOSDECOMUNICACION": ("4. Ejercicios de comunicacion", 4),
    "DINAMICASDEORGANIZACIONYPLANIFICACION": (
        "5. Dinamicas de organizacion y planificacion",
        5,
    ),
}


def squash(line):
    """Uppercase, strip accents, keep only letters - defeats letter-spacing."""
    up = unicodedata.normalize("NFD", line.upper())
    up = "".join(c for c in up if unicodedata.category(c) != "Mn")
    return re.sub(r"[^A-Z]", "", up)


def parse_code(raw):
    """Normalise a page code to 'N.M'. Returns None when implausible."""
    s = raw.strip().replace(",", ".").replace("-", ".").replace(" ", ".")
    s = s.replace("T", "")  # OCR turned '1.5' into 'T.5'
    m = re.match(r"^(\d{1,2})\.(\d{1,2})$", s)
    if not m:
        return None
    sec, pg = int(m.group(1)), int(m.group(2))
    if not (1 <= sec <= 5) or not (1 <= pg <= 99):
        return None
    return f"{sec}.{pg}"


def clean_title(name):
    """Undo the letter-spacing that the PDF text layer preserves."""
    t = re.sub(r"\s+", " ", name.strip())
    # "E l  c o r r e o" -> "El correo"
    t = re.sub(
        r"\b(?:[A-Za-z\u00c0-\u017f]\s){2,}[A-Za-z\u00c0-\u017f]\b",
        lambda m: re.sub(r"\s+", "", m.group(0)),
        t,
    )
    return t.strip()


def main():
    lines = TXT.read_text(encoding="utf-8", errors="replace").split("\n")

    start = None
    for i, ln in enumerate(lines):
        if re.match(r"^\s*[\u00cdI]NDICE\s*$", ln):
            start = i
            break
    if start is None:
        raise SystemExit("no INDICE heading found")

    end = None
    for i in range(start + 60, min(start + 500, len(lines))):
        if "cide" in lines[i].lower():
            end = i
            break
    if end is None:
        end = min(start + 500, len(lines))

    sections = []
    current = None

    for ln in lines[start:end]:
        if not ln.strip():
            continue

        squashed = squash(ln)
        matched = None
        for key, (label, order) in SECTION_KEYS.items():
            if squashed.startswith(key):
                matched = (label, order)
                break

        if matched:
            label, order = matched
            current = {"order": order, "section_es": label, "techniques": []}
            sections.append(current)
            continue

        if current is None:
            continue

        m = re.match(r"^(.*?)\s{2,}(\S+)\s*$", ln)
        if not m:
            continue
        name, raw_code = m.group(1).strip(), m.group(2).strip()

        code = parse_code(raw_code)
        if code is None:
            continue
        if not code.startswith(f"{current['order']}."):
            continue

        title = clean_title(name)
        if not title or len(title) < 2 or len(title) > 80:
            continue

        current["techniques"].append(
            {"n": len(current["techniques"]) + 1, "code": code, "title_es": title}
        )

    result = {
        "source": "Tecnicas participativas para la educacion popular, Tomo I. "
        "2da edicion, CIDE Santiago de Chile, 1989. ISBN 9977-926-00-X. 279 pp.",
        "sections": sections,
        "total_techniques": sum(len(s["techniques"]) for s in sections),
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"total techniques: {result['total_techniques']} -> {OUT}\n")
    for s in sections:
        print(f"=== {s['section_es']} ({len(s['techniques'])}) ===")
        for t in s["techniques"]:
            print(f"  {t['code']:>6}  {t['title_es']}")
        print()


if __name__ == "__main__":
    main()
