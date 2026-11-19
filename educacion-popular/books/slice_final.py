#!/usr/bin/env python3
"""Slice the book into per-technique files using printed-page arithmetic.

The scan's running footer carries "<Category> <section>.<printed page>".
Comparing that printed page with the PDF page it sits on reveals a CONSTANT
offset per section (front matter and illustrations shift the count):

    section 1: pdf = printed + 17
    section 2: pdf = printed + 79
    section 3: pdf = printed + 175
    section 4: pdf = printed + 199
    section 5: pdf = printed + 221

That is a far stronger anchor than matching titles, because the footers are
short and their numbers survive OCR well even when the category word does
not. The offset is measured from the data, not assumed.

The table of contents then supplies the clean titles: each TOC entry names
the printed page its technique starts on, so the technique's first PDF page
is printed + offset.

Output: books/tomo1-text/section-<n>-<NN>-<slug>.txt plus notes/TOMO1-INDEX.json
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


def parse_code(raw):
    s = raw.strip().replace(",", ".").replace("-", ".").replace(" ", ".").replace("T", "")
    m = re.match(r"^(\d{1,2})\.(\d{1,2})$", s)
    if not m:
        return None
    sec, pg = int(m.group(1)), int(m.group(2))
    if not (1 <= sec <= 5) or not (1 <= pg <= 99):
        return None
    return f"{sec}.{pg}"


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

    # ---------- measure the per-section offset ----------
    offsets = {1: {}, 2: {}, 3: {}, 4: {}, 5: {}}
    for i, ln in enumerate(lines):
        s = ln.strip()
        if not s or len(s) > 45:
            continue
        m = FOOTER_RE.match(s)
        if not m:
            continue
        sec, printed = int(m.group(1)), int(m.group(2))
        if not (1 <= sec <= 5) or not (1 <= printed <= 99):
            continue
        off = page_of[i] - printed
        offsets[sec][off] = offsets[sec].get(off, 0) + 1

    section_offset = {}
    for sec, counts in offsets.items():
        if not counts:
            continue
        best = max(counts.items(), key=lambda kv: kv[1])
        section_offset[sec] = best[0]
        print(f"section {sec}: offset {best[0]} (from {best[1]} footers, "
              f"runner-up {sorted(counts.values())[-2] if len(counts) > 1 else 0})")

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
        code = parse_code(m.group(2))
        toc.append({"section": current_sec, "code": code, "title_es": title})

    print(f"TOC entries: {len(toc)}")

    # ---------- locate each technique ----------
    placed = []
    for entry in toc:
        code = entry["code"]
        if code is None:
            continue
        sec = int(code.split(".")[0])
        printed = int(code.split(".")[1])
        off = section_offset.get(sec)
        if off is None:
            continue
        pdf_page = printed + off
        if pdf_page not in page_start:
            continue
        placed.append({**entry, "printed_page": printed, "pdf_page": pdf_page})

    # Keep the LAST occurrence of a code: a cross-reference in the prose can
    # produce an earlier, wrong match.
    by_code = {}
    for p in placed:
        key = (p["section"], p["code"])
        if key not in by_code or p["pdf_page"] > by_code[key]["pdf_page"]:
            by_code[key] = p
    placed = sorted(by_code.values(), key=lambda p: p["pdf_page"])

    print(f"located: {len(placed)}")

    # Display headings often sit on a page of their own, one page BEFORE the
    # printed page the footer refers to. Look back for the title so the slice
    # includes the technique's name.
    def find_heading(entry, start_line, lookback_lines=170):
        target = fold(entry["title_es"])
        if len(target) < 5:
            return None
        best = None
        best_score = 0.0
        for j in range(max(0, start_line - lookback_lines), start_line):
            s = lines[j].strip()
            if not s or len(s) > 70:
                continue
            f = fold(s)
            if len(f) < 5:
                continue
            score = difflib.SequenceMatcher(None, target, f).ratio()
            if len(target) >= 7 and any(target[i:i + 7] in f for i in range(len(target) - 6)):
                score = max(score, 0.80)
            # Prefer the CLOSEST match to the content page: a heading sits on
            # its own page just before the content, so among equally good
            # candidates take the latest one.
            if score > best_score or (score == best_score and best is not None and j > best):
                best_score = score
                best = j
        if best is not None and best_score >= 0.78:
            return best
        return None

    heading_hits = 0
    for p in placed:
        content_start = page_start.get(p["pdf_page"], 0)
        h = find_heading(p, content_start)
        if h is not None and h < content_start:
            p["content_line"] = content_start
            p["pdf_page"] = page_of[h]
            placed.sort(key=lambda x: x["pdf_page"])
            heading_hits += 1
    print(f"headings pulled in from the preceding page: {heading_hits}")

    # ---------- slice ----------
    if OUTDIR.exists():
        for f in OUTDIR.glob("*.txt"):
            f.unlink()
    OUTDIR.mkdir(parents=True, exist_ok=True)

    index = []
    for i, p in enumerate(placed):
        start_line = p.get("content_line", page_start.get(p["pdf_page"], 0))
        end_line = page_start.get(placed[i + 1]["pdf_page"], len(lines)) if i + 1 < len(placed) else len(lines)
        body = "\n".join(lines[start_line:end_line]).strip()
        if len(body) < 150:
            continue
        slug = re.sub(r"[^a-z0-9]+", "-", fold(p["title_es"])).strip("-")[:44]
        fname = f"s{p['section']}-{len(index) + 1:02d}-{slug}.txt"
        (OUTDIR / fname).write_text(body, encoding="utf-8")
        index.append(
            {
                "n": len(index) + 1,
                "section": p["section"],
                "code": p["code"],
                "title_es": p["title_es"],
                "printed_page": p["printed_page"],
                "pdf_page": p["pdf_page"],
                "file": fname,
                "chars": len(body),
            }
        )

    INDEX.write_text(
        json.dumps(
            {
                "source": "Tecnicas participativas para la educacion popular, Tomo I. "
                "2da edicion, CIDE Santiago de Chile, 1989. 279 pp.",
                "section_offsets": section_offset,
                "techniques": index,
                "count": len(index),
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"\nwrote {len(index)} technique files -> {OUTDIR}")
    for t in index:
        print(f"  {t['n']:>3}. [s{t['section']} p{t['pdf_page']:>3}] {t['title_es'][:44]}")


if __name__ == "__main__":
    main()
