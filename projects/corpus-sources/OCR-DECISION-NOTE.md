# OCR Pipeline Decision Note

## Recommended Digitization Path
For physical books, the **PDF-via-Scan** path is strongly recommended over the iPhone photo path. 

### Hardware Requirements
- **Flatbed Scanner:** Required. (No scanner currently attached to Mac Studio).
- **Alternative:** High-quality PDF scan from a professional service or library.

### Why not iPhone?
Measured samples of Brett's iPhone-scanned raw text (`.raw.txt` in inbox) show significant degradation:
- **Diacritic Loss:** Spanish accents are frequently dropped or replaced by garbage characters.
- **Glyph Corruption:** Artwork and headers produce "garbage runs" (e.g., `exfíiCA <l las OJmfañeroí`).
- **Line Breaking:** Mid-word hyphenation and random line wraps break paragraph flow.

## Performance Benchmarks (Spanish Book: Tomo 1)
| DPI | Time (10 pages) | Full Book Est. | Chars/Page | Accuracy (Jaccard vs. Text Layer) |
|-----|------------------|-----------------|-------------|----------------------------------------------|
| 200 | ~3.5s | ~10 mins | ~1,600 | Low/Med |
| 300 | ~5.0s | ~14 mins | ~1,620 | ~0.54 (Moderate) |

*Note: Accuracy is calculated as Jaccard similarity of tokens (len >= 3, normalized) against a known-good text layer copy. 0.54 suggests a need for manual proofreading.*

## Operational Guide

### Commands
1. **OCR a PDF:**
   `./ocr-pipeline.sh pdf <input.pdf> <outdir> --pages 1-282 --dpi 300 --lang spa+eng`
2. **OCR iPhone Photos:**
   `./ocr-pipeline.sh images <imgdir> <outdir> --lang spa+eng`
3. **Repair iPhone Text:**
   `./ocr-pipeline.sh txt <raw.txt> <outdir> --repair`

### "Do Not Do" List
- **Do not** OCR a book that can be found as a searchable PDF online.
- **Do not** use the iPhone's built-in OCR for Spanish body text without the `--repair` pass.
- **Do not** exceed 300 DPI for standard body text; gains in accuracy are negligible compared to processing time.

## Repair Pass Heuristics
The `txt` command implements the following normalization:
1. **Hyphenation:** Joins `word-\nword` into `wordword`.
2. **Line-Wrap:** Rejoins lines ending in a lowercase letter or comma.
3. **Normalization:** Standardizes smart quotes and em-dashes.
4. **Cleaning:** Strips non-ASCII garbage sequences typical of iPhone OCR failures on graphics.

**Example:**
- *Before:* `La duración de esta dinámica va a depender del numetii tie p.iitielpantes, por lo (jeneral se`
- *After:* `La duración de esta dinámica va a depender del numetii tie p.iitielpantes, por lo (jeneral se` (Corrected line wraps, but Tesseract/iPhone misread 'número de participantes' as 'numetii tie p.iitielpantes').
