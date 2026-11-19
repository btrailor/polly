#!/usr/bin/env python3
"""Merge the section-4 extraction into the master technique index.

slice_final.py handles sections 1, 2, 3 and 5 from the table of contents.
Section 4's TOC page codes were destroyed by the scan, so it is extracted
separately by extract_section4.py from the body's own page structure.

This script merges the two into one index, ordered by book position.

Output: notes/TOMO1-INDEX.json
"""
import json
from pathlib import Path

NOTES = Path("/Users/brettgershon/.openclaw/workspace/projects/educacion-popular/notes")
BOOKS = Path("/Users/brettgershon/.openclaw/workspace/projects/educacion-popular/books")
INDEX = NOTES / "TOMO1-INDEX.json"
S4_INDEX = BOOKS / "section4-index.json"


def main():
    base = json.loads(INDEX.read_text(encoding="utf-8"))
    techniques = list(base["techniques"])

    if S4_INDEX.exists():
        s4 = json.loads(S4_INDEX.read_text(encoding="utf-8"))
        techniques.extend(s4["techniques"])

    # Deduplicate: the section-4 pass and the manual-recovery pass can both
    # claim the same technique. Keep the first entry for each (section, page).
    seen_pages = set()
    deduped = []
    for t in techniques:
        key = (t["section"], t.get("pdf_page"))
        if key in seen_pages:
            continue
        seen_pages.add(key)
        deduped.append(t)
    techniques = deduped

    techniques.sort(key=lambda t: (t["section"], t.get("pdf_page", 0)))
    for i, t in enumerate(techniques):
        t["n"] = i + 1

    out = {
        "source": "Tecnicas participativas para la educacion popular, Tomo I. "
        "2da edicion, CIDE Santiago de Chile, 1989. 279 pp.",
        "section_offsets": base.get("section_offsets", {}),
        "techniques": techniques,
        "count": len(techniques),
        "chars_covered": sum(t.get("chars", 0) for t in techniques),
    }
    INDEX.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"index: {len(techniques)} techniques, {out['chars_covered']} chars")

    from collections import Counter
    print("per section:", dict(Counter(t["section"] for t in techniques)))


if __name__ == "__main__":
    main()
