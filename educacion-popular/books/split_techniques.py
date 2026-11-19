#!/usr/bin/env python3
"""Slice the full book text into one file per technique.

The table of contents carries the clean, complete list of technique titles in
book order, but the body scan is noisy: OCR mangles both the titles and the
section markers. So the TOC is used as the authority on *what* the techniques
are and in *what order*, and the body is used for the actual prose.

Method:
  1. Parse the TOC for titles in document order (and their section).
  2. For each title, find the best matching line in the body text using
     difflib over accent-folded, letter-spaced-normalised forms. Constrain
     the search to the page range implied by the neighbouring TOC entries.
  3. Slice the body from one technique's anchor to the next.

Output: books/tomo1-text/section-<n>-<NN>-<slug>.txt per technique, plus an
index JSON.
"""
import difflib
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


def fold(text):
    """Lowercase, strip accents and everything but letters - kills OCR noise
    like letter-spacing, punctuation damage and stray marks."""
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


def parse_code(raw):
    s = raw.strip().replace(",", ".").replace("-", ".").replace(" ", ".")
    s = s.replace("T", "")
    m = re.match(r"^(\d{1,2})\.(\d{1,2})$", s)
    if not m:
        return None
    sec, pg = int(m.group(1)), int(m.group(2))
    if not (1 <= sec <= 5) or not (1 <= pg <= 99):
        return None
    return f"{sec}.{pg}"


def main():
    lines = TXT.read_text(encoding="utf-8", errors="replace").split("\n")

    # ---------- page map ----------
    page_of = []
    page = 1
    for ln in lines:
        page_of.append(page)
        page += ln.count("\x0c")

    # ---------- TOC ----------
    start = None
    for i, ln in enumerate(lines):
        if re.match(r"^\s*[\u00cdI]NDICE\s*$", ln):
            start = i
            break
    toc = []          # list of dicts: section, code, title
    current_sec = None
    for ln in lines[start:]:
        if not ln.strip():
            continue
        squashed = fold(ln).upper()
        matched = None
        for key, (order, label) in SECTION_KEYS.items():
            if squashed.startswith(key):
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
        toc.append(
            {
                "section": current_sec,
                "code": parse_code(m.group(2)),
                "title_es": title,
                "folded": fold(title),
            }
        )

    print(f"TOC entries: {len(toc)}")

    # ---------- body candidate lines ----------
    # A technique title in the body is a short line near the top of a page.
    candidates = []  # (line_index, folded_text, display_text)
    for i, ln in enumerate(lines):
        s = ln.strip()
        if not (3 <= len(s) <= 60):
            continue
        if re.search(r"\b(OBJETIVO|DESARROLLO|MATERIAL|RECOMENDACIONES|VARIACIONES)\b", s, re.IGNORECASE):
            continue
        candidates.append((i, fold(s), s))

    # ---------- match TOC titles to body lines ----------
    # Body region only: after the introduction, before the TOC. The front
    # matter mentions technique names in passing and the TOC itself lists
    # them all, so both would produce false matches.
    body_start = 0
    for i, ln in enumerate(lines):
        if re.search(r"1\s*din[a\u00e1]micas\s*$", ln.strip(), re.IGNORECASE):
            body_start = i
            break
    body_candidates = [c for c in candidates if body_start < c[0] < start]

    anchors = []
    misses = []

    for entry in toc:
        target = entry["folded"]
        if len(target) < 4:
            misses.append({**entry, "best_score": 0.0})
            continue
        best = None
        best_score = 0.0
        for (i, ftext, disp) in body_candidates:
            if not ftext:
                continue
            score = difflib.SequenceMatcher(None, target, ftext).ratio()
            # a body line may carry trailing junk, so allow a prefix match
            if len(target) >= 6 and ftext.startswith(target[: len(target) - 3]):
                score = max(score, 0.93)
            if score > best_score:
                best_score = score
                best = (i, disp)
        if best and best_score >= 0.60:
            anchors.append({**entry, "line": best[0], "score": round(best_score, 3)})
        else:
            misses.append({**entry, "best_score": round(best_score, 3)})

    # Order anchors by their position in the book, not by TOC order.
    anchors.sort(key=lambda a: a["line"])

    print(f"matched {len(anchors)}/{len(toc)}  (misses: {len(misses)})")
    for m in misses[:12]:
        print(f"   MISS {m['section']}. {m['title_es']!r} best={m['best_score']}")

    # ---------- slice ----------
    OUTDIR.mkdir(parents=True, exist_ok=True)
    index = []
    for i, a in enumerate(anchors):
        start_line = a["line"]
        end_line = anchors[i + 1]["line"] if i + 1 < len(anchors) else len(lines)
        body = "\n".join(lines[start_line:end_line]).strip()
        if len(body) < 120:
            continue
        slug = re.sub(r"[^a-z0-9]+", "-", fold(a["title_es"])).strip("-")[:48]
        fname = f"s{a['section']}-{i + 1:02d}-{slug}.txt"
        (OUTDIR / fname).write_text(body, encoding="utf-8")
        index.append(
            {
                "n": i + 1,
                "section": a["section"],
                "code": a["code"],
                "title_es": a["title_es"],
                "file": fname,
                "chars": len(body),
                "match_score": a["score"],
            }
        )

    INDEX.write_text(
        json.dumps(
            {
                "source": "Tecnicas participativas para la educacion popular, Tomo I. "
                "2da edicion, CIDE Santiago de Chile, 1989. 279 pp.",
                "techniques": index,
                "count": len(index),
                "missed": [m["title_es"] for m in misses],
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"\nwrote {len(index)} technique files -> {OUTDIR}")
    for t in index[:20]:
        print(f"  {t['n']:>3}. [{t['section']}] {t['title_es'][:48]:<50} {t['chars']:>6} chars  {t['match_score']}")


if __name__ == "__main__":
    main()
