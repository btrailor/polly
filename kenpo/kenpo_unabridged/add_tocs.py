#!/usr/bin/env python3
"""Add TOC bookmarks to 11 Kenpo PDFs based on OCR text and technique JSON."""

import json
import os
import re
import fitz
from pathlib import Path

BASE = Path("/Users/brettgershon/.openclaw/workspace/projects/kenpo/kenpo_unabridged")

# Belt → file mapping
BELTS = [
    ("01-Yellow-Belt-Self-Defense-Techniques.pdf", "01-yellow-techniques.json"),
    ("02-Orange-Belt-Self-Defense-Techniques.pdf", "02-orange-techniques.json"),
    ("03-Purple-Belt-Self-Defense-Techniques.pdf", "03-purple-techniques.json"),
    ("04-Blue-Belt-Self-Defense-Techniques.pdf", "04-blue-techniques.json"),
    ("05-Green-Belt-Self-Defense-Techniques.pdf", "05-green-techniques.json"),
    ("06-3rd-Degree-Brown-Belt-Self-Defense-Techniques-2-1.pdf", "06-3rd-brown-techniques.json"),
    ("07-2nd-Degree-Brown-Belt-Self-Defense-Techniques.pdf", "07-2nd-brown-techniques.json"),
    ("08-1st-Degree-Brown-Belt-Self-Defense-Techniques.pdf", "08-1st-brown-techniques.json"),
    ("09-1st-Degree-Black-Belt-Self-Defense-Techniques-Study-Manual.pdf", "09-1st-black-techniques.json"),
    ("10-2nd-Degree-Black-Belt-Self-Defense-Techniques-Study-Manual.pdf", "10-2nd-black-techniques.json"),
    ("11-3rd-Degree-Black-Belt-Self-Defense-Techniques-Study-Manual.pdf", "11-3rd-black-techniques.json"),
]


def load_ocr_pages(ocr_dir: Path) -> dict[int, str]:
    """Load all OCR page text files. Returns {page_number: text}."""
    pages = {}
    if not ocr_dir.exists():
        return pages
    for f in ocr_dir.iterdir():
        m = re.match(r"page(\d+)\.txt", f.name)
        if m:
            page_num = int(m.group(1))
            try:
                pages[page_num] = f.read_text(encoding="utf-8", errors="replace")
            except Exception as e:
                pages[page_num] = ""
    return pages


def normalize(s: str) -> str:
    """Normalize text for fuzzy matching: uppercase, collapse whitespace, remove non-alnum."""
    return re.sub(r"[^A-Z0-9]", "", s.upper())


def find_technique_page(tech_name: str, pages: dict[int, str], start_after: int = 1) -> int | None:
    """
    Find the page where a technique name appears as a heading.
    
    Strategy:
    1. Look for the technique name in ALL CAPS near the top of the page (first 5 lines)
    2. Look for the technique name followed by " - " (the heading pattern like "DELAYED SWORD - defense against...")
    3. Fall back to fuzzy matching on distinctive words
    
    Returns the 1-based page number, or None if not found.
    """
    tech_upper = tech_name.upper().strip()
    tech_norm = normalize(tech_name)
    
    # Get distinctive words from the technique name (skip very short words)
    words = [w for w in tech_upper.split() if len(w) >= 3]
    
    best_page = None
    best_score = 0
    
    for page_num in sorted(pages.keys()):
        if page_num <= start_after:
            continue
        
        text = pages[page_num]
        lines = text.strip().split("\n")
        
        # Check first 10 lines for the technique heading
        top_lines = lines[:10]
        top_text = "\n".join(top_lines)
        top_norm = normalize(top_text)
        
        # Pattern 1: Exact technique name appears near top in ALL CAPS
        if tech_upper in top_text.upper():
            # Check if it's a heading (near top, not a footer like "YELLOW BELT DELAYED SWORD")
            # Headings typically have the name at the very start of a line
            for line in lines[:5]:
                line_stripped = line.strip()
                # Heading pattern: "DELAYED SWORD - defense against..."
                if line_stripped.upper().startswith(tech_upper) and " - " in line_stripped:
                    return page_num
                # Or just the name as the first line
                if line_stripped.upper() == tech_upper:
                    return page_num
                # Or name followed by dash
                if line_stripped.upper().startswith(tech_upper + " -"):
                    return page_num
            # If exact match in top lines but not at start, still consider it
            if best_score < 80:
                best_page = page_num
                best_score = 80
        
        # Pattern 2: Normalized exact match in top lines
        if tech_norm in top_norm and len(tech_norm) >= 6:
            if best_score < 70:
                best_page = page_num
                best_score = 70
        
        # Pattern 3: Fuzzy word matching - all distinctive words appear in top lines
        if words:
            top_upper = top_text.upper()
            matched_words = sum(1 for w in words if w in top_upper)
            ratio = matched_words / len(words)
            if ratio == 1.0 and best_score < 60:
                # All words found - but check it's not just a footer reference
                # Footers typically look like "YELLOW BELT DELAYED SWORD" at bottom
                # We already limited to top 10 lines
                best_page = page_num
                best_score = 60
            elif ratio >= 0.5 and best_score < 40:
                best_page = page_num
                best_score = 40
    
    return best_page


