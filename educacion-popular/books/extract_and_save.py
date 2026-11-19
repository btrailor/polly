#!/usr/bin/env python3
import sys

def extract_pdf_from_log(log_path, out_path):
    with open(log_path, 'rb') as f:
        data = f.read()
    
    # Find the separator
    marker = b'---'
    idx = data.find(marker)
    if idx == -1:
        print("ERROR: Marker '---' not found in log file")
        return False
    
    # PDF starts after marker and newline
    pdf_start = idx + len(marker) + 1
    pdf_data = data[pdf_start:]
    
    # Verify it's a PDF
    if not pdf_data.startswith(b'%PDF-'):
        print("WARNING: Extracted data doesn't start with %PDF-")
        # Try to find PDF start
        pdf_start2 = pdf_data.find(b'%PDF-')
        if pdf_start2 != -1:
            pdf_data = pdf_data[pdf_start2:]
        else:
            print("ERROR: Could not find PDF start")
            return False
    
    with open(out_path, 'wb') as f:
        f.write(pdf_data)
    
    print(f"SUCCESS: Wrote {len(pdf_data)} bytes to {out_path}")
    return True

if __name__ == '__main__':
    log_file = '/Users/brettgershon/.openclaw/tmp/openclaw-web-fetch-47da2a690ab0d5d7.log'
    pdf_file = '/Users/brettgershon/.openclaw/workspace/projects/educacion-popular/books/tomo1-7ed.pdf'
    
    success = extract_pdf_from_log(log_file, pdf_file)
    sys.exit(0 if success else 1)