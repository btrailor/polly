#!/usr/bin/env python3
"""Slice the full book text into one file per technique.

The table of contents carries the clean, complete list of technique titles in
book order; the body scan is noisy. So the TOC is the authority on *what* the
techniques are and in *what order*, and the body supplies the prose.

Matching TOC titles to body lines is the hard part. The body line can be
badly damaged by OCR ("e l amigo secreto", "eanaífi^ta revuelta"), and for
some techniques the TOC title is damaged too ("Chocoljít'jtio"), so no text
similarity can connect them.

Approach: score every (TOC entry, body candidate) pair independently, then
choose the set of pairs that is consistent with book order, using a
weighted longest-increasing-subsequence over body positions. This is
order-preserving and globally optimal, so one bad match cannot shift every
entry after it the way a greedy cursor does.

Scoring combines:
  * difflib ratio over accent-folded, letter-spacing-normalised forms
  * a prefix bonus (body line may carry trailing junk)
  * a containment bonus (OCR may corrupt the middle of the title)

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

THRESHOLD = 0.58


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
    s = raw.strip().replace(",", ".").replace("-", ".").replace(" ", ".")
    s = s.replace("T", "")
    m = re.match(r"^(\d{1,2})\.(\d{1,2})$", s)
    if not m:
        return None
    sec, pg = int(m.group(1)), int(m.group(2))
    if not (1 <= sec <= 5) or not (1 <= pg <= 99):
        return None
    return f"{sec}.{pg}"


def score_pair(target, ftext):
    """Similarity between a folded TOC title and a folded body line."""
    if not target or not ftext:
        return 0.0
    best = difflib.SequenceMatcher(None, target, ftext).ratio()
    if len(target) >= 6 and ftext.startswith(target[: len(target) - 3]):
        best = max(best, 0.93)
    # containment: a contiguous run of the title appears inside the body line
    if len(target) >= 7:
        for size in (9, 8, 7):
            if len(target) < size:
                continue
            for start in range(0, len(target) - size + 1):
                if target[start:start + size] in ftext:
                    return max(best, 0.72 + 0.02 * size)
    return best


def weighted_lis(pairs):
    """Longest increasing subsequence by body position, weighted by score.

    pairs: list of (toc_index, body_pos, score), sorted by toc_index.
    Returns the chosen pairs in order.
    """
    n = len(pairs)
    if n == 0:
        return []
    # dp[i] = best total score of an increasing subsequence ending at i
    dp = [0.0] * n
    prev = [-1] * n
    for i in range(n):
        dp[i] = pairs[i][2]
        for j in range(i):
            if pairs[j][1] < pairs[i][1] and dp[j] + pairs[i][2] > dp[i]:
                dp[i] = dp[j] + pairs[i][2]
                prev[i] = j
    # reconstruct
    best_i = max(range(n), key=lambda i: dp[i])
    chain = []
    while best_i != -1:
        chain.append(pairs[best_i])
        best_i = prev[best_i]
    chain.reverse()
    return chain


def main():
    lines = TXT.read_text(encoding="utf-8", errors="replace").split("\n")

    start = None
    for i, ln in enumerate(lines):
        if re.match(r"^\s*[\u00cdI]NDICE\s*$", ln):
            start = i
            break
    if start is None:
        raise SystemExit("no INDICE heading found")

    # ---------- TOC ----------
    toc = []
    current_sec = None
    for ln in lines[start:]:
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
        toc.append(
            {
                "section": current_sec,
                "code": parse_code(m.group(2)),
                "title_es": title,
                "folded": fold(title),
            }
        )

    # ---------- body candidates ----------
    body_start = 0
    for i, ln in enumerate(lines):
        if re.search(r"1\s*din[a\u00e1]micas\s*$", ln.strip(), re.IGNORECASE):
            body_start = i
            break

    candidates = []
    for i, ln in enumerate(lines):
        s = ln.strip()
        if not (2 <= len(s) <= 70):
            continue
        if re.search(r"\b(OBJETIVO|DESARROLLO|MATERIAL|RECOMENDACIONES|VARIACIONES)\b", s, re.IGNORECASE):
            continue
        if body_start < i < start:
            candidates.append((i, fold(s), s))

    # ---------- score every pair independently ----------
    scored = []
    for ti, entry in enumerate(toc):
        target = entry["folded"]
        if len(target) < 4:
            continue
        best = None
        for (i, ftext, disp) in candidates:
            s = score_pair(target, ftext)
            if best is None or s > best[0]:
                best = (s, i, disp)
        if best and best[0] >= THRESHOLD:
            scored.append((ti, best[1], best[0]))

    # ---------- order-preserving global selection ----------
    chosen = weighted_lis(scored)
    chosen_toc = {ti for ti, _pos, _s in chosen}

    anchors = []
    misses = []
    for ti, entry in enumerate(toc):
        if ti in chosen_toc:
            pos, score = next((p, s) for (t, p, s) in chosen if t == ti)
            anchors.append({**entry, "line": pos, "score": round(score, 3)})
        else:
            misses.append(entry)

    print(f"TOC={len(toc)} matched={len(anchors)} missed={len(misses)}")
    for m in misses:
        print(f"   MISS [{m['section']}] {m['title_es']!r}")

    # ---------- slice ----------
    if OUTDIR.exists():
        for f in OUTDIR.glob("*.txt"):
            f.unlink()
    OUTDIR.mkdir(parents=True, exist_ok=True)

    index = []
    for i, a in enumerate(anchors):
        start_line = a["line"]
        end_line = anchors[i + 1]["line"] if i + 1 < len(anchors) else len(lines)
        body = "\n".join(lines[start_line:end_line]).strip()
        if len(body) < 150:
            continue
        slug = re.sub(r"[^a-z0-9]+", "-", fold(a["title_es"])).strip("-")[:48]
        fname = f"s{a['section']}-{i + 1:02d}-{slug}.txt"
        (OUTDIR / fname).write_text(body, encoding="utf-8")
        index.append(
            {
                "n": len(index) + 1,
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
                "missed": [{"section": m["section"], "title_es": m["title_es"]} for m in misses],
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"\nwrote {len(index)} technique files -> {OUTDIR}")


if __name__ == "__main__":
    main()
