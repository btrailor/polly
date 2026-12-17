#!/usr/bin/env python3
"""Re-extract books whose text is too thin to be useful.

The NAS extractor had two EPUB bugs (unescaped hrefs, and URI-encoded
hrefs) that left some books with only a cover page -- a few dozen bytes
instead of hundreds of thousands. Those books are on disk and readable,
just badly extracted. This pass re-extracts them with the fixed
extractor and replaces the thin text files.

It finds candidates by scanning the local text cache for files below a
size threshold, then pulls the matching source file from the NAS and
re-extracts it locally. Books that cannot be improved are left alone.

Usage:
    reextract_thin_books.py --text <local text dir>
                            [--manifest <local _manifest.jsonl>]
                            [--min-bytes 5000] [--limit N]
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from nas import ssh_target as _nas_ssh_target
NAS = _nas_ssh_target()


def remote_sizes(paths: list[str]) -> dict[str, int]:
    """The sizes of files on the NAS, in bytes, fetched in ONE ssh call.

    A per-file ssh round trip would take minutes for a few hundred
    candidates, so the whole list is sent in a single python program.
    """
    if not paths:
        return {}
    # Built by concatenation, not %-formatting: the embedded program
    # contains its own %-placeholders and would collide.
    code = (
        "import os, sys\n"
        "paths = " + repr(paths) + "\n"
        "for p in paths:\n"
        "    try:\n"
        "        sys.stdout.write(str(p) + chr(9) + str(os.path.getsize(p)) + chr(10))\n"
        "    except OSError:\n"
        "        pass\n"
    )
    try:
        proc = subprocess.run(
            ["ssh", "-o", "ConnectTimeout=10", "-o", "BatchMode=yes", NAS,
             "python3 -"],
            input=code.encode(), capture_output=True, timeout=180)
    except (subprocess.TimeoutExpired, OSError):
        return {}
    out = {}
    for line in proc.stdout.decode("utf-8", "replace").splitlines():
        if "\t" in line:
            path, _, size = line.partition("\t")
            try:
                out[path] = int(size)
            except ValueError:
                pass
    return out


def ssh_cat(remote_path: str, dest: Path, timeout: int = 900) -> bool:
    """Fetch one file from the NAS.

    The file is read by a python one-liner on the NAS rather than by
    `cat`. A shell-quoted path breaks on names containing an apostrophe --
    and the "Nonfiction Ebooks Collector's Pack" is full of them, so
    `cat` silently returned nothing for those books and they could never
    be re-extracted. Sending the path as python source avoids all shell
    quoting entirely.
    """
    code = (
        "import sys\n"
        "p = %r\n"
        "sys.stdout.buffer.write(open(p,'rb').read())\n" % remote_path
    )
    try:
        proc = subprocess.run(
            ["ssh", "-o", "ConnectTimeout=10", "-o", "BatchMode=yes", NAS,
             "python3 -"],
            input=code.encode(), capture_output=True, timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return False
    if proc.returncode != 0 or not proc.stdout:
        return False
    dest.write_bytes(proc.stdout)
    return True


def strip_html(raw: str) -> str:
    raw = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", raw, flags=re.S | re.I)
    raw = re.sub(r"<[^>]+>", " ", raw)
    import html as html_mod
    return html_mod.unescape(raw)


def extract_epub(path: Path) -> str:
    """Extract text from an EPUB, unescaping and percent-decoding hrefs."""
    import zipfile
    import urllib.parse
    import html as html_mod
    parts = []
    try:
        with zipfile.ZipFile(path) as z:
            names = z.namelist()
            name_set = set(names)
            opf = next((n for n in names if n.lower().endswith(".opf")), None)
            order = []
            bases = [""]
            if opf:
                raw = z.read(opf).decode("utf-8", "replace")
                if "/" in opf:
                    bases.append(opf.rsplit("/", 1)[0])
                idmap = {}
                manifest = re.search(r"<manifest[^>]*>(.*?)</manifest>", raw, re.S | re.I)
                if manifest:
                    for item in re.finditer(r"<item\b[^>]*>", manifest.group(1), re.I):
                        tag = item.group(0)
                        i = re.search(r'id="([^"]+)"', tag)
                        h = re.search(r'href="([^"]+)"', tag)
                        if i and h:
                            idmap[i.group(1)] = html_mod.unescape(h.group(1))
                spine = re.search(r"<spine[^>]*>(.*?)</spine>", raw, re.S | re.I)
                if spine:
                    for ref in re.finditer(r'idref="([^"]+)"', spine.group(1), re.I):
                        href = idmap.get(ref.group(1))
                        if href:
                            order.append(href)
            if not order:
                order = [n for n in names if n.lower().endswith((".xhtml", ".html", ".htm"))]
            seen = set()
            for href in order:
                for raw_href in (href, urllib.parse.unquote(href)):
                    found = None
                    for base in bases:
                        for candidate in ((f"{base}/{raw_href}" if base else raw_href), raw_href):
                            if candidate in name_set and candidate not in seen:
                                found = candidate
                                break
                        if found:
                            break
                    if found:
                        seen.add(found)
                        parts.append(strip_html(z.read(found).decode("utf-8", "replace")))
                        break
    except Exception:
        return ""
    return "\n".join(parts)


def extract_pdf(path: Path) -> str:
    """Extract text from a PDF, falling back to OCR for image-only scans."""
    text = ""
    try:
        out = subprocess.run(["pdftotext", str(path), "-"],
                             capture_output=True, timeout=300)
        text = out.stdout.decode("utf-8", "replace")
        if len(text.split()) >= 500:
            return text
    except (subprocess.TimeoutExpired, OSError):
        pass
    # Image-only PDF: OCR it. ocrmypdf can return a "[OCR skipped on
    # page(s) N-N]" marker instead of text when it declines to process a
    # page, so that marker counts as failure.
    text = _ocr_pdf(path, force=False)
    if _has_real_text(text):
        return text
    # A truncated or damaged PDF fails both pdftotext and ocrmypdf.
    # Ghostscript can rebuild the document from the page content that
    # survived, and the rebuilt file can then be OCR'd (with --force-ocr,
    # because Ghostscript invents a thin text layer).
    repaired = _repair_pdf(path)
    if repaired is not None:
        text = _ocr_pdf(repaired, force=True)
        if not _has_real_text(text):
            try:
                out = subprocess.run(["pdftotext", str(repaired), "-"],
                                     capture_output=True, timeout=300)
                text = out.stdout.decode("utf-8", "replace")
            except (subprocess.TimeoutExpired, OSError):
                pass
    return text


def _has_real_text(text: str) -> bool:
    """True when the extraction produced actual prose.

    ocrmypdf writes "[OCR skipped on page(s) 1-22]" instead of text when
    it declines to process a page, and that marker has to be treated as a
    failure rather than as a successful extraction.
    """
    if not text or not text.strip():
        return False
    if "[OCR skipped" in text:
        return False
    return len(text.split()) >= 100


def _ocr_pdf(path: Path, force: bool) -> str:
    """OCR a PDF to a sidecar text file and return it."""
    sidecar = path.with_suffix(".ocr.txt")
    cmd = ["ocrmypdf", "--sidecar", str(sidecar), "-q",
           "--output-type", "pdf", "--optimize", "0",
           "--tesseract-timeout", "300", "-j", "2"]
    if force:
        cmd.append("--force-ocr")
    else:
        cmd.append("--skip-text")
    cmd += [str(path), str(path.with_suffix(".ocr.pdf"))]
    try:
        subprocess.run(cmd, capture_output=True, timeout=900, check=False)
    except (subprocess.TimeoutExpired, OSError):
        return ""
    if sidecar.exists():
        try:
            return sidecar.read_text(encoding="utf-8", errors="replace")
        except OSError:
            return ""
    return ""


def _repair_pdf(path: Path) -> Path | None:
    """Rebuild a structurally broken PDF with Ghostscript."""
    if not shutil.which("gs"):
        return None
    out = path.with_suffix(".repaired.pdf")
    cmd = ["gs", "-o", str(out), "-sDEVICE=pdfwrite",
           "-dPDFSETTINGS=/prepress", "-dBATCH", "-dNOPAUSE", str(path)]
    try:
        subprocess.run(cmd, capture_output=True, timeout=900, check=False)
    except (subprocess.TimeoutExpired, OSError):
        return None
    if out.exists() and out.stat().st_size > 1024:
        return out
    return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--text", required=True)
    ap.add_argument("--manifest", default="")
    ap.add_argument("--min-bytes", type=int, default=5000)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--workers", type=int, default=6)
    args = ap.parse_args()

    text_dir = Path(args.text)
    manifest_path = Path(args.manifest) if args.manifest else (text_dir / "_manifest.jsonl")

    records = {}
    if manifest_path.exists():
        for line in manifest_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except ValueError:
                continue
            records[rec.get("book_id")] = rec

    # Candidates: a text file that is too thin to be a real book.
    candidates = []
    for p in sorted(text_dir.glob("*.txt")):
        try:
            size = p.stat().st_size
        except OSError:
            continue
        if size < args.min_bytes:
            rec = records.get(p.stem, {})
            src_path = rec.get("path", "")
            if src_path:
                candidates.append((p, rec, src_path))
    print(f"thin books to re-extract: {len(candidates)}")
    if args.limit:
        candidates = candidates[: args.limit]
    if not candidates:
        print("nothing to re-extract")
        return 0
    # A book that is thin because it is genuinely a short pamphlet is not
    # worth another pass. Only re-extract a thin book if re-extracting it
    # would actually IMPROVE it: the source file has to be substantially
    # bigger than the text we have, which means the local copy is broken
    # rather than short.
    #
    # Without this, the pipeline spends ten minutes re-reading 200 short
    # pamphlets on every pass and hits the cron timeout.
    improvable = []
    sizes = remote_sizes([c[2] for c in candidates])
    for p, rec, src_path in candidates:
        try:
            local_words = len(p.read_text(encoding="utf-8", errors="replace").split())
        except OSError:
            continue
        # The source file lives on the NAS, so its size has to come from
        # there -- a local os.path.getsize would be meaningless.
        size = sizes.get(src_path, 0)
        # A source file much larger than the text we extracted means the
        # extraction lost most of the book.
        if size > 400_000 and local_words < 3000:
            improvable.append((p, rec, src_path))
    print(f"  of those, {len(improvable)} look genuinely broken rather than short")
    candidates = improvable
    if not candidates:
        print("nothing worth re-extracting")
        return 0

    lock = threading.Lock()
    counter = {"fixed": 0, "same": 0, "failed": 0}
    tmp_dir = Path("/tmp/reextract")
    tmp_dir.mkdir(parents=True, exist_ok=True)

    def work(item):
        p, rec, src_path = item
        ext = Path(src_path).suffix.lower()
        src = tmp_dir / (p.stem + ext)
        if not ssh_cat(src_path, src):
            with lock:
                counter["failed"] += 1
            return ("transfer failed", src_path)
        text = ""
        try:
            if ext == ".epub":
                text = extract_epub(src)
            elif ext == ".pdf":
                text = extract_pdf(src)
            elif ext in (".mobi", ".azw3"):
                import mobi
                _t, conv = mobi.extract(str(src))
                if conv and os.path.exists(conv):
                    if conv.lower().endswith((".epub", ".zip")):
                        import zipfile
                        with zipfile.ZipFile(conv) as z:
                            text = "\n".join(
                                strip_html(z.read(n).decode("utf-8", "replace"))
                                for n in z.namelist()
                                if n.lower().endswith((".xhtml", ".html", ".htm")))
                    else:
                        text = strip_html(open(conv, encoding="utf-8",
                                               errors="replace").read())
        except Exception:
            text = ""
        try:
            src.unlink(missing_ok=True)
        except OSError:
            pass
        # A short book is not a broken book. Some pamphlets in the Anarchist
        # Library are only 1,800 characters of real text ("To the Youth of
        # America" by Alexander Berkman is one). Accept the new text if it
        # is meaningfully richer than what was on disk, rather than
        # requiring an absolute word count.
        old_words = rec.get("words", 0)
        if len(text.split()) < 500 and len(text.split()) <= old_words:
            with lock:
                counter["failed"] += 1
            return ("still thin", src_path)
        # Write atomically. A plain write_text() truncates the file first
        # and then writes, so a concurrent reader -- the index build reads
        # these files while it embeds them -- can see a half-written file
        # and index the truncated text. Writing to a temp file in the same
        # directory and renaming it is atomic on the same filesystem, so
        # a reader sees either the old file or the new one, never a
        # partial one.
        tmp = p.with_name(p.name + ".tmp")
        tmp.write_text(text, encoding="utf-8")
        os.replace(tmp, p)
        with lock:
            counter["fixed"] += 1
            n = counter["fixed"]
        print(f"  [{n}] re-extracted {src_path.split('/')[-1][:52]} "
              f"({old_words} -> {len(text.split()):,} words)", flush=True)
        return None

    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
        for res in pool.map(work, candidates):
            if res:
                counter["same"] += 1
                print(f"  {res[0]}: {res[1].split('/')[-1][:50]}", flush=True)

    print(f"\nfixed {counter['fixed']}, could not improve {counter['failed']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
