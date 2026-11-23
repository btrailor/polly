#!/usr/bin/env python3
"""Quality gate for a book PDF: is its text layer usable, or does it need OCR?

Usage:
    python3 lcp-open-pdf.py <book.pdf> [--keep-text]

Prints a one-line verdict and exits:
    TEXT_LAYER_OK (exit 0) -> a usable text layer exists; the extracted text
                              is written next to the PDF as <name>.txt
    NEEDS_OCR     (exit 1) -> no usable text layer; the file is image-only or
                              still encrypted, so it needs OCR

This is the gate used after obtaining a book by any route (LCP reader,
downloaded PDF, or local scan) so the extraction step is uniform.
"""
import os
import subprocess
import sys

PDFINFO = "/opt/homebrew/bin/pdfinfo"
PDFTOTEXT = "/opt/homebrew/bin/pdftotext"

# Below this many characters, a text layer is not worth trusting.
MIN_CHARS = 100


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def main():
    args = [a for a in sys.argv[1:] if a != "--keep-text"]
    if len(args) < 1:
        print("Usage: python3 lcp-open-pdf.py <book.pdf> [--keep-text]")
        return 2

    pdf_path = args[0]
    if not os.path.exists(pdf_path):
        print(f"Error: file not found: {pdf_path}")
        return 2

    base = os.path.splitext(pdf_path)[0]
    txt_path = base + ".txt"

    # Page count.
    page_count = "unknown"
    info = run([PDFINFO, pdf_path])
    for line in (info.stdout or "").splitlines():
        if line.startswith("Pages:"):
            page_count = line.split(":", 1)[1].strip()
    if info.returncode != 0:
        # An encrypted or non-PDF file makes pdfinfo fail; that is itself a
        # signal, not a crash.
        err = (info.stderr or "").strip().splitlines()
        page_count = "unknown"
        if err:
            page_count = "unknown (pdfinfo: " + err[0][:60] + ")"

    # Text extraction.
    extract = run([PDFTOTEXT, pdf_path, txt_path])
    char_count = 0
    if os.path.exists(txt_path):
        with open(txt_path, "r", encoding="utf-8", errors="ignore") as fh:
            char_count = len(fh.read())

    print(f"file           : {os.path.basename(pdf_path)}")
    print(f"page count     : {page_count}")
    print(f"chars extracted: {char_count}")

    if extract.returncode != 0 and char_count == 0:
        first = (extract.stderr or "").strip().splitlines()
        if first:
            print(f"pdftotext note : {first[0][:100]}")
        print("verdict        : NEEDS_OCR")
        print("reason         : no extractable text layer (encrypted or image-only)")
        if os.path.exists(txt_path):
            os.remove(txt_path)
        return 1

    if char_count < MIN_CHARS:
        print("verdict        : NEEDS_OCR")
        print(f"reason         : text layer too thin ({char_count} < {MIN_CHARS} chars)")
        if os.path.exists(txt_path):
            os.remove(txt_path)
        return 1

    print("verdict        : TEXT_LAYER_OK")
    print(f"text output    : {txt_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
