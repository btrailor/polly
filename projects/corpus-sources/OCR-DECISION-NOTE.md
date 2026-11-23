# OCR Pipeline Decision Note

**Measured 2026-11-23 on this machine (Brett-Mac-Studio, macOS 26.6.2 arm64),
against the real file
`projects/educacion-popular/books/tomo1-8ed-neuquen.pdf` (282 pp, Spanish,
image-only, no text layer).**

> The earlier version of this note reported "3.5s / 5.0s for 10 pages" and
> extrapolated to "~10–14 minutes" for a 282-page book, with a 0.54 accuracy
> figure. Those numbers were wrong on two counts — the extrapolation did not
> follow from the timings, and the accuracy was computed against misaligned
> pages of two different editions. Everything below is re-measured.

## Measured benchmarks

Test: `ocrmypdf --force-ocr --oversample <dpi> --pages 1-10 --language spa+eng`
on pages 1–10 of the 282-page scan, then `pdftotext` to extract.

| DPI | Wall clock (10 pp) | Per page | 282-pp book | 600-pp book | Output size | Chars extracted (10 pp) |
|-----|-------------------|----------|-------------|-------------|-------------|--------------------------|
| 300 | 6 s | 0.60 s | **2.8 min** | 6.0 min | 43 MB | 16,260 |
| 200 | 5 s | 0.50 s | **2.4 min** | 5.0 min | 40 MB | 16,037 |

**A full book is a couple of minutes of machine time, not tens of minutes.**
The earlier "~3 seconds per page" constant in `ocr-pipeline.sh estimate` is
conservative by roughly an order of magnitude; it should be ~0.5–0.6 s/page.

### Accuracy (the number that actually matters)

The two PDFs are **different editions with different pagination**: page *n* of
the 8th edition (Neuquén) corresponds to page *n−1* of the 2nd edition
(COMPLETE). The earlier 0.54 figure compared misaligned pages. Re-measured on
6 correctly aligned page pairs:

| DPI | Mean Jaccard | Mean containment | Min Jaccard |
|-----|---------------|-------------------|-------------|
| 300 | 0.766 | 0.855 | 0.532 |
| 200 | 0.779 | 0.857 | 0.525 |

- **Jaccard** = |shared tokens| / |union of tokens|, after lowercasing,
  stripping diacritics, dropping tokens shorter than 3 characters.
- **Containment** = |shared tokens| / |tokens in the known-good text| — i.e.
  how much of the real text the OCR actually recovered. **~86%**, which is the
  number to quote.

**200 dpi is not worse than 300.** It is marginally *better* on both measures
and ~17% faster, because the source scan's own resolution is the limit, not
the OCR resolution. **Use 200 dpi for body text.** Reserve 300+ for small
type, tables, or handwriting.

## Recommended digitization path

**Flatbed scanner at 200 dpi → OCR.** Not the iPhone.

Hardware: no scanner is currently attached to this Mac Studio and there is no
Image Capture app in /Applications. A flatbed (or an ADF feeder for long
books) is the requirement. A phone camera at an angle will not beat 200 dpi
flatbed glass for body text.

### Why not the iPhone
Measured on Brett's 95 real iPhone-scanned files (`educacion-popular/inbox/`):
- **Diacritic loss:** Spanish accents dropped or replaced by garbage.
- **Glyph corruption:** artwork and headers produce runs like
  `exfíiCA <l las OJmfañeroí`.
- **Line breaking:** mid-word hyphenation and random wraps break paragraphs.

iPhone OCR is usable for *spotting* content, not for corpus text.

## Operational guide

```bash
cd projects/corpus-sources

# 1. Cost estimate before committing to a book
./ocr-pipeline.sh estimate <book.pdf>

# 2. OCR a PDF (200 dpi for body text)
./ocr-pipeline.sh pdf <book.pdf> <outdir> --pages 1-N --dpi 200 --lang spa+eng

# 3. OCR iPhone photos (last resort)
./ocr-pipeline.sh images <imgdir> <outdir> --lang spa+eng

# 4. Repair iPhone OCR text
./ocr-pipeline.sh txt <raw.txt> <outdir> --repair

# 5. Gate the result: usable text layer, or does it need OCR?
python3 lcp-open-pdf.py <outdir>/<book>.pdf
```

`lcp-open-pdf.py` prints `TEXT_LAYER_OK` (exit 0) or `NEEDS_OCR` (exit 1) and
is the same gate used for books obtained by any route.

## "Do not do this"

- **Do not** OCR a book you can find already digitized. Two of Brett's four
  books came free that way, including one buried in the Internet Archive's
  `micro_IA*` microfiche collection where OpenLibrary's record pointed only at
  a lending copy.
- **Do not** use the iPhone's built-in OCR for Spanish body text without the
  repair pass.
- **Do not** default to 300 dpi. At 200 dpi you get equal or better accuracy
  in less time; raise it only for small type.
- **Do not** trust the accuracy figure from a naive page-by-page comparison
  across two different editions — align the pages first or the number is
  meaningless.

## Repair pass (iPhone text)

The `txt --repair` mode applies, in order:
1. **Hyphenation:** joins `word-\nword` → `wordword`.
2. **Line wrap:** rejoins lines ending in a lowercase letter or comma.
3. **Quotes/dashes:** normalizes smart quotes and em-dashes.
4. **Garbage:** strips non-ASCII garbage runs typical of OCR over artwork.

**What it cannot do:** recover characters the OCR destroyed. Real example
from `005-canasta-revuelta.raw.txt`:

- Before: `exfíiCA <l las OJmfañeroí` — artwork glyphs, unrecoverable.
- Before: `numetii tie p.iitielpantes` — iPhone OCR read *"número de
  participantes"* as `numetii tie p.iitielpantes`.

The repair pass fixes line structure and encoding. **Misspelled words stay
misspelled.** Any text that becomes corpus material for writing must be read
by a human before use; the repair pass is a cleanup step, not a correctness
guarantee.