def find_structural_pages(pages: dict[int, str]) -> list[tuple[str, int]]:
    """Find structural pages like cover, TOC, introduction, basics, forms."""
    structural = []
    
    for page_num in sorted(pages.keys()):
        text = pages[page_num].strip()
        lines = text.split("\n")
        top_text = "\n".join(lines[:5]).upper()
        
        # Cover page (page 1)
        if page_num == 1:
            structural.append(("Cover", page_num))
            continue
        
        # Table of contents
        if "TABLE OF CONTENTS" in top_text or "CONTENTS" in lines[0].upper() if lines else False:
            structural.append(("Table of Contents", page_num))
            continue
        
        # Introduction / preface pages (pages 2-6 typically)
        if page_num <= 6 and page_num > 1:
            if any(kw in top_text for kw in ["INTRODUCTION", "PREFACE", "FOREWORD", "COPYRIGHT"]):
                structural.append((f"Introduction (Page {page_num})", page_num))
                continue
        
        # Basics section
        if "BASICS" in top_text and ("YELLOW BELT" in top_text or "ORANGE BELT" in top_text or 
                                      "PURPLE BELT" in top_text or "BLUE BELT" in top_text or
                                      "GREEN BELT" in top_text or "BROWN BELT" in top_text or
                                      "BLACK BELT" in top_text):
            if "BASICS" in (lines[0].upper() if lines else ""):
                structural.append(("Basics", page_num))
                continue
    
    return structural


def process_belt(pdf_filename: str, json_filename: str) -> dict:
    """Process a single belt PDF. Returns result dict."""
    pdf_path = BASE / pdf_filename
    json_path = BASE / json_filename
    ocr_dir = BASE / "ocr" / pdf_filename.replace(".pdf", "")
    
    result = {
        "filename": pdf_filename,
        "page_count": 0,
        "bookmarks_added": 0,
        "issues": [],
        "toc": [],
    }
    
    # Load technique names
    techniques = json.loads(json_path.read_text())
    tech_names = [t["name"] for t in techniques]
    
    # Load OCR pages
    pages = load_ocr_pages(ocr_dir)
    if not pages:
        # Try alternate dir (e.g. 01-yellow for belt 01)
        alt_dir_name = json_filename.replace("-techniques.json", "")
        alt_dir = BASE / "ocr" / alt_dir_name
        pages = load_ocr_pages(alt_dir)
    
    if not pages:
        result["issues"].append("No OCR pages found")
        return result
    
    # Open PDF to get page count
    doc = fitz.open(str(pdf_path))
    result["page_count"] = doc.page_count
    
    # Build TOC
    toc = []
    
    # Add cover page
    toc.append([1, "Cover", 1])
    
    # Find structural pages
    structural = find_structural_pages(pages)
    for title, page in structural:
        if page != 1:  # Don't duplicate cover
            toc.append([1, title, page])
    
    # Find technique pages
    last_page = 1
    found_techniques = []
    not_found = []
    
    for tech_name in tech_names:
        page = find_technique_page(tech_name, pages, start_after=last_page)
        if page is not None:
            toc.append([1, tech_name, page])
            found_techniques.append((tech_name, page))
            last_page = page  # Ensure we find techniques in order
        else:
            # Try again without the ordering constraint
            page = find_technique_page(tech_name, pages, start_after=1)
            if page is not None:
                toc.append([1, tech_name, page])
                found_techniques.append((tech_name, page))
            else:
                not_found.append(tech_name)
                result["issues"].append(f"Technique not found in OCR: {tech_name}")
    
    # Sort TOC by page number
    toc.sort(key=lambda x: x[2])
    
    # Write TOC to PDF
    doc.set_toc(toc)
    
    # Save (overwrite)
    tmp_path = str(pdf_path) + ".tmp"
    doc.save(tmp_path, garbage=4, deflate=True)
    doc.close()
    
    # Replace original
    os.replace(tmp_path, str(pdf_path))
    
    # Verify
    doc = fitz.open(str(pdf_path))
    written_toc = doc.get_toc()
    result["bookmarks_added"] = len(written_toc)
    result["page_count"] = doc.page_count
    result["toc"] = written_toc
    doc.close()
    
    return result


