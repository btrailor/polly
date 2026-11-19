#!/usr/bin/env python3
"""Report body regions not covered by any matched technique.

Re-runs the matching from split_techniques.py, then lists the gaps between
consecutive anchors, so techniques whose titles did not match can be located
by hand.
"""
import difflib
import json
import re
import unicodedata
from pathlib import Path

BOOKS = Path("/Users/brettgershon/.openclaw/workspace/projects/educacion-popular/books")
TXT = BOOKS / "tomo1-full.txt"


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
        page_of.append(page)
        page += ln.count("\x0c")

    start = None
    for i, ln in enumerate(lines):
        if re.match(r"^\s*[\u00cdI]NDICE\s*$", ln):
            start = i
            break

    SECTION_KEYS = {
        "DINAMICASDEANIMACION": 1,
        "TECNICASDEANALISISGENERAL": 2,
        "EJERCICIOSDEABSTRACCION": 3,
        "EJERCICIOSDECOMUNICACION": 4,
        "DINAMICASDEORGANIZACIONVPLANIFICACION": 5,
        "DINAMICASDEORGANIZACIONYPLANIFICACION": 5,
    }

    toc = []
    current_sec = None
    for ln in lines[start:]:
        if not ln.strip():
            continue
        sq = fold(ln).upper()
        matched = None
        for key, order in SECTION_KEYS.items():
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
        toc.append({"section": current_sec, "title_es": title, "folded": fold(title)})

    body_start = 0
    for i, ln in enumerate(lines):
        if re.search(r"1\s*din[a\u00e1]micas\s*$", ln.strip(), re.IGNORECASE):
            body_start = i
            break

    candidates = []
    for i, ln in enumerate(lines):
        s = ln.strip()
        if not (3 <= len(s) <= 60):
            continue
        if re.search(r"\b(OBJETIVO|DESARROLLO|MATERIAL|RECOMENDACIONES|VARIACIONES)\b", s, re.IGNORECASE):
            continue
        if body_start < i < start:
            candidates.append((i, fold(s), s))

    anchors = []
    for entry in toc:
        target = entry["folded"]
        if len(target) < 4:
            continue
        best, best_score = None, 0.0
        for (i, ftext, disp) in candidates:
            if not ftext:
                continue
            score = difflib.SequenceMatcher(None, target, ftext).ratio()
            if len(target) >= 6 and ftext.startswith(target[: len(target) - 3]):
                score = max(score, 0.93)
            if score > best_score:
                best_score, best = score, (i, disp)
        if best and best_score >= 0.60:
            anchors.append({**entry, "line": best[0], "score": round(best_score, 3)})

    anchors.sort(key=lambda a: a["line"])
    print(f"anchors: {len(anchors)}  body {body_start}..{start}\n")

    # Gaps between anchors
    print("=== GAPS (uncovered body regions) ===")
    prev_end = body_start
    for a in anchors:
        if a["line"] - prev_end > 12:
            gap_lines = lines[prev_end:a["line"]]
            gap_chars = sum(len(x) for x in gap_lines)
            if gap_chars > 400:
                print(f"\n--- gap lines {prev_end}..{a['line']} (pages {page_of[prev_end]}-{page_of[a['line']]}) {gap_chars} chars ---")
                for g in gap_lines[:22]:
                    if g.strip():
                        print(f"    {g.strip()[:78]}")
        prev_end = a["line"]

    if start - prev_end > 12:
        print(f"\n--- trailing gap {prev_end}..{start} ---")
        for g in lines[prev_end:prev_end + 22]:
            if g.strip():
                print(f"    {g.strip()[:78]}")


if __name__ == "__main__":
    main()
