#!/usr/bin/env python3
"""Build Kenpo Student Handbook PDF using PyMuPDF directly for HTML rendering."""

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
    html_content = markdown.markdown(content, extensions=['tables', 'fenced_code', 'toc'])
    
    # Wrap in a full HTML document with CSS
    full_html = f'''<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
@page {{ size: letter; margin: 0.75in; }}
body {{
    font-family: Georgia, "Times New Roman", serif;
    font-size: 10pt;
    line-height: 1.4;
    color: #1a1a1a;
    max-width: 100%;
}}
h1 {{
    font-size: 22pt;
    color: #003366;
    border-bottom: 2px solid #003366;
    padding-bottom: 6px;
    margin-top: 30px;
    page-break-before: always;
}}
h1:first-of-type {{
    page-break-before: avoid;
}}
#table-of-contents + ul h1,
#table-of-contents + ul h2,
#table-of-contents + ul h3 {{
    page-break-before: avoid;
}}
.toc h1, .toc h2, .toc h3 {{
    page-break-before: avoid;
}}
h2 {{
    font-size: 16pt;
    color: #004080;
    margin-top: 24px;
    border-bottom: 1px solid #ccc;
    padding-bottom: 4px;
}}
h3 {{
    font-size: 13pt;
    color: #333;
    margin-top: 18px;
}}
h4 {{
    font-size: 11pt;
    color: #444;
    margin-top: 14px;
}}
p {{
    margin: 8px 0;
    text-align: justify;
}}
blockquote {{
    margin: 12px 20px;
    padding: 10px 15px;
    border-left: 4px solid #d4af37;
    background: #faf8f0;
    font-style: italic;
}}
table {{
    border-collapse: collapse;
    width: 100%;
    margin: 12px 0;
    font-size: 9pt;
}}
th, td {{
    border: 1px solid #ccc;
    padding: 5px 8px;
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
    margin: 8px 0;
    padding-left: 20px;
}}
li {{
    margin: 3px 0;
}}
code {{
    background: #f4f4f4;
    padding: 1px 4px;
    border-radius: 2px;
    font-family: "Courier New", monospace;
    font-size: 9pt;
}}
pre {{
    background: #f4f4f4;
    padding: 10px;
    border-radius: 4px;
    overflow-x: auto;
    font-size: 8pt;
}}
hr {{
    border: none;
    border-top: 1px solid #ddd;
    margin: 15px 0;
}}
.belt-header {{
    background: #f5f5f5;
    border: 1px solid #333;
    padding: 10px;
    margin: 15px 0;
    border-radius: 4px;
}}
.checkbox {{
    display: inline-block;
    width: 10px;
    height: 10px;
    border: 1px solid #333;
    margin-right: 4px;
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
    padding-left: 15px;
}}
.toc li {{
    margin: 2px 0;
}}
.cover {{
    text-align: center;
    padding-top: 100px;
    page-break-after: always;
}}
.cover h1 {{
    font-size: 32pt;
    color: #1a1a1a;
    border: none;
    page-break-before: avoid;
}}
.cover .subtitle {{
    font-size: 16pt;
    font-style: italic;
    color: #555;
    margin: 20px 0;
}}
.cover .quote {{
    font-size: 11pt;
    font-style: italic;
    color: #666;
    margin: 30px auto;
    max-width: 80%;
    border-left: 3px solid #d4af37;
    padding-left: 15px;
    background: #faf8f0;
    text-align: left;
}}
</style>
</head>
<body>
{html_content}
</body>
</html>'''
    
    # Write temp HTML
    temp_html = os.path.expanduser("~/.openclaw/workspace/projects/kenpo/kenpo-handbook/temp.html")
    with open(temp_html, 'w', encoding='utf-8') as f:
        f.write(full_html)
    
    print("Rendering PDF with PyMuPDF Story...")
    
    # Create PDF using PyMuPDF
    doc = fitz.open()
    
    # Set page size to letter
    page_rect = fitz.Rect(0, 0, 612, 792)  # Letter size in points
    
    # Create story from HTML
    story = fitz.Story(html=full_html, archive=".")
    
    # Add pages
    more = True
    page_num = 1
    while more:
        page = doc.new_page(width=page_rect.width, height=page_rect.height)
        more = story.place(page_rect)
        story.draw(page)
        
        # Add page number
        page.insert_text(
            (page_rect.width/2 - 10, page_rect.height - 20),
            str(page_num),
            fontsize=9,
            color=(0.4, 0.4, 0.4)
        )
        page_num += 1
        
        if page_num > 400:
            print("Warning:超过400页，终止")
            break
    
    doc.save(OUTPUT_FILE)
    doc.close()
    
    size = os.path.getsize(OUTPUT_FILE)
    print(f"PDF saved to: {OUTPUT_FILE}")
    print(f"Pages: {page_num - 1}")
    print(f"File size: {size / 1024:.1f} KB")
    print("Done!")
    
    # Clean up temp file
    os.remove(temp_html)

if __name__ == "__main__":
    build_pdf()
