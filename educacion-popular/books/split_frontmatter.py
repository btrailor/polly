#!/usr/bin/env python3
"""Split the book's front matter into translatable sections.

The book's front matter is not part of any technique, so the technique slicer
never saw it. It is the authors' own framework, and arguably the most
valuable part of the book for a reader - it is where they explain what the
techniques are for and when to use them.

Structure recovered from the text layer:

  p6-10   INTRODUCCIÓN
             ¿POR QUÉ TÉCNICAS PARTICIPATIVAS EN EDUCACIÓN POPULAR?
             USO Y PAPEL QUE LES DAMOS A LAS TÉCNICAS PARTICIPATIVAS
             ELEMENTOS A TOMAR EN CUENTA EN LA UTILIZACIÓN DE LAS TÉCNICAS
  p11-14  TIPOS DE TÉCNICAS
             A. Técnicas o Dinámicas Vivenciales
             B. Técnicas con Actuación
             C. Técnicas Auditivas y Audiovisuales
             D. Técnicas Visuales
             A LOS QUE COORDINAN
             Sugerencias para la discusión de una técnica

Output: books/frontmatter/<slug>.txt per section, plus a small index.
"""
import json
import re
import unicodedata
from pathlib import Path

BOOKS = Path("/Users/brettgershon/.openclaw/workspace/projects/educacion-popular/books")
TXT = BOOKS / "tomo1-full.txt"
OUTDIR = BOOKS / "frontmatter"

# (slug, start marker, end marker) - markers are matched case-insensitively
# against a normalised form of each line.
SECTIONS = [
    (
        "introduccion",
        r"^introduccion$",
        r"^usoypapel",
    ),
    (
        "uso-y-papel-de-las-tecnicas",
        r"^usoypapel",
        r"^elementosatomar",
    ),
    (
        "elementos-a-tomar-en-cuenta",
        r"^elementosatomar",
        r"^tiposdetecnicas$",
    ),
    (
        "tipos-de-tecnicas",
        r"^tiposdetecnicas$",
        r"^1\s*$|^presentaci[oó]n por parejas$|^el objetivo de las din[aá]micas",
    ),
]


def fold(text):
    """Normalise a heading for matching.

    The book's headings are often letter-spaced ("u s o Y PAPEL QUE LfcS
    DAMOS..."), so spaces between letters must be removed before comparing.
    """
    up = unicodedata.normalize("NFD", text.lower())
    up = "".join(c for c in up if unicodedata.category(c) != "Mn")
    up = re.sub(r"[^a-z0-9 ]+", " ", up)
    return re.sub(r"\s+", "", up)


def slugify(text, maxlen=44):
    s = re.sub(r"[^a-z0-9]+", "-", fold(text)).strip("-")
    return s[:maxlen].strip("-")


def main():
    lines = TXT.read_text(encoding="utf-8", errors="replace").split("\n")

    # Find the line index of each section start.
    starts = {}
    for i, ln in enumerate(lines):
        f = fold(ln.strip())
        if not f:
            continue
        for slug, start_re, _end in SECTIONS:
            if slug in starts:
                continue
            if re.match(start_re, f):
                starts[slug] = i
        if "tiposdetecnicas" in f and "tipos-de-tecnicas" not in starts:
            starts["tipos-de-tecnicas"] = i

    # The technique body begins at the first technique's heading.
    body_start = None
    for i, ln in enumerate(lines):
        if "objetivo" in fold(ln) and "presentaci" in fold(ln):
            body_start = i
            break
    if body_start is None:
        raise SystemExit("could not find where the techniques begin")

    print("section starts:")
    for slug, _, _ in SECTIONS:
        print(f"  {slug}: line {starts.get(slug)}")
    print(f"techniques begin at line {body_start}")

    OUTDIR.mkdir(parents=True, exist_ok=True)
    for f in OUTDIR.glob("*.txt"):
        f.unlink()

    ordered = sorted(
        [(s, starts[s]) for s in starts if s in starts and starts[s] < body_start],
        key=lambda x: x[1],
    )

    index = []
    for i, (slug, start) in enumerate(ordered):
        end = ordered[i + 1][1] if i + 1 < len(ordered) else body_start
        text = "\n".join(lines[start:end]).strip()
        if len(text) < 200:
            continue
        fname = f"{i + 1:02d}-{slug}.txt"
        (OUTDIR / fname).write_text(text, encoding="utf-8")
        index.append({
            "n": i + 1,
            "slug": slug,
            "file": fname,
            "chars": len(text),
            "first_line": lines[start].strip()[:60],
        })
        print(f"  wrote {fname} ({len(text)} chars) - {lines[start].strip()[:50]!r}")

    (OUTDIR / "index.json").write_text(
        json.dumps({"sections": index}, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"\n{len(index)} front-matter sections -> {OUTDIR}")


if __name__ == "__main__":
    main()
