#!/usr/bin/env python3
"""Map the book's printed page codes to PDF page numbers.

The running footer on every body page carries "<Category> <section>.<page>",
where the second number is the printed page number within that section. The
table of contents lists each technique with the code of the page it starts on.

So the technique list can be located by page arithmetic rather than by fuzzy
matching damaged titles - far more reliable, because the footers are short
and repeated exactly.

A cross-reference in the prose can also match the footer pattern ("véase la
técnica 1.3"), so the LAST occurrence of each code in reading order is used,
and the resulting map is checked for monotonicity.

Output: notes/TOMO1-PAGEMAP.json
"""
import json
import re
import unicodedata
from pathlib import Path

BOOKS = Path("/Users/brettgershon/.openclaw/workspace/projects/educacion-popular/books")
TXT = BOOKS / "tomo1-full.txt"
OUT = Path("/Users/brettgershon/.openclaw/workspace/projects/educacion-popular/notes/TOMO1-PAGEMAP.json")

FOOTER_RE = re.compile(
    r"^(?:[A-Za-z\u00c0-\u017f][\w\u00c0-\u017f'. ]{2,30}?)\s+(\d{1,2})\s*[.\s]\s*(\d{1,2})\s*$"
)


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

    # code -> list of pdf pages where it appears
    occurrences = {}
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
        occurrences.setdefault(f"{sec}.{pg}", []).append(page_of[i])

    # The LAST occurrence is the real footer; earlier ones are cross-references.
    last = {code: max(pages) for code, pages in occurrences.items()}
    first = {code: min(pages) for code, pages in occurrences.items()}

    # Check monotonicity within each section for the last-occurrence map.
    report = {"sections": {}, "non_monotonic": []}
    for sec in range(1, 6):
        codes = sorted(
            (c for c in last if int(c.split(".")[0]) == sec),
            key=lambda c: int(c.split(".")[1]),
        )
        seq = [(c, last[c]) for c in codes]
        ok = all(seq[i][1] <= seq[i + 1][1] for i in range(len(seq) - 1))
        if not ok:
            report["non_monotonic"].append(sec)
        report["sections"][str(sec)] = {
            "monotonic": ok,
            "count": len(seq),
            "first": seq[0] if seq else None,
            "last": seq[-1] if seq else None,
        }
        if not ok:
            bad = [
                (seq[i], seq[i + 1])
                for i in range(len(seq) - 1)
                if seq[i][1] > seq[i + 1][1]
            ]
            print(f"section {sec}: {len(bad)} inversions, first 5: {bad[:5]}")

    report["map_last"] = last
    report["map_first"] = first
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nwrote {OUT}")
    for sec in range(1, 6):
        d = report["sections"][str(sec)]
        print(f"  section {sec}: {d['count']:>3} codes, monotonic={d['monotonic']}, "
              f"pdf {d['first'][1] if d['first'] else '?'}..{d['last'][1] if d['last'] else '?'}")


if __name__ == "__main__":
    main()
