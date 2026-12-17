#!/usr/bin/env python3
"""OCR the books the NAS extractor could not read.

The NAS extractor has no OCR toolchain, so image-only PDFs (scans with no
text layer) came back empty. This Mac has tesseract and ocrmypdf, so the
failed books are streamed down from the NAS, OCR'd here, and the resulting
text is written into the local extracted-text cache.

It works from the `failed_books.json` list the NAS extractor writes, and
it is safe to re-run: a book whose text already exists locally is skipped.

Usage:
    ocr_failed_books.py --manifest <local _manifest.jsonl>
                         --text <local text dir>
                         [--failed <failed_books.json on the NAS>]
                         [--limit N] [--dry-run]
"""

import argparse
import concurrent.futures
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

from nas import ssh_target as _nas_ssh_target
NAS = _nas_ssh_target()
NAS_FAILED = "/volume2/library/index/failed_books.json"
OCR_TIMEOUT = 900  # seconds per book; big scans can take a while
MIN_WORDS = 500  # below this a "recovered" book is not worth keeping


def ssh_run(cmd: str, timeout: int = 120) -> str:
    return subprocess.run(
        ["ssh", "-o", "ConnectTimeout=10", "-o", "BatchMode=yes", NAS, cmd],
        capture_output=True, text=True, timeout=timeout,
    ).stdout


def fetch_book(remote_path: str, dest: Path) -> bool:
    """Stream one file down from the NAS over ssh.

    The file is read by a python one-liner on the NAS rather than by
    `cat`. A shell-quoted path breaks on names containing an apostrophe --
    and the "Nonfiction Ebooks Collector's Pack" is full of them, so
    `cat` silently returned nothing for those books. Sending the path as
    python source avoids all shell quoting entirely.
    """
    code = (
        "import sys\n"
        "p = %r\n"
        "sys.stdout.buffer.write(open(p,'rb').read())\n" % remote_path
    )
    proc = subprocess.run(
        ["ssh", "-o", "ConnectTimeout=10", "-o", "BatchMode=yes", NAS,
         "python3 -"],
        input=code.encode(), capture_output=True, timeout=900,
    )
    if proc.returncode != 0 or not proc.stdout:
        return False
    dest.write_bytes(proc.stdout)
    return True


def extract_epub_local(path: str) -> str:
    """Extract text from an EPUB, unescaping the OPF manifest hrefs.

    Mirrors the fix applied to the NAS extractor: the hrefs are XML-escaped,
    so a title containing "&" appears as "&amp;" while the archive entry
    holds a literal "&", and the match fails without unescaping.
    """
    try:
        import zipfile
        import html as html_mod
        import urllib.parse
    except ImportError:
        return ""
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
            parts = []
            seen = set()
            for href in order:
                # OPF hrefs are URI-encoded, so a filename containing "!"
                # arrives as "%21". The zip entry holds the literal "!", so
                # the href must be percent-decoded before it can be matched.
                # (Every chapter of the "Nonfiction Ebooks Collector's Pack"
                # EPUBs used %21 in its filename, which made all of them
                # extract as a single cover page.)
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
                        raw = z.read(found).decode("utf-8", "replace")
                        raw = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", raw, flags=re.S | re.I)
                        raw = re.sub(r"<[^>]+>", " ", raw)
                        parts.append(html_mod.unescape(raw))
                        break
    except Exception:
        return ""
    return "\n".join(parts)


