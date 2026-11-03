#!/usr/bin/env python3
"""Build Kenpo Student Handbook PDF using markdown_pdf and PyMuPDF."""

import os
import markdown_pdf
from markdown_pdf import MarkdownPdf, Section

INPUT_FILE = os.path.expanduser("~/.openclaw/workspace/projects/kenpo/kenpo-handbook/complete_handbook.md")
OUTPUT_FILE = os.path.expanduser("~/.openclaw/workspace/projects/kenpo/kenpo-handbook/Student_Handbook.pdf")

def build_pdf():
    print("=== Building Kenpo Student Handbook PDF ===")
    print(f"Reading from: {INPUT_FILE}")
    
    with open(INPUT_FILE, 'r', encoding='utf-8') as f:
        content = f.read()
    
    print(f"Content length: {len(content)} chars")
    print("Creating PDF...")
    
    pdf = MarkdownPdf(toc_level=3)
    
    # Add CSS for styling
    pdf.add_section(Section(content, toc=False))
    
    pdf.save(OUTPUT_FILE)
    
    print(f"PDF saved to: {OUTPUT_FILE}")
    size = os.path.getsize(OUTPUT_FILE)
    print(f"File size: {size / 1024:.1f} KB")
    print("Done!")

if __name__ == "__main__":
    build_pdf()
