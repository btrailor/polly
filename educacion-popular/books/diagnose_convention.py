#!/usr/bin/env python3
"""Decide the page-numbering convention empirically.

The extracted text marks page breaks with a form feed. It appears either at
the end of a page's last line or at the start of the next page's first line.
Under convention A (line belongs to the page it is on, counter increments
after) the FIRST line of every page is mis-assigned to the previous page, so
a slice starting at "page N" actually begins one line late and loses the
technique's heading.

The test: for each page, take its first content line under each convention
and check which one is a plausible page opening (not the tail of the previous
page's paragraph). A page break usually produces a short, standalone opening
line, while the tail of the previous page is a full-width paragraph line.

Better test: the running footer ends each page. Under the correct
convention, the footer must be the LAST content line of its page. So find,
for every footer, the distance from the footer to the end of its page under
each convention. The correct convention gives a consistent, small distance.
"""
import re
from pathlib import Path

BOOKS = Path("/Users/brettgershon/.openclaw/workspace/projects/educacion-popular/books")
TXT = BOOKS / "tomo1-full.txt"

FOOTER_RE = re.compile(
    r"^(?:[A-Za-zÀ-ÿ][\wÀ-ÿ'. ]{2,30}?)\s+(\d{1,2})\s*[.\s]\s*(\d{1,2})\s*$"
)


def build(lines):
    """Return (pages_a, pages_b, page_end_a, page_end_b)."""
    pa_map, pb_map = [], []
    end_a, end_b = {}, {}
    pa = pb = 1
    for i, ln in enumerate(lines):
        pa_map.append(pa)
        if ln.startswith("\x0c"):
            pb += 1
        pb_map.append(pb)

        # the page ends at the next line that starts a new page
        j = i + 1
        while j < len(lines) and not lines[j].startswith("\x0c") and "\x0c" not in lines[j]:
            j += 1
        end_a.setdefault(pa, i)
        end_b.setdefault(pb, i)

        pa += ln.count("\x0c")
        pb += ln.count("\x0c") - (1 if ln.startswith("\x0c") else 0)
    return pa_map, pb_map, end_a, end_b


def main():
    lines = TXT.read_text(encoding="utf-8", errors="replace").split("\n")
    pa, pb, end_a, end_b = build(lines)

    for name, pages, ends in (("A", pa, end_a), ("B", pb, end_b)):
        dists = []
        for i, ln in enumerate(lines):
            s = ln.strip()
            if not s or len(s) > 45:
                continue
            if not FOOTER_RE.match(s):
                continue
            p = pages[i]
            e = ends.get(p, i)
            dists.append(e - i)
        if not dists:
            continue
        from collections import Counter
        c = Counter(dists)
        common = c.most_common(5)
        print(f"convention {name}: footer-to-page-end distances {common}")
        print(f"   footers found: {len(dists)}; distance 0 = {c.get(0,0)}")
    print()

    # Direct check: show the first content line of pages 18 and 19 under both.
    for target in (17, 18, 19, 26):
        print(f"--- content around page {target} ---")
        for i, ln in enumerate(lines):
            if pa[i] == target or pb[i] == target:
                s = ln.strip()
                if s:
                    print(f"  A={pa[i]} B={pb[i]} | {s[:60]!r}")
        print()


if __name__ == "__main__":
    main()
