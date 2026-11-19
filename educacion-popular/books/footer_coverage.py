#!/usr/bin/env python3
"""Report footer detection per page and whether page order matches book order."""
import re
from pathlib import Path

TXT_DIR = Path("/Users/brettgershon/.openclaw/workspace/projects/educacion-popular/books/ocr-tomo1-txt")

FOOTER_RE = re.compile(
    r"(Animaci[oó]n|An[aá]lisis(?:\s+General)?|Abstracci[oó]n|Comunicaci[oó]n|"
    r"Organizaci[oó]n\s+y\s+Plan\w+)\s+(\d+\.\d+)\s*$"
)

rows = []
for p in sorted(TXT_DIR.glob("p-*.txt")):
    n = int(p.stem.split("-")[1])
    text = p.read_text(encoding="utf-8", errors="replace")
    lines = [ln.strip() for ln in text.split("\n")]
    code = None
    cat = None
    for line in reversed(lines[-8:]):
        m = FOOTER_RE.search(line)
        if m:
            code = m.group(2)
            cat = m.group(1)
            break
    rows.append((n, code, cat, len(text)))

found = [r for r in rows if r[1]]
print(f"pages={len(rows)} with_footer={len(found)} missing={len(rows)-len(found)}")
print()
for n, code, cat, ln in rows:
    print(f"p-{n:02d}  {code or '(none)':>7}  {cat or '':<24} chars={ln}")
