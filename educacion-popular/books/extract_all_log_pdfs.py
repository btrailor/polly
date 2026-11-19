#!/usr/bin/env python3
"""Extract every PDF captured in OpenClaw's web-fetch logs.

The web-fetch tool stores binary responses in ~/.openclaw/tmp/
openclaw-web-fetch-*.log with the payload after a separator. This scans those
logs, pulls out the PDF payloads, validates them, and reports which ones are
text-layer copies of the book.

Output: books/candidates/<name>.pdf for each valid PDF, plus a summary.
"""
import glob
import hashlib
import os
import re
import subprocess
from pathlib import Path

LOGS = glob.glob(os.path.expanduser("~/.openclaw/tmp/openclaw-web-fetch-*.log"))
OUTDIR = Path("/Users/brettgershon/.openclaw/workspace/projects/educacion-popular/books/candidates")
OUTDIR.mkdir(parents=True, exist_ok=True)


def extract_pdfs(data):
    """Yield every %PDF- ... %%EOF chunk in the bytes."""
    out = []
    pos = 0
    while True:
        start = data.find(b"%PDF-", pos)
        if start == -1:
            break
        end = data.find(b"%%EOF", start)
        if end == -1:
            end = len(data)
        else:
            end += 5
        chunk = data[start:end]
        if len(chunk) > 10000:
            out.append(chunk)
        pos = max(start + 5, end)
    return out


def page_count(path):
    try:
        r = subprocess.run(["pdfinfo", str(path)], capture_output=True, text=True, timeout=60)
        m = re.search(r"Pages:\s+(\d+)", r.stdout)
        return int(m.group(1)) if m else None
    except Exception:
        return None


def text_chars(path, pages=10):
    try:
        r = subprocess.run(
            ["pdftotext", "-f", "1", "-l", str(pages), str(path), "-"],
            capture_output=True, text=True, timeout=120,
        )
        return len(r.stdout.strip())
    except Exception:
        return -1


def main():
    seen_hashes = {}
    candidates = []

    for log in LOGS:
        try:
            data = Path(log).read_bytes()
        except Exception:
            continue
        for chunk in extract_pdfs(data):
            h = hashlib.sha256(chunk).hexdigest()[:16]
            if h in seen_hashes:
                continue
            seen_hashes[h] = log

            tmp = OUTDIR / f"cand-{h}.pdf"
            tmp.write_bytes(chunk)
            pages = page_count(tmp)
            if pages is None or pages < 3:
                tmp.unlink(missing_ok=True)
                continue
            tc = text_chars(tmp)
            candidates.append({"hash": h, "path": str(tmp), "pages": pages,
                               "text_chars_first10": tc, "log": log})
            print(f"{h}  pages={pages:>4}  text_chars(first10)={tc:>7}  {Path(log).name}")

    print(f"\n{len(candidates)} candidate PDFs with >=3 pages")
    print("\nText-layer candidates (searchable - the interesting ones):")
    for c in sorted(candidates, key=lambda x: -x["text_chars_first10"]):
        if c["text_chars_first10"] > 100:
            print(f"  {c['path']}  pages={c['pages']}  text_chars={c['text_chars_first10']}")


if __name__ == "__main__":
    main()
