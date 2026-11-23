# Book Lookup Harness

A Python 3 tool to determine if a digitized copy of a physical book exists online to avoid unnecessary scanning/OCR.

## How it Works
The script queries multiple catalogs and full-text archives, applying similarity thresholds to titles and authors to avoid false positives. It specifically probes the Internet Archive (IA) to distinguish between openly downloadable OCR text, borrowable items, and metadata-only records.

## Endpoints used
- **OpenLibrary**: Primary catalog; links to IA scans.
- **OpenLibrary Search-Inside**: Full-text search across the IA corpus (highest value).
- **Internet Archive (IA)**: Direct probing of `_djvu.txt` and metadata.
- **Project Gutenberg / Gutendex**: Public domain texts.
- **Standard Ebooks**: Curated public domain classics.
- **OpenAlex**: Open-access scholarly monographs.
- **ERIC**: Education-specific literature.
- **Semantic Scholar (Bulk)**: OA PDFs for papers and monographs.

## Verdict Taxonomy
- `open_fulltext`: OCR text downloadable now OR a public-domain text/EPUB URL.
- `borrowable`: IA lending item; requires a free account and 1-hour loan.
- `printdisabled`: IA lending item with print disabled (similar to borrowable).
- `oa_pdf`: Open-access PDF found via OpenAlex or Semantic Scholar.
- `metadata_only`: A record exists, but no accessible scan was found.
- `not_found`: No record found in any source.

## Usage
### Running a lookup
```bash
python3 /Users/brettgershon/.openclaw/workspace/main/projects/corpus-sources/book-lookup.py --input books.json --out ./results
```
- **Input**: A JSON list of objects: `{"title": "...", "author": "...", "year": 2000}`.
- **Output**: `results.json` (detailed) and `report.md` (summary table).

### Running validation tests
```bash
python3 /Users/brettgershon/.openclaw/workspace/main/projects/corpus-sources/book-lookup.py --check
```

## Known Blocked Sources
The following sources are intentionally skipped as they block this node via Cloudflare, CAPTCHAs, or IP bans:
- HathiTrust, DOAB, OAPEN, Google Books, Project MUSE.