def extract_mobi(src: Path, work: Path) -> str:
    """Extract text from a MOBI.

    The `mobi` package converts MOBI -> EPUB and returns the path to the
    converted file; the text is then read out of that EPUB. Neither the NAS
    nor this Mac had a MOBI toolchain before, which is why every one of the
    137 MOBIs failed extraction.
    """
    try:
        import mobi
        import zipfile
        import html as html_mod
    except ImportError:
        return ""
    try:
        _text, converted = mobi.extract(str(src))
    except Exception:
        return ""
    if not converted or not os.path.exists(converted):
        return ""

    def _html_to_text(raw: str) -> str:
        raw = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", raw, flags=re.S | re.I)
        raw = re.sub(r"<[^>]+>", " ", raw)
        return html_mod.unescape(raw)

    # The converter writes EITHER a .epub (a zip) or a single .html file,
    # depending on the source book. Assuming EPUB made every MOBI that
    # converted to HTML fail with a BadZipFile.
    if converted.lower().endswith((".epub", ".zip")):
        try:
            with zipfile.ZipFile(converted) as z:
                parts = []
                for name in z.namelist():
                    if name.lower().endswith((".xhtml", ".html", ".htm")):
                        parts.append(_html_to_text(
                            z.read(name).decode("utf-8", "replace")))
            return "\n".join(parts)
        except Exception:
            return ""
    try:
        raw = open(converted, encoding="utf-8", errors="replace").read()
        return _html_to_text(raw)
    except OSError:
        return ""


def repair_pdf(src: Path, work: Path) -> Path | None:
    """Try to rebuild a structurally broken PDF.

    Some books in the library are truncated or have a damaged cross-
    reference table, so poppler and ocrmypdf both refuse them. Ghostscript
    rebuilds the document from whatever page content survives, which
    recovers the readable pages. A book that was merely missing its text
    layer was not truncated, so this is only a fallback.
    """
    if not shutil.which("gs"):
        return None
    out = work / (src.stem + ".repaired.pdf")
    cmd = ["gs", "-o", str(out), "-sDEVICE=pdfwrite",
           "-dPDFSETTINGS=/prepress", "-dBATCH", "-dNOPAUSE", str(src)]
    try:
        subprocess.run(cmd, capture_output=True, timeout=600, check=False)
    except (subprocess.TimeoutExpired, OSError):
        return None
    if out.exists() and out.stat().st_size > 1024:
        return out
    return None


def ocr_pdf(src: Path, work: Path, jobs: int = 1, skip_text: bool = True,
            force: bool = False) -> str:
    """OCR a PDF and return the extracted plain text.

    `skip_text` leaves pages that already have a text layer alone, which is
    right for a scan that is mostly images. A *repaired* PDF is the
    opposite: Ghostscript invents a text layer from the page content, so
    skipping text would return almost nothing. Repaired files therefore
    pass skip_text=False.
    """
    out_pdf = work / (src.stem + ".ocr.pdf")
    sidecar = work / (src.stem + ".txt")
    cmd = [
        "ocrmypdf", "--sidecar", str(sidecar), "-q",
        "--output-type", "pdf", "--optimize", "0",
        "--tesseract-timeout", "300",
    ]
    if skip_text:
        cmd.append("--skip-text")
    if force:
        # OCR the pages even though the PDF already has a text layer. A
        # Ghostscript-repaired file always has one (invented from the page
        # content), and without --force-ocr ocrmypdf aborts with
        # "page already has text" and produces "[OCR skipped on page(s)...]".
        cmd.append("--force-ocr")
    if jobs and jobs > 1:
        cmd += ["-j", str(jobs)]
    cmd += [str(src), str(out_pdf)]
    try:
        subprocess.run(cmd, capture_output=True, timeout=OCR_TIMEOUT, check=False)
    except subprocess.TimeoutExpired:
        return ""
    if sidecar.exists():
        try:
            text = sidecar.read_text(encoding="utf-8", errors="replace")
        except OSError:
            return ""
        # ocrmypdf writes "[OCR skipped on page(s) 1-22]" instead of text
        # when it declines to process a page. That marker is a failure, not
        # an extraction.
        if text.strip() and "[OCR skipped" not in text:
            return text
    return ""


LOCK_DIR = Path("/tmp/ebook-ocr.lock")


