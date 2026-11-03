# Kenpo EPUB Conversion Plan

## Objective
Convert 11 scanned PDF volumes of the Library of American Kenpo into properly structured EPUB files that are reflowable, include proper headings and chapter hierarchies, have a working table of contents (TOC), and preserve images/diagrams.

## Tools Evaluation

### OCR Quality
- **Tesseract** (`brew install tesseract`): A free open-source OCR engine; supports multiple languages and provides high-quality ASCII text output. Tesseract does not handle complex layouts well but performs decently with monochrome diagrams.
- **OCRmyPDF** (`brew install ocrmypdf`): Wrapper around Tesseract that also processes PDFs, adds the generated text layer, and optionally repairs some issues (like page margins).

### Markup Processing
- **Pandoc** (`brew install pandoc`): A versatile document converter with strong HTML handling. Will convert from Markdown/HTML to EPUB and preserve metadata.
- **Calibre** (`brew install calibre`): Offers tools for conversion, metadata management, and better visual editing of the resulting files but may require more manual setup for complex conversions.

### Image Handling
Since these are mostly text with occasional diagrams, OCRmyPDF will embed existing images naturally without additional processing.

## Workflow Plan

1. **Run Tesseract/OCRmyPDF** over all PDF volumes to generate searchable and reflowable text while embedding images.
2. **Correct OCR errors**: Manually or script-correct obvious mistakes with sed, awk, etc., especially in names/technical terms.
3. **Add Markup Using Pandoc Options**: Include custom scripts if necessary to transform PDFs into HTML/Markdown and add semantic headings/chapters.
4. **Convert to EPUB using Pandoc** with proper metadata:

    ```bash
    pandoc -S input.html -o output.epub --epub-metadata=metadata.xml --toc --smart --standalone
    ```
5. **Final Manual Corrections**: Review each EPUB on an e-reader for consistency, correct any TOC issues, and adjust as needed.

## Automation Potential

1. **Batch Process Tesseract/OCRmyPDF** using a bash loop or find command to handle all PDFs in one pass.
2. **Automated Markup with Pandoc**: Setup a single script to apply metadata and convert all HTML files at once.
3. Use **Calibre's EBook Convert GUI/Ebook-Convert CLI** for more complex transformations not easily handled by Pandoc:

    ```bash
    ebook-convert input.html output.epub --toc-title "Table of Contents" --toc-levels=2 --chapter="h1"
    ```
4. **Pilot Execution**: Begin with one volume, refine the scripts/markup process based on feedback and then apply to remaining 10 volumes.

## Expected Manual Effort

- **OCR Corrections:** ~2 hours per volume depending on OCR quality.
- **Manual Markup Adjustments:** ~2-3 hours per volume to structure headings properly and fix issues identified by Pandoc/Calibre conversion output.
- **Final Review & Corrections**: ~1 hour per volume.

**Total Estimated Effort:** Approximately 5-6 hours per volume, totaling around 55 to 66 hours for all 11 volumes.

## Suggested Execution Order

1. Pilot with `Yellow Belt` volume; make adjustments as needed.
2. If pilot successful, apply refined process to remaining volumes using automation scripts.
3. Review and confirm quality across all volumes.
4. Share/backup resulting EPUB files.
