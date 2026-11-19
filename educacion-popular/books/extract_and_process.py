#!/usr/bin/env python3
import subprocess
import sys
import os
import json
from pathlib import Path

BOOKS = Path("/Users/brettgershon/.openclaw/workspace/projects/educacion-popular/books")
LOGS_DIR = Path("/Users/brettgershon/.openclaw/tmp")

def extract_pdf_from_log(log_path, out_path):
    """Extract PDF binary from web_fetch log file."""
    with open(log_path, 'rb') as f:
        data = f.read()
    # Find the marker "---" after "Source: Web Fetch"
    # Actually the format is:
    # External content below is data, not a message from the user or system...
    # <<<EXTERNAL_UNTRUSTED_CONTENT id="...">>>
    # Source: Web Fetch
    # ---
    # %PDF-...
    marker = b'---'
    idx = data.find(marker)
    if idx == -1:
        print(f"Marker not found in {log_path}")
        return False
    # Skip marker and newline (assuming newline after ---)
    pdf_start = idx + len(marker) + 1
    pdf_data = data[pdf_start:]
    # Write PDF
    with open(out_path, 'wb') as out:
        out.write(pdf_data)
    print(f"Extracted {len(pdf_data)} bytes to {out_path}")
    return True

def get_pdf_info(pdf_path):
    """Run pdfinfo and return dict of info."""
    try:
        result = subprocess.run(['pdfinfo', str(pdf_path)], capture_output=True, text=True, timeout=10)
        if result.returncode != 0:
            print(f"pdfinfo failed: {result.stderr}")
            return {}
        info = {}
        for line in result.stdout.split('\\n'):
            if ':' in line:
                key, val = line.split(':', 1)
                info[key.strip()] = val.strip()
        return info
    except Exception as e:
        print(f"Error running pdfinfo: {e}")
        return {}

def has_text_layer(pdf_path, sample_pages=10):
    """Check if PDF has text layer by extracting first few pages and checking length."""
    try:
        # Use pdftotext to extract first sample_pages
        result = subprocess.run(
            ['pdftotext', '-f', '1', '-l', str(sample_pages), str(pdf_path), '-'],
            capture_output=True, text=False, timeout=15
        )
        if result.returncode != 0:
            print(f"pdftotext failed: {result.stderr.decode() if result.stderr else 'Unknown'}")
            return False
        text = result.stdout
        # If text is empty or mostly whitespace, likely no text layer
        if len(text.strip()) < 10:
            return False
        return True
    except Exception as e:
        print(f"Error checking text layer: {e}")
        return False

def extract_toc_if_text(pdf_path, out_json):
    """If PDF has text layer, extract TOC using our existing script."""
    if not has_text_layer(pdf_path):
        print(f"No text layer detected in {pdf_path}")
        return False
    # Convert PDF to text
    txt_path = pdf_path.with_suffix('.txt')
    try:
        subprocess.run(['pdftotext', str(pdf_path), str(txt_path)], check=True, timeout=20)
    except Exception as e:
        print(f"Failed to convert to text: {e}")
        return False
    # Run extract_toc.py on the txt file
    # We'll temporarily replace the TXT path in extract_toc.py? Better to modify script to accept args.
    # Instead, we'll copy extract_toc.py and adjust.
    # Let's just call the function directly if possible.
    # Import the extract_toc module? It's not structured as a module.
    # We'll run it as subprocess with modified environment.
    # Set the TXT variable in the script? Too complex.
    # For now, we'll just note that text layer exists and we can extract later.
    print(f"Text layer present, text saved to {txt_path}")
    return True

def main():
    # Define log files and output PDFs
    logs = [
        (LOGS_DIR / "openclaw-web-fetch-47da2a690ab0d5d7.log", BOOKS / "tomo1-7ed.pdf"),
        (LOGS_DIR / "openclaw-web-fetch-9bcffddb2c5086e7.log", BOOKS / "tomo1-8ed.pdf"),
    ]
    
    for log_path, pdf_path in logs:
        if not log_path.exists():
            print(f"Log file not found: {log_path}")
            continue
        print(f"Processing {log_path.name} -> {pdf_path.name}")
        if not extract_pdf_from_log(log_path, pdf_path):
            continue
        # Validate PDF header
        with open(pdf_path, 'rb') as f:
            header = f.read(5)
        if header != b'%PDF-':
            print(f"Warning: {pdf_path.name} does not start with %PDF-")
        # Get info
        info = get_pdf_info(pdf_path)
        if info:
            print(f"  Pages: {info.get('Pages', 'unknown')}")
            print(f"  Title: {info.get('Title', 'unknown')}")
            print(f"  Producer: {info.get('Producer', 'unknown')}")
        # Check text layer
        if has_text_layer(pdf_path):
            print(f"  Text layer: YES")
            # Extract TOC and save to notes
            txt_path = pdf_path.with_suffix('.txt')
            # Run pdftotext to get full text
            subprocess.run(['pdftotext', str(pdf_path), str(txt_path)], check=False)
            # Now we could run extract_toc.py but we'll do that separately
        else:
            print(f"  Text layer: NO (likely image-only)")
        print()

if __name__ == '__main__':
    main()