#!/usr/bin/env python3
"""Re-map existing technique outputs onto corrected titles.

Correcting a technique's title changes its slug, which orphans the files
already written for it. This renames every artefact for a technique to the
slug its corrected title produces, so no translation work is lost.

Handles, for each technique:
  pages/<book>/<old>.es.txt          -> <new>.es.txt
  pages/<book>/<old>.segments.json   -> <new>.segments.json
  output/<book>/<old>.en.json        -> <new>.en.json
  output/<book>/<old>.en.md          -> <new>.en.md
  notes/<book>/<old>.qa.md           -> <new>.qa.md
  notes/<book>/<old>.glossary-diff.md-> <new>.glossary-diff.md
  inbox/<old>.raw.txt                -> <new>.raw.txt

Matching is by the technique's NUMBER prefix, which does not change when a
title is corrected, so old and new files are paired unambiguously.

Output: prints what was renamed.
"""
import json
import re
import unicodedata
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
BOOK = "tecnicas-participativas"
INDEX = PROJECT / "notes" / "TOMO1-INDEX.json"

SUFFIXES = [
    ("pages", ".es.txt"),
    ("pages", ".segments.json"),
    ("output", ".en.json"),
    ("output", ".en.md"),
    ("notes", ".qa.md"),
    ("notes", ".glossary-diff.md"),
]


def slugify(text, maxlen=48):
    up = unicodedata.normalize("NFD", text.lower())
    ascii_text = up.encode("ascii", "ignore").decode()
    s = re.sub(r"[^a-z0-9]+", "-", ascii_text).strip("-")
    return s[:maxlen].strip("-")


def main():
    index = json.loads(INDEX.read_text(encoding="utf-8"))
    renamed = 0

    for t in index["techniques"]:
        n = t["n"]
        prefix = f"{n:03d}-"
        target_slug = slugify(t["title_es"])

        for folder, suffix in SUFFIXES:
            d = PROJECT / folder / BOOK
            if not d.exists():
                continue
            # Any file for this technique number that is not already correct.
            for f in d.glob(f"{prefix}*{suffix}"):
                want = f"{prefix}{target_slug}{suffix}"
                if f.name == want:
                    continue
                target = d / want
                if target.exists():
                    f.unlink()  # stale copy; the corrected one wins
                    print(f"  dropped stale {folder}/{f.name}")
                    continue
                f.rename(target)
                renamed += 1
                print(f"  {folder}: {f.name} -> {target.name}")

        # The intake copy follows the same slug.
        inbox = PROJECT / "inbox"
        if inbox.exists():
            for f in inbox.glob(f"{prefix}*.raw.txt"):
                want = f"{prefix}{target_slug}.raw.txt"
                if f.name == want:
                    continue
                target = inbox / want
                if target.exists():
                    f.unlink()
                    continue
                f.rename(target)
                renamed += 1
                print(f"  inbox: {f.name} -> {target.name}")

    print(f"\n{renamed} files renamed")


if __name__ == "__main__":
    main()
