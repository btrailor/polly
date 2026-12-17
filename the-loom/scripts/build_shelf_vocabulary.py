#!/usr/bin/env python3
"""
build_shelf_vocabulary.py — derive Brett's shelf vocabulary from the
_calibre_ tags.

Why
---
The catalogue's `collection` column came from the bulk import, where
the classifier guessed: 4,174 `politics`, 3,434 `academic`, 1,128
`fiction`. That is a handful of buckets for 9,196 books, and it is why
organising the library felt like a large job.

But Brett already did the work. The curated Calibre library in
`_inbox` carries 201 hand-applied tags on 276 books -- "Electronic Music
Production", "Norns", "Coyuntural Analysis", "Bushcraft", "DIY
Electronics". Those are HIS subjects, chosen deliberately.

This script turns those tags into a canonical vocabulary that can be
applied across the whole catalogue, so the shelves are his rather than
the classifier's.

Outputs
-------
  ~/Documents/EbookLibrary/shelf_vocabulary.json
      The canonical tag list with counts, the raw variants, and the
      books each tag covers.

  ~/Documents/EbookLibrary/shelf_vocabulary.md
      The same thing, readable -- for Brett to review and edit.

Usage:
    ./build_shelf_vocabulary.py            # build both files
    ./build_shelf_vocabulary.py --print    # show it, write nothing
"""

import argparse
import collections
import glob
import json
import re
import unicodedata
from pathlib import Path

HOME = Path.home()
SIDECARS = HOME / "Documents/EbookLibrary/calibre-inbox-metadata"
OUT_JSON = HOME / "Documents/EbookLibrary/shelf_vocabulary.json"
OUT_MD = HOME / "Documents/EbookLibrary/shelf_vocabulary.md"

# Brett's own typos in the Calibre tags, and spellings that mean the
# same thing. The keys are the POST-plural-strip, lowercased forms.
TYPOS = {
    "poltic": "politics",
    "chrisitian": "christian",
    "coyuntural analysi": "contextual analysis",
}


def norm(text: str) -> str:
    """Lowercase, strip accents, punctuation to spaces."""
    text = unicodedata.normalize("NFKD", text or "")
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = text.lower()
    return " ".join(re.sub(r"[^a-z0-9]+", " ", text).split())


def canon(text: str) -> str:
    """The merge key: normalised, singular, typos corrected."""
    n = norm(text)
    n = re.sub(r"ies$", "y", n)
    n = re.sub(r"s$", "", n)
    n = n.replace(" and ", " ")
    n = n.replace("non fiction", "nonfiction")
    return TYPOS.get(n, n)


def build():
    """Read the sidecars and group the tags into a canonical vocabulary."""
    if not SIDECARS.exists():
        raise SystemExit(f"no sidecar directory at {SIDECARS}")

    files = sorted(glob.glob(str(SIDECARS / "*.json")))
    if not files:
        raise SystemExit(f"no sidecar files in {SIDECARS}")

    raw_counts = collections.Counter()
    books_by_tag = collections.defaultdict(list)

    for path in files:
        rec = json.loads(Path(path).read_text(encoding="utf-8"))
        title = rec.get("title", "")
        for tag in rec.get("tags", []):
            raw_counts[tag] += 1
            books_by_tag[canon(tag)].append(title)

    groups = collections.defaultdict(list)
    for tag in raw_counts:
        groups[canon(tag)].append(tag)

    vocabulary = []
    for key, variants in groups.items():
        # The display name is the most common spelling; ties go to the
        # shorter one, so 'Politics' beats 'Poltics'.
        display = max(variants, key=lambda v: (raw_counts[v], -len(v)))
        vocabulary.append({
            "tag": display,
            "count": sum(raw_counts[v] for v in variants),
            "variants": sorted(variants),
            "books": sorted(set(books_by_tag[key])),
        })
    vocabulary.sort(key=lambda d: (-d["count"], d["tag"].lower()))

    return vocabulary, raw_counts


def write_json(vocabulary, raw_counts):
    payload = {
        "generated": __import__("datetime").datetime.now().isoformat(timespec="seconds"),
        "source": "the hand-applied tags in the curated Calibre library "
                  "(/volume2/library/_inbox)",
        "raw_tag_count": len(raw_counts),
        "canonical_tag_count": len(vocabulary),
        "tags": vocabulary,
    }
    OUT_JSON.write_text(json.dumps(payload, indent=2, ensure_ascii=False),
                        encoding="utf-8")


def write_md(vocabulary, raw_counts):
    multi = [v for v in vocabulary if v["count"] >= 2]
    single = [v for v in vocabulary if v["count"] == 1]
    lines = [
        "# Shelf vocabulary",
        "",
        "Derived from the hand-applied tags in the curated Calibre library",
        "(`/volume2/library/_inbox`) — Brett's own subjects, not the bulk",
        "import's guesses.",
        "",
        f"- **{len(multi)}** tags used by 2 or more books",
        f"- **{len(single)}** tags used by exactly one book",
        f"- **{len(raw_counts)}** raw tag strings, merged into "
        f"**{len(vocabulary)}** canonical tags",
        "",
        "## The working vocabulary",
        "",
        "| Tag | Books | Variants merged |",
        "|---|---:|---|",
    ]
    for v in multi:
        variants = ", ".join(f"`{x}`" for x in v["variants"]
                              if x != v["tag"]) or "—"
        lines.append(f"| {v['tag']} | {v['count']} | {variants} |")
    lines += [
        "",
        "## Single-book tags",
        "",
        "These are real but too narrow to be shelves. They are listed so",
        "nothing is lost; a shelf can be created later if a second book",
        "arrives under the same tag.",
        "",
        ", ".join(f"`{v['tag']}`" for v in single),
        "",
    ]
    OUT_MD.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--print", dest="show", action="store_true",
                    help="show the vocabulary without writing the files")
    args = ap.parse_args()

    vocabulary, raw_counts = build()
    multi = [v for v in vocabulary if v["count"] >= 2]

    print(f"  {len(raw_counts)} raw tags -> {len(vocabulary)} canonical")
    print(f"  {len(multi)} used by 2+ books, "
          f"{len(vocabulary)-len(multi)} used by exactly one")
    print()
    for v in multi:
        extra = (f"  (merged: {', '.join(x for x in v['variants'] if x != v['tag'])})"
                 if len(v["variants"]) > 1 else "")
        print(f"    {v['count']:>3}  {v['tag']}{extra}")

    if not args.show:
        write_json(vocabulary, raw_counts)
        write_md(vocabulary, raw_counts)
        print()
        print(f"  written: {OUT_JSON}")
        print(f"  written: {OUT_MD}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
