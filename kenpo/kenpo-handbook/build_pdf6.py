#!/usr/bin/env python3
"""Build Kenpo Student Handbook PDF using PyMuPDF."""

import os
import fitz

INPUT_FILE = os.path.expanduser("~/.openclaw/workspace/projects/kenpo/kenpo-handbook/complete_handbook.md")
OUTPUT_FILE = os.path.expanduser("~/.openclaw/workspace/projects/kenpo/kenpo-handbook/Student_Handbook.pdf")

def build_pdf():
    print("=== Building Kenpo Student Handbook PDF ===")
    
    with open(INPUT_FILE, 'r', encoding='utf-8') as f:
        content = f.read()
    
    print(f"Content length: {len(content)} chars")
    
    import markdown
    md = markdown.Markdown(extensions=['tables', 'fenced_code', 'toc'])
    html_content = md.convert(content)
    
    css_style = """
body {
    font-family: Georgia, "Times New Roman", serif;
    font-size: 10pt;
    line-height: 1.3;
    color: #1a1a1a;
}
h1 {
    font-size: 20pt;
    color: #003366;
    border-bottom: 2px solid #003366;
    padding-bottom: 4px;
    margin-top: 20px;
}
h1:first-of-type {
    page-break-before: avoid;
}
h2 {
    font-size: 15pt;
    color: #004080;
    margin-top: 16px;
    border-bottom: 1px solid #ccc;
    padding-bottom: 3px;
}
h3 {
    font-size: 12pt;
    color: #333;
    margin-top: 14px;
}
h4 {
    font-size: 10.5pt;
    color: #444;
    margin-top: 10px;
}
p {
    margin: 5px 0;
    text-align: left;
}
blockquote {
    margin: 8px 14px;
    padding: 6px 10px;
    border-left: 3px solid #d4af37;
    background: #faf8f0;
    font-style: italic;
}
table {
    border-collapse: collapse;
    width: 100%;
    margin: 8px 0;
    font-size: 8.5pt;
}
th, td {
    border: 1px solid #bbb;
    padding: 3px 5px;
    text-align: left;
}
th {
    background: #f0f0f0;
    font-weight: bold;
    color: #003366;
}
tr:nth-child(even) {
    background: #fafafa;
}
ul, ol {
    margin: 5px 0;
    padding-left: 16px;
}
li {
    margin: 2px 0;
}
code {
    background: #f4f4f4;
    padding: 1px 3px;
    font-family: "Courier New", monospace;
    font-size: 8.5pt;
}
pre {
    background: #f4f4f4;
    padding: 6px;
    font-size: 7.5pt;
    overflow-x: auto;
}
hr {
    border: none;
    border-top: 1px solid #ddd;
    margin: 10px 0;
}
"""
    
    full_html = '<!DOCTYPE html><html><head><meta charset="utf-8"><style>' + css_style + '</style></head><body>' + html_content + '</body></html>'
    
    print("Rendering PDF with PyMuPDF Story...")
    
    page_rect = fitz.Rect(0, 0, 612, 792)
    
    temp_pdf = os.path.expanduser("~/.openclaw/workspace/projects/kenpo/kenpo-handbook/temp_output.pdf")
    writer = fitz.DocumentWriter(temp_pdf)
    
    def rectfn(rect_num, filled):
        return page_rect, page_rect, fitz.Matrix(1, 0, 0, 1, 0, 0)
    
    def contentfn(rect_num):
        return full_html
    
    story = fitz.Story(contentfn(0))
    story.write_stabilized(writer, contentfn, rectfn)
    writer.close()
    
    # Add page numbers
    doc = fitz.open(temp_pdf)
    for i in range(doc.page_count):
        page = doc[i]
        page.insert_text(
            (page_rect.width/2 - 8, page_rect.height - 18),
            str(i + 1),
            fontsize=9,
            color=(0.4, 0.4, 0.4),
            fontname="helv"
        )
    
    doc.save(OUTPUT_FILE)
    doc.close()
    
    # Clean up temp
    os.remove(temp_pdf)
    
    size = os.path.getsize(OUTPUT_FILE)
    print(f"PDF saved to: {OUTPUT_FILE}")
    
    doc = fitz.open(OUTPUT_FILE)
    print(f"Pages: {doc.page_count}")
    doc.close()
    
    print(f"File size: {size / 1024:.1f} KB")
    print("Done!")

if __name__ == "__main__":
    build_pdf()
