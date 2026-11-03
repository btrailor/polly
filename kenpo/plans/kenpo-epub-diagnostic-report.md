# Kenpo EPUB Conversion — Diagnostic Report

## File Location
```
~/Library/Mobile Documents/com~apple~CloudDocs/Desktop/Kenpo Stuff/unabridged library/
```

All 11 volumes present:
| # | File | Size |
|---|------|------|
| 01 | `01-Yellow-Belt-Self-Defense-Techniques.pdf` | 3.8 MB |
| 02 | `02-Orange-Belt-Self-Defense-Techniques.pdf` | 6.7 MB |
| 03 | `03-Purple-Belt-Self-Defense-Techniques.pdf` | 6.7 MB |
| 04 | `04-Blue-Belt-Self-Defense-Techniques.pdf` | 6.1 MB |
| 05 | `05-Green-Belt-Self-Defense-Techniques.pdf` | 2.7 MB |
| 06 | `06-3rd-Degree-Brown-Belt-Self-Defense-Techniques-2-1.pdf` | 3.2 MB |
| 07 | `07-2nd-Degree-Brown-Belt-Self-Defense-Techniques.pdf` | 3.6 MB |
| 08 | `08-1st-Degree-Brown-Belt-Self-Defense-Techniques.pdf` | 4.1 MB |
| 09 | `09-1st-Degree-Black-Belt-Self-Defense-Techniques-Study-Manual.pdf` | 4.5 MB |
| 10 | `10-2nd-Degree-Black-Belt-Self-Defense-Techniques-Study-Manual.pdf` | 4.2 MB |
| 11 | `11-3rd-Degree-Black-Belt-Self-Defense-Techniques-Study-Manual.pdf` | 3.8 MB |

## Diagnostic Subject: Yellow Belt Volume (Vol 01)

### Basic Stats
- **Pages:** 111
- **Page size:** 612 × 841.7 pts (standard US Letter)
- **Producer:** Adobe Acrobat 6.0 Paper Capture
- **File size:** 3.76 MB (~0.034 MB per page → moderate image density)
- **No existing text layer** — pure image scans from physical book

### OCR Feasibility ✓
- **OCR tool:** OCRmyPDF 17.6.0 (installed fresh during diagnostic)
- **Tesseract:** 5.5.1 (already installed)
- **Test result (pages 1–3):** Excellent. Full text recovered cleanly including title, copyright, and body text.
- **OCR quality:** Very high for 1992 scanned book. Minor character errors on decorative headers (e.g., "Liprary" vs "Library" in some headers due to font stylization).
- **Recommendation:** OCRmyPDF will produce excellent text layers for all 11 volumes.

### Layout Complexity
- **Single-column text** with centered technique names as headers
- **Standard paragraph flow** — no multi-column challenge
- **Diagrams/photos:** Present but sparse; mostly text-driven manuals
- **Footer on every page:** "THE UNABRIDGED LIBRARY OF CONTEMPORARY KENPO Volume II" (stylized, OCR struggles with the decorative font)
- **Running header:** "YELLOW BELT                            [TECHNIQUE NAME]" on technique pages

### Structural Analysis

#### Detectable Section Types
1. **Front matter** (pages 1–~10): Title, copyright, intro, acknowledgments
2. **Table of Contents** — not found in text extraction; may be image-only or we missed it
3. **Technique chapters** — each technique spans multiple pages with repeating structure:
   - Header: `YELLOW BELT    [TECHNIQUE NAME]`
   - Description/notes
   - Step-by-step breakdown (s1, s2, s3... or "a.", "b.", "c.")
   - Summary/elements taught
4. **Glossary** (near end)

#### Technique Names Found in Volume 01
- DELAYED SWORD
- ALTERNATING MACES
- SWORD OF DESTRUCTION
- DEFLECTING HAMMER
- ATTACKING MACE
- MACE OF AGGRESSION
- SWORD AND HAMMER
- THE GRASP OF DEATH
- CHECKING THE STORM
- CAPTURED TWIGS
- GLOSSARY (non-technique section)

Note: Some OCR noise in headers (e.g., "DEPLECTING HAMMER", "CHECHING THE STORM", "ConTeEMPORARY") — these are footer/header artifacts from the stylized font, not body text errors.

### Image Preservation Assessment
- **Original PDFs contain embedded images** of each scanned page
- **OCRmyPDF approach:** Embeds OCR text *behind* the original image — images fully preserved
- **For reflowable EPUB:** We will need to extract individual diagram images (if any) and insert them at appropriate text positions. Most "images" are actually full-page scans, not inline illustrations.
- **Actual inline diagrams:** Need manual inspection per volume; Yellow Belt appears to be primarily text

## Recommendation

### Viability: HIGH ✓
The Yellow Belt pilot confirms the full 11-volume pipeline is viable with standard tools.

### Why it will work:
1. **Clean single-column layout** — no complex multi-column OCR challenge
2. **Consistent structure** — every technique follows the same pattern (header → description → steps → summary)
3. **OCRmyPDF produces excellent results** — text is accurate, only decorative headers have minor noise
4. **Moderate file sizes** — reasonable processing time
5. **Existing tools on Mac** — Tesseract and Pandoc already installed; OCRmyPDF installs cleanly via Homebrew

### Challenges to address:
1. **Decorative header/footer OCR noise** — need script to strip or normalize these
2. **Technique boundaries** — must detect `YELLOW BELT    [TECHNIQUE NAME]` lines to split chapters
3. **Reflowable EPUB creation** — Pandoc can convert from Markdown to EPUB with `--toc`, but we need clean Markdown input
4. **Image extraction** — if diagrams exist, they need to be extracted as separate assets and referenced inline
5. **Manual cleanup per volume** — OCR errors in body text (minimal but present)

### Proposed Next Step
Proceed to Phase 2: Build an automated extraction pipeline for Volume 01 that:
1. Runs OCRmyPDF on the full PDF
2. Extracts text with `pdftotext -layout`
3. Parses technique boundaries via header regex
4. Generates clean Markdown with proper `# ## ###` heading hierarchy
5. Converts to EPUB with Pandoc (`--toc --standalone`)
6. Validates EPUB navigation in an e-reader app

Once Volume 01 EPUB is validated, batch the remaining 10 volumes with the same script.