def acquire_lock():
    """Take an exclusive lock so two OCR runs cannot collide.

    The automation can fire while a manual run is still going, and both
    would write the same text files. macOS has no flock(1), so use an
    atomic mkdir lock with a stale check.
    """
    try:
        LOCK_DIR.mkdir(parents=True, exist_ok=False)
        return True
    except FileExistsError:
        pass
    try:
        age = time.time() - LOCK_DIR.stat().st_mtime
    except OSError:
        age = 0
    if age < 7200:
        return False
    # Older than 2 hours: the holder died. Take it over.
    shutil.rmtree(LOCK_DIR, ignore_errors=True)
    try:
        LOCK_DIR.mkdir(parents=True, exist_ok=False)
        return True
    except FileExistsError:
        return False


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--text", required=True)
    ap.add_argument("--failed", default=NAS_FAILED)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--workers", type=int, default=6,
                    help="books processed concurrently (transfer is I/O bound, OCR is CPU bound)")
    ap.add_argument("--ocr-jobs", type=int, default=2,
                    help="CPU cores per ocrmypdf invocation")
    args = ap.parse_args()

    if not args.dry_run and not acquire_lock():
        print("another OCR run is already active; exiting")
        return 0

    text_dir = Path(args.text)
    text_dir.mkdir(parents=True, exist_ok=True)

    raw = ssh_run(f"cat {args.failed}", timeout=180)
    try:
        failed = json.loads(raw)
    except ValueError:
        print("could not read the failed-book list from the NAS", file=sys.stderr)
        return 1
    print(f"failed books on the NAS: {len(failed)}")

    # book_id -> manifest entry, so a recovered book can be recorded.
    entries = {}
    with open(args.manifest, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except ValueError:
                continue
            entries[rec["book_id"]] = rec

    work = Path(tempfile.mkdtemp(prefix="ocrbooks."))
    added = failed_now = 0
    try:
        # PDFs first: they are the bulk of the failures and OCR is the only
        # way to read them.
        targets = [f for f in failed if f["path"].lower().endswith((".pdf", ".mobi", ".epub"))]
        if args.limit:
            targets = targets[: args.limit]
        if args.dry_run:
            for i, f in enumerate(targets, 1):
                print(f"  [{i}/{len(targets)}] would OCR {f['path'].split('/')[-1][:60]}")
            return 0

        manifest_lock = threading.Lock()
        counter = {"n": 0, "added": 0}

        def process_one(f):
            remote = f["path"]
            bid = f["bid"]
            out_path = text_dir / f"{bid}.txt"
            if out_path.exists() and out_path.stat().st_size > 0:
                return None
            src = work / (bid + Path(remote).suffix)
            if not fetch_book(remote, src):
                return ("transfer failed", remote)
            text = ""
            suffix = src.suffix.lower()
            if suffix == ".pdf":
                text = ocr_pdf(src, work, args.ocr_jobs)
                if not text.strip():
                    # A truncated or damaged PDF fails both ocrmypdf and
                    # pdftotext. Ghostscript can rebuild the document from
                    # the page content that survived.
                    repaired = repair_pdf(src, work)
                    if repaired is not None:
                        # pdftotext first: Ghostscript usually recovers a
                        # usable text layer, which is faster and cleaner
                        # than re-OCRing every page.
                        try:
                            out = subprocess.run(["pdftotext", str(repaired), "-"],
                                                 capture_output=True, timeout=300)
                            text = out.stdout.decode("utf-8", "replace")
                        except (subprocess.TimeoutExpired, OSError):
                            text = ""
                        if not text.strip():
                            # No usable text layer after all: OCR it. The
                            # repaired file has the thin text layer
                            # Ghostscript invented, so OCR has to be FORCED
                            # -- ocrmypdf otherwise refuses with
                            # "page already has text". The result is
                            # "[OCR skipped on page(s) 1-22]" and no text
                            # at all.
                            text = ocr_pdf(repaired, work, args.ocr_jobs,
                                           skip_text=False, force=True)
            elif suffix in (".mobi", ".azw3"):
                text = extract_mobi(src, work)
            if not text.strip() and suffix == ".pdf":
                # Fall back to pdftotext; some PDFs failed OCR but have a
                # partial text layer.
                try:
                    out = subprocess.run(["pdftotext", str(src), "-"],
                                         capture_output=True, timeout=300)
                    text = out.stdout.decode("utf-8", "replace")
                except (subprocess.TimeoutExpired, OSError):
                    text = ""
            if not text.strip() and suffix == ".epub":
                # EPUB: the spine hrefs must be unescaped before they can be
                # matched against the archive's entry names.
                text = extract_epub_local(str(src))
            # A near-empty result is worse than no result: it gets written,
            # counted as recovered, and then skipped forever on every later
            # run while containing nothing useful. Require real content.
            if len(text.split()) < MIN_WORDS:
                if text.strip() and suffix == ".pdf":
                    # Too thin to keep, but the book is not unreadable: try
                    # the repair path once more before giving up.
                    repaired = repair_pdf(src, work)
                    if repaired is not None:
                        try:
                            out = subprocess.run(["pdftotext", str(repaired), "-"],
                                                 capture_output=True, timeout=300)
                            better = out.stdout.decode("utf-8", "replace")
                            if len(better.split()) >= MIN_WORDS:
                                text = better
                        except (subprocess.TimeoutExpired, OSError):
                            pass
                if len(text.split()) < MIN_WORDS:
                    try:
                        out_path.unlink(missing_ok=True)
                    except OSError:
                        pass
                    return ("no text", remote)
            try:
                src.unlink(missing_ok=True)
            except OSError:
                pass
            # Write atomically, so a concurrent reader -- the index build
            # reads these files while it embeds them -- never sees a
            # half-written file. A plain write_text() truncates first and
            # writes second, which would let the build index truncated
            # text.
            tmp_out = out_path.with_name(out_path.name + ".tmp")
            tmp_out.write_text(text, encoding="utf-8")
            os.replace(tmp_out, out_path)
            rec = entries.get(bid)
            with manifest_lock:
                # A book recovered here was NOT in the manifest (the NAS
                # extractor failed on it), so there is usually no `rec` to
                # update. Build the record from the NAS metadata instead of
                # skipping the append -- otherwise the text file lands on
                # disk with no manifest record and the index builder never
                # sees the book.
                if rec is None:
                    stem = Path(remote).stem.replace("_", " ").replace("+", " ")
                    title, author = stem, "Unknown"
                    if " - " in stem:
                        head, tail = stem.rsplit(" - ", 1)
                        if len(tail.split()) <= 5:
                            title, author = head.strip(), tail.strip()
                    rec = {
                        "book_id": bid,
                        "title": title[:400],
                        "author": author[:200],
                        "format": Path(remote).suffix.lower().lstrip("."),
                        "path": remote,
                    }
                    entries[bid] = rec
                rec["words"] = len(text.split())
                rec["extraction_method"] = "ocr"
                rec["ocr_date"] = time.strftime("%Y-%m-%dT%H:%M:%S")
                with open(args.manifest, "a", encoding="utf-8") as fh:
                    fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
                counter["n"] += 1
                counter["added"] += 1
                n = counter["n"]
            print(f"  [{n}/{len(targets)}] OCR'd {remote.split('/')[-1][:55]} "
                  f"({len(text.split()):,} words)", flush=True)
            return None

        # Books are processed concurrently: the transfer is I/O bound and the
        # OCR is CPU bound, so overlapping them uses the machine far better
        # than a serial loop.
        workers = max(1, args.workers)
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
            futures = {pool.submit(process_one, f): f for f in targets}
            for fut in concurrent.futures.as_completed(futures):
                try:
                    res = fut.result()
                except Exception as exc:
                    res = (f"error: {type(exc).__name__}", futures[fut]["path"])
                if res:
                    print(f"  {res[0]}: {res[1].split('/')[-1][:50]}", flush=True)
        added = counter["added"]
    finally:
        shutil.rmtree(work, ignore_errors=True)

    print(f"\nrecovered {added} books")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    finally:
        if not "--dry-run" in sys.argv:
            shutil.rmtree(LOCK_DIR, ignore_errors=True)
