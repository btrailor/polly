"""Update the manifest's `words` field to match the text on disk.

The OCR pass and the re-extract pass write text files without updating
the manifest's word counts, so the manifest understated the corpus by
hundreds of millions of words. The index builder does not use this field,
but the collections mapper and the web UI do, and a manifest that
disagrees with the disk is a trap for the next person reading it.
"""

import json
import os
import sys
from pathlib import Path

text_dir = Path(sys.argv[1])
manifest = text_dir / "_manifest.jsonl"

rows = []
for line in manifest.read_text(encoding="utf-8").splitlines():
    line = line.strip()
    if not line:
        continue
    try:
        rows.append(json.loads(line))
    except ValueError:
        continue

changed = 0
for r in rows:
    bid = r.get("book_id")
    if not bid:
        continue
    p = text_dir / f"{bid}.txt"
    if not p.exists():
        continue
    try:
        actual = len(p.read_text(encoding="utf-8", errors="replace").split())
    except OSError:
        continue
    if r.get("words") != actual:
        r["words"] = actual
        changed += 1

with manifest.open("w", encoding="utf-8") as fh:
    for r in rows:
        fh.write(json.dumps(r, ensure_ascii=False) + "\n")

total = sum(r.get("words", 0) for r in rows)
print(f"  updated {changed} of {len(rows)} records")
print(f"  corpus total: {total:,} words")
