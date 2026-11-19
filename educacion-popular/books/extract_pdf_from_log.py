#!/usr/bin/env python3
import sys

LOG_PATH = '/Users/brettgershon/.openclaw/tmp/openclaw-web-fetch-47da2a690ab0d5d7.log'
OUT_PATH = '/Users/brettgershon/.openclaw/workspace/projects/educacion-popular/books/tomo1-7ed.pdf'

with open(LOG_PATH, 'rb') as f:
    data = f.read()

# Find the marker b'---\n' after the source line.
marker = b'---'
idx = data.find(marker)
if idx == -1:
    sys.exit('Marker not found')
# Skip marker and newline
pdf_start = idx + len(marker) + 1  # assume newline after ---
pdf_data = data[pdf_start:]

# Write PDF
with open(OUT_PATH, 'wb') as out:
    out.write(pdf_data)

print(f'Written {len(pdf_data)} bytes to {OUT_PATH}')