def generate_report(results: list[dict]) -> str:
    """Generate the TOC_REPORT.md content."""
    lines = []
    lines.append("# Kenpo PDF TOC Report")
    lines.append("")
    lines.append(f"Generated: {__import__('datetime').datetime.now().strftime('%Y-%m-%d %H:%M')}")
    lines.append("")
    lines.append("## Summary")
    lines.append("")
    lines.append("| PDF | Pages | Bookmarks | Issues |")
    lines.append("|-----|-------|-----------|--------|")
    
    total_bookmarks = 0
    total_issues = 0
    for r in results:
        issue_count = len(r["issues"])
        lines.append(f"| {r['filename']} | {r['page_count']} | {r['bookmarks_added']} | {issue_count} |")
        total_bookmarks += r["bookmarks_added"]
        total_issues += issue_count
    
    lines.append(f"| **TOTAL** | — | **{total_bookmarks}** | **{total_issues}** |")
    lines.append("")
    
    for r in results:
        lines.append(f"## {r['filename']}")
        lines.append("")
        lines.append(f"- **Pages:** {r['page_count']}")
        lines.append(f"- **Bookmarks:** {r['bookmarks_added']}")
        if r["issues"]:
            lines.append(f"- **Issues:**")
            for issue in r["issues"]:
                lines.append(f"  - {issue}")
        else:
            lines.append("- **Issues:** None")
        lines.append("")
        lines.append("### TOC Entries")
        lines.append("")
        lines.append("| # | Level | Title | Page |")
        lines.append("|---|-------|-------|------|")
        for i, entry in enumerate(r["toc"], 1):
            lines.append(f"| {i} | {entry[0]} | {entry[1]} | {entry[2]} |")
        lines.append("")
    
    return "\n".join(lines)


def main():
    results = []
    
    for pdf_file, json_file in BELTS:
        print(f"\n{'='*60}")
        print(f"Processing: {pdf_file}")
        print(f"  JSON: {json_file}")
        
        result = process_belt(pdf_file, json_file)
        results.append(result)
        
        print(f"  Pages: {result['page_count']}")
        print(f"  Bookmarks added: {result['bookmarks_added']}")
        if result["issues"]:
            print(f"  Issues ({len(result['issues'])}):")
            for issue in result["issues"]:
                print(f"    - {issue}")
        else:
            print("  No issues")
        
        # Print TOC
        print(f"  TOC:")
        for entry in result["toc"]:
            print(f"    [{entry[0]}] {entry[1]} → page {entry[2]}")
    
    # Generate report
    report = generate_report(results)
    report_path = BASE / "TOC_REPORT.md"
    report_path.write_text(report)
    print(f"\n{'='*60}")
    print(f"Report written to: {report_path}")
    print(f"Total bookmarks across all PDFs: {sum(r['bookmarks_added'] for r in results)}")


if __name__ == "__main__":
    main()