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

def extract_full_text(pdf_path, txt_path):
    """Extract full text from PDF using pdftotext."""
    try:
        subprocess.run(['pdftotext', str(pdf_path), str(txt_path)], check=True, timeout=30)
        return True
    except Exception as e:
        print(f"Failed to extract full text: {e}")
        return False

def run_extract_toc_on_txt(txt_path, out_json_path):
    """Run our extract_toc.py script on the given text file and output JSON."""
    # We'll modify the script to take arguments, but for simplicity, we'll temporarily replace the TXT and OUT variables.
    # Instead, let's create a copy of extract_toc.py that uses the given paths.
    script_path = BOOKS / "extract_toc.py"
    if not script_path.exists():
        print(f"extract_toc.py not found at {script_path}")
        return False
    # Read the original script
    with open(script_path, 'r') as f:
        script_content = f.read()
    # Replace the hardcoded TXT and OUT paths with our variables.
    # We'll do a simple replacement: note that the script defines:
    # TXT = BOOKS / "tomo1-full.txt"
    # OUT = Path("/Users/brettgershon/.openclaw/workspace/projects/educacion-popular/notes/TOMO1-TOC.json")
    # We'll replace these lines.
    # We'll also change the BOOKS definition? Actually, the script uses BOOKS for TXT only.
    # Let's replace the TXT line and the OUT line.
    lines = script_content.split('\\n')
    new_lines = []
    for line in lines:
        if line.strip().startswith('TXT ='):
            new_lines.append(f'TXT = Path("{txt_path}")')
        elif line.strip().startswith('OUT ='):
            new_lines.append(f'OUT = Path("{out_json_path}")')
        else:
            new_lines.append(line)
    new_script = '\\n'.join(new_lines)
    # Write a temporary script
    temp_script = BOOKS / "extract_toc_temp.py"
    with open(temp_script, 'w') as f:
        f.write(new_script)
    # Run it
    try:
        result = subprocess.run([sys.executable, str(temp_script)], capture_output=True, text=True, timeout=10)
        if result.returncode != 0:
            print(f"extract_toc_temp.py failed: {result.stderr}")
            return False
        # Optionally, print the stdout
        print(result.stdout)
        return True
    except Exception as e:
        print(f"Error running extract_toc_temp.py: {e}")
        return False
    finally:
        # Clean up temp script
        if temp_script.exists():
            temp_script.unlink()

def main():
    # Define log files and output PDFs
    logs = [
        (LOGS_DIR / "openclaw-web-fetch-47da2a690ab0d5d7.log", BOOKS / "tomo1-7ed.pdf"),
        (LOGS_DIR / "openclaw-web-fetch-9bcffddb2c5086e7.log", BOOKS / "tomo1-8ed.pdf"),
    ]
    
    results = {}
    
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
        pages = info.get('Pages', 'unknown')
        title = info.get('Title', 'unknown')
        producer = info.get('Producer', 'unknown')
        print(f"  Pages: {pages}")
        print(f"  Title: {title}")
        print(f"  Producer: {producer}")
        # Check text layer
        text_layer = has_text_layer(pdf_path)
        print(f"  Text layer: {'YES' if text_layer else 'NO'}")
        results[pdf_path.name] = {
            'pages': pages,
            'title': title,
            'producer': producer,
            'text_layer': text_layer,
        }
        if text_layer:
            # Extract full text
            txt_path = pdf_path.with_suffix('.txt')
            if extract_full_text(pdf_path, txt_path):
                print(f"  Full text extracted to {txt_path.name}")
                # Run TOC extraction
                toc_json_path = BOOKS.parent / "notes" / f"TOMO1-{pdf_path.stem.upper()}-TOC.json"
                if run_extract_toc_on_txt(txt_path, toc_json_path):
                    print(f"  TOC extracted to {toc_json_path.name}")
                    results[pdf_path.name]['toc_json'] = str(toc_json_path)
                else:
                    print(f"  Failed to extract TOC from {txt_path.name}")
            else:
                print(f"  Failed to extract full text from {pdf_path.name}")
        print()
    
    # Print summary
    print("=== SUMMARY ===")
    for name, res in results.items():
        print(f"{name}:")
        print(f"  Pages: {res['pages']}")
        print(f"  Title: {res['title']}")
        print(f"  Producer: {res['producer']}")
        print(f"  Text layer: {res['text_layer']}")
        if 'toc_json' in res:
            print(f"  TOC JSON: {res['toc_json']}")
        print()

if __name__ == '__main__':
    main()