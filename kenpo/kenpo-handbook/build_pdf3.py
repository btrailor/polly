#!/usr/bin/env python3
"""Build Kenpo Student Handbook PDF using PyMuPDF directly with page-by-page rendering."""

import os
import fitz  # PyMuPDF

INPUT_FILE = os.path.expanduser("~/.openclaw/workspace/projects/kenpo/kenpo-handbook/complete_handbook.md")
OUTPUT_FILE = os.path.expanduser("~/.openclaw/workspace/projects/kenpo/kenpo-handbook/Student_Handbook.pdf")

def build_pdf():
    print("=== Building Kenpo Student Handbook PDF ===")
    
    with open(INPUT_FILE, 'r', encoding='utf-8') as f:
        content = f.read()
    
    print(f"Content length: {len(content)} chars")
    
    # Convert markdown to HTML
    import markdown
    md = markdown.Markdown(extensions=['tables', 'fenced_code', 'toc'])
    html_content = md.convert(content)
    
    # Wrap in a full HTML document with CSS
    full_html = f'''<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
body {{
    font-family: Georgia, "Times New Roman", serif;
    font-size: 10pt;
    line-height: 1.35;
    color: #1a1a1a;
    max-width: 100%;
    margin: 0;
    padding: 0;
}}
h1 {{
    font-size: 20pt;
    color: #003366;
    border-bottom: 2px solid #003366;
    padding-bottom: 4px;
    margin-top: 24px;
    page-break-before: always;
}}
h1:first-of-type {{
    page-break-before: avoid;
}}
h2 {{
    font-size: 15pt;
    color: #004080;
    margin-top: 20px;
    border-bottom: 1px solid #ccc;
    padding-bottom: 3px;
}}
h3 {{
    font-size: 12pt;
    color: #333;
    margin-top: 16px;
}}
h4 {{
    font-size: 10.5pt;
    color: #444;
    margin-top: 12px;
}}
p {{
    margin: 6px 0;
    text-align: left;
}}
blockquote {{
    margin: 10px 16px;
    padding: 8px 12px;
    border-left: 3px solid #d4af37;
    background: #faf8f0;
    font-style: italic;
}}
table {{
    border-collapse: collapse;
    width: 100%;
    margin: 10px 0;
    font-size: 8.5pt;
}}
th, td {{
    border: 1px solid #bbb;
    padding: 4px 6px;
    text-align: left;
}}
th {{
    background: #f0f0f0;
    font-weight: bold;
    color: #003366;
}}
tr:nth-child(even) {{
    background: #fafafa;
}}
ul, ol {{
    margin: 6px 0;
    padding-left: 18px;
}}
li {{
    margin: 2px 0;
}}
code {{
    background: #f4f4f4;
    padding: 1px 3px;
    font-family: "Courier New", monospace;
    font-size: 8.5pt;
}}
pre {{
    background: #f4f4f4;
    padding: 8px;
    border-radius: 3px;
    overflow-x: auto;
    font-size: 7.5pt;
}}
hr {{
    border: none;
    border-top: 1px solid #ddd;
    margin: 12px 0;
}}
.toc {{
    page-break-after: always;
}}
.toc a {{
    text-decoration: none;
    color: #003366;
}}
.toc ul {{
    list-style: none;
    padding-left: 12px;
}}
.toc li {{
    margin: 2px 0;
}}
.cover {{
    text-align: center;
    padding-top: 80px;
}}
.cover h1 {{
    font-size: 28pt;
    color: #1a1a1a;
    border: none;
    page-break-before: avoid;
}}
</style>
</head>
<body>
{html_content}
</body>
</html>'''
    
    print("Rendering PDF...")
    
    # Use fitz.Story for rendering
    story = fitz.Story(html=full_html)
    
    # Letter size in points
    page_rect = fitz.Rect(0, 0, 612, 792)
    
    # Create document
    doc = fitz.open()
    
    page_num = 1
    while True:
        page = doc.new_page(width=page_rect.width, height=page_rect.height)
        
        # Place story on page
        result, _ = story.place(page_rect)
        
        # Draw story
        try:
            writer = fitz.TextWriter(page_rect)
            story.write(page, writer)
        except Exception as e:
            # Fallback: draw raw
            story.draw(page)
        
        # Add page number
        page.insert_text(
            (page_rect.width/2 - 8, page_rect.height - 18),
            str(page_num),
            fontsize=9,
            color=(0.4, 0.4, 0.4),
            fontname="helv"
        )
        
        page_num += 1
        
        if result < 1:
            break
        
        if page_num > 500:
            print("Warning:超过500页，终止")
            break
    
    doc.save(OUTPUT_FILE)
    doc.close()
    
    size = os.path.getsize(OUTPUT_FILE)
    print(f"PDF saved to: {OUTPUT_FILE}")
    print(f"Pages: {page_num - 1}")
    print(f"File size: {size / 1024:.1f} KB")
    print("Done!")

if __name__ == "__main__":
    build_pdf()
