#!/usr/bin/env python3
"""
harvest_metadata.py — extract ebook metadata on the NAS, where the files live.

Run ON THE NAS (the files are local there; reading 4,091 EPUBs and 5,635 PDFs
over SMB from the Mac is far slower than reading them on the NAS).

Emits one JSON object per book on stdout:
    {"path": "...", "title": "...", "author": "...", "isbn": "...",
     "pubdate": "...", "has_cover": 0|1}

Only EPUB metadata is parsed (cheap, from the OPF inside the zip). PDF
metadata is deliberately skipped: the title/author are taken from the
filename instead, which is more accurate for this collection, and the
extracted *text* (which the indexer produces) is what matters for search.

Usage (on NAS):
    python3 harvest_metadata.py /volume2/library/Books > /tmp/loose_meta.json
"""

import json
import os
import re
import sys
import zipfile

EBOOK_EXTS = (".epub", ".pdf", ".mobi", ".azw3")
FORMAT_PRIORITY = {".epub": 0, ".pdf": 1, ".azw3": 2, ".mobi": 3}


def norm(text: str) -> str:
    text = re.sub(r"\s*[\(\[]\s*(z-?library|libgen|uploaded|ocr)[^\)\]]*[\)\]]?", " ", text or "")
    text = text.replace("_", " ").replace("+", " ")
    text = "".join(c for c in text if not c.isascii() or not c.isalpha() or True)
    return " ".join(re.sub(r"[^\w ]", " ", text.lower()).split())


def epub_meta(path: str) -> dict:
    out = {"title": "", "author": "", "isbn": "", "pubdate": "", "has_cover": 0}
    try:
        with zipfile.ZipFile(path) as z:
            names = z.namelist()
            opf = next((n for n in names if n.lower().endswith(".opf")), None)
            if opf:
                raw = z.read(opf).decode("utf-8", "replace")
                t = re.search(r"<dc:title[^>]*>(.*?)</dc:title>", raw, re.S | re.I)
                if t:
                    out["title"] = re.sub(r"\s+", " ", t.group(1)).strip()[:400]
                a = re.search(r"<dc:creator[^>]*>(.*?)</dc:creator>", raw, re.S | re.I)
                if a:
                    out["author"] = re.sub(r"\s+", " ", a.group(1)).strip()[:200]
                d = re.search(r"<dc:date[^>]*>(.*?)</dc:date>", raw, re.S | re.I)
                if d:
                    out["pubdate"] = d.group(1).strip()[:40]
                i = re.search(
                    r'<dc:identifier[^>]*scheme="ISBN"[^>]*>(.*?)</dc:identifier>',
                    raw, re.S | re.I,
                )
                if i:
                    out["isbn"] = i.group(1).strip()[:20]
            out["has_cover"] = 1 if any(
                n.lower().endswith((".jpg", ".jpeg", ".png")) for n in names
            ) else 0
    except Exception:
        pass
    return out


def main() -> int:
    root = sys.argv[1] if len(sys.argv) > 1 else "/volume2/library/Books"
    groups: dict[str, list[str]] = {}
    for dp, _dirs, files in os.walk(root):
        for name in files:
            if name.lower().endswith(EBOOK_EXTS):
                stem = os.path.splitext(name)[0]
                groups.setdefault(norm(stem), []).append(os.path.join(dp, name))

    for key, group in groups.items():
        group.sort(key=lambda p: (FORMAT_PRIORITY.get(os.path.splitext(p)[1].lower(), 9), len(p), p))
        chosen = group[0]
        meta = {"title": "", "author": "", "isbn": "", "pubdate": "", "has_cover": 0}
        if chosen.lower().endswith(".epub"):
            meta = epub_meta(chosen)
        meta["path"] = chosen
        meta["duplicates"] = len(group) - 1
        try:
            meta["size"] = os.path.getsize(chosen)
        except OSError:
            meta["size"] = 0
        sys.stdout.write(json.dumps(meta, ensure_ascii=False) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
