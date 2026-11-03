#!/usr/bin/env python3
"""Renumber technique bookmarks in all 11 Kenpo PDFs.

- Skip "Cover" and "Introduction" structural entries (no numbering)
- Fix OCR typo: "IWISTED TWIG" → "TWISTED TWIG" (belt 02)
- Prefix technique entries with zero-padded sequence: 01-, 02-, etc.
- Numbering resets per PDF
- Write updated TOC back via PyMuPDF, then verify by re-reading
"""

import os
import re
import fitz  # PyMuPDF
from pathlib import Path
from datetime import datetime

BASE = Path("/Users/brettgershon/.openclaw/workspace/projects/kenpo/kenpo_unabridged")

PDFS = [
    "01-Yellow-Belt-Self-Defense-Techniques.pdf",
    "02-Orange-Belt-Self-Defense-Techniques.pdf",
    "03-Purple-Belt-Self-Defense-Techniques.pdf",
    "04-Blue-Belt-Self-Defense-Techniques.pdf",
    "05-Green-Belt-Self-Defense-Techniques.pdf",
    "06-3rd-Degree-Brown-Belt-Self-Defense-Techniques-2-1.pdf",
    "07-2nd-Degree-Brown-Belt-Self-Defense-Techniques.pdf",
    "08-1st-Degree-Brown-Belt-Self-Defense-Techniques.pdf",
    "09-1st-Degree-Black-Belt-Self-Defense-Techniques-Study-Manual.pdf",
    "10-2nd-Degree-Black-Belt-Self-Defense-Techniques-Study-Manual.pdf",
    "11-3rd-Degree-Black-Belt-Self-Defense-Techniques-Study-Manual.pdf",
]

# Titles that are structural, not techniques — skip numbering
STRUCTURAL_KEYWORDS = ["cover", "introduction"]


def is_structural(title: str) -> bool:
    """Return True if the bookmark title is a structural entry (Cover, Introduction)."""
    lower = title.strip().lower()
    return any(lower.startswith(kw) for kw in STRUCTURAL_KEYWORDS)


def strip_existing_prefix(title: str) -> str:
    """Strip an existing zero-padded number prefix like '01-' from a title."""
    return re.sub(r'^\d{2}-', '', title.strip())


def fix_typo(title: str) -> str:
    """Fix known OCR typos in bookmark titles."""
    if title.strip() == "IWISTED TWIG":
        return "TWISTED TWIG"
    return title


def renumber_toc(toc: list) -> list:
    """Transform a TOC list: fix typos, add zero-padded numbering to technique entries.

    Each TOC entry is [level, title, page].
    Structural entries (Cover, Introduction) are left as-is.
    Technique entries get prefixed with NN- (zero-padded 2-digit sequence).
    """
    new_toc = []
    tech_counter = 0

    for entry in toc:
        level, title, page = entry[0], entry[1], entry[2]
        title = fix_typo(title)

        if is_structural(title):
            new_toc.append([level, title, page])
        else:
            # Strip any existing number prefix so re-running is idempotent
            title = strip_existing_prefix(title)
            tech_counter += 1
            numbered_title = f"{tech_counter:02d}-{title}"
            new_toc.append([level, numbered_title, page])

    return new_toc


def process_pdf(pdf_path: Path) -> dict:
    """Process a single PDF: read TOC, renumber, write back, verify.

    Returns a result dict with filename, page_count, bookmark_count, and the verified TOC.
    """
    result = {
        "filename": pdf_path.name,
        "page_count": 0,
        "bookmark_count": 0,
        "technique_count": 0,
        "toc": [],
    }

    doc = fitz.open(str(pdf_path))
    result["page_count"] = doc.page_count

    current_toc = doc.get_toc()
    if not current_toc:
        result["issues"] = ["No existing TOC found"]
        doc.close()
        return result

    # Transform the TOC
    new_toc = renumber_toc(current_toc)

    # Write the updated TOC
    doc.set_toc(new_toc)

    # Save to temp file, then replace original
    tmp_path = str(pdf_path) + ".tmp"
    doc.save(tmp_path, garbage=4, deflate=True)
    doc.close()
    os.replace(tmp_path, str(pdf_path))

    # Verify by reopening
    doc = fitz.open(str(pdf_path))
    verified_toc = doc.get_toc()
    result["bookmark_count"] = len(verified_toc)
    result["technique_count"] = sum(1 for e in verified_toc if not is_structural(e[1]))
    result["toc"] = verified_toc
    result["page_count"] = doc.page_count
    doc.close()

    return result


def generate_report(results: list[dict]) -> str:
    """Generate the TOC_REPORT.md content with numbered bookmark titles."""
    lines = []
    lines.append("# Kenpo PDF TOC Report")
    lines.append("")
    lines.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    lines.append("")
    lines.append("## Summary")
    lines.append("")
    lines.append("| PDF | Pages | Bookmarks | Techniques | Issues |")
    lines.append("|-----|-------|-----------|------------|--------|")

    total_bookmarks = 0
    total_techniques = 0
    for r in results:
        issue_count = len(r.get("issues", []))
        lines.append(
            f"| {r['filename']} | {r['page_count']} | {r['bookmark_count']} | {r['technique_count']} | {issue_count} |"
        )
        total_bookmarks += r["bookmark_count"]
        total_techniques += r["technique_count"]

    lines.append(f"| **TOTAL** | — | **{total_bookmarks}** | **{total_techniques}** | **0** |")
    lines.append("")

    for r in results:
        lines.append(f"## {r['filename']}")
        lines.append("")
        lines.append(f"- **Pages:** {r['page_count']}")
        lines.append(f"- **Bookmarks:** {r['bookmark_count']}")
        lines.append(f"- **Techniques:** {r['technique_count']}")
        if r.get("issues"):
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

    for pdf_filename in PDFS:
        pdf_path = BASE / pdf_filename
        print(f"\n{'='*60}")
        print(f"Processing: {pdf_filename}")

        if not pdf_path.exists():
            print(f"  ERROR: File not found")
            results.append({
                "filename": pdf_filename,
                "page_count": 0,
                "bookmark_count": 0,
                "technique_count": 0,
                "toc": [],
                "issues": ["File not found"],
            })
            continue

        result = process_pdf(pdf_path)
        results.append(result)

        print(f"  Pages: {result['page_count']}")
        print(f"  Bookmarks: {result['bookmark_count']}")
        print(f"  Techniques: {result['technique_count']}")

        if result.get("issues"):
            for issue in result["issues"]:
                print(f"  ISSUE: {issue}")
        else:
            # Print the TOC
            for entry in result["toc"]:
                print(f"    [{entry[0]}] {entry[1]} → page {entry[2]}")

    # Generate and write report
    report = generate_report(results)
    report_path = BASE / "TOC_REPORT.md"
    report_path.write_text(report)

    print(f"\n{'='*60}")
    print(f"Report written to: {report_path}")
    print(f"Total bookmarks: {sum(r['bookmark_count'] for r in results)}")
    print(f"Total techniques: {sum(r['technique_count'] for r in results)}")


if __name__ == "__main__":
    main()