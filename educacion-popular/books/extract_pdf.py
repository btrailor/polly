#!/usr/bin/env python3
import sys

def extract_pdf(log_path, out_path):
    with open(log_path, 'rb') as f:
        data = f.read()
    
    # Look for the separator: "---" followed by newline
    marker = b'---\n'
    idx = data.find(marker)
    if idx == -1:
        # Try without newline?
        marker2 = b'---'
        idx = data.find(marker2)
        if idx == -1:
            print("ERROR: Could not find separator '---'")
            return False
        # Assume newline after marker
        pdf_start = idx + len(marker2) + 1
    else:
        pdf_start = idx + len(marker)
    
    pdf_data = data[pdf_start:]
    
    # Quick sanity check
    if not pdf_data.startswith(b'%PDF-'):
        print("WARNING: Data doesn't start with %PDF-, searching...")
        pdf_start2 = pdf_data.find(b'%PDF-')
        if pdf_start2 == -1:
            print("ERROR: No PDF header found in extracted data")
            return False
        pdf_data = pdf_data[pdf_start2:]
    
    with open(out_path, 'wb') as f:
        f.write(pdf_data)
    
    print(f"SUCCESS: Extracted {len(pdf_data)} bytes to {out_path}")
    return True

if __name__ == '__main__':
    LOG_FILE = '/Users/brettgershon/.openclaw/tmp/openclaw-web-fetch-47da2a690ab0d5d7.log'
    PDF_OUT = '/Users/brettgershon/.openclaw/workspace/projects/educacion-popular/books/tomo1-7ed.pdf'
    
    success = extract_pdf(LOG_FILE, PDF_OUT)
    sys.exit(0 if success else 1)