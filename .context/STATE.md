# STATE — Corpus Sources (book digitization triage)

## Project
Find existing digitized copies of Brett's physical books on participatory
education and community engagement before scanning/OCR'ing them ourselves.
Fallback: a validated local scan/OCR pipeline for the books we must digitize.

**Project root:** `~/.openclaw/workspace/main/projects/corpus-sources/`
**Last updated:** 2026-11-22
**Status:** tooling being validated; awaiting Brett's book list.

## Why this exists
Brett has a stack of physical books. Some are large (hundreds of pages). Each
book scanned + OCR'd is hours of his time plus machine time. If the text
already exists online (open-access PDF, or a borrowable Internet Archive scan),
we skip the work entirely.

## Access tiers that matter
| Tier | What it means | Cost to us |
|---|---|---|
| `open_fulltext` | OCR text downloadable now (`_djvu.txt` returns 200) | free, minutes |
| `oa_pdf` | open-access PDF | free |
| `borrowable` | IA lending item; OCR exists but requires a free IA account + 1-hour loan | free after login |
| `printdisabled` | lending item, printing disabled | same as borrowable for text |
| `metadata_only` | catalog record, no scan | must digitize |
| `not_found` | nothing found | must digitize |

## Verified endpoints (probed 2026-11-22 from this node)
- OpenLibrary search — `search.json?q=` with `fields=...,ia,ebook_access`
- IA metadata — `archive.org/metadata/{identifier}` (gives `server`, `dir`, file list)
- IA OCR download — `archive.org/download/{id}/{id}_djvu.txt` (200 = open; 401/403 = lending)
- IA in-book full-text — `{server}/fulltext/inside.php?item_id=&doc=&path=&q=` (public items only)
- OL search-inside — `openlibrary.org/search/inside.json?q=` (searches ALL IA scanned books; `ia=`/`identifier=` params are ignored — filter client-side on `_id`)
- IA metadata search — `archive.org/advancedsearch.php?q=...&fl[]=...&output=json` (`sin=TXT` is invalid)
- OpenAlex — `api.openalex.org/works?filter=...type:book`
- ERIC — `api.ies.ed.gov/eric/?search=title:"..."&format=json`

## Blocked from this node (do not retry in a loop)
- HathiTrust (catalog + babel): 403 Cloudflare
- DOAB / OAPEN REST: 403 IP block
- Google Books API + books.google.com: 429 / CAPTCHA (retry at most once per run)
- Project MUSE: Cloudflare verification
- api.archivelab.org searchinside: timeout
- Standard Ebooks OPDS feed: 401 (the HTML site itself works)

## Corrections (2026-11-22)
- **Standard Ebooks is NOT blocked.** The OPDS feed is 401 but
  `standardebooks.org/ebooks?query=` returns 200 HTML. Search is FUZZY:
  "the commune" -> Bierce poetry (false positive). Direct slug lookup
  `/ebooks/<author-slug>/<title-slug>` returns 200/404 reliably.
- **Gutendex is NOT blocked.** It timed out only at a 25s client timeout;
  with 60s it returns JSON. `search=education` -> count 204, including
  Dewey's "Democracy and Education" with a plain-text URL. Public domain,
  direct text URLs, no login.
- **Google Books is 429 across every retry** (3 attempts, exponential
  backoff). It is the one notable catalog gap.
- **No scanner attached to this node; no Image Capture app.** The
  iPhone-photo path is the realistic intake route.

## Existing corpus audit (2026-11-22)
Audited all 665 PDFs under `/Volumes/documents/icloud-restore/Popular_Education/`:
- 577 (87%) have usable text layers
- 88 are image-only, but 87 of those are ESL worksheets/game printables
- Only ONE substantive file is genuinely image-only:
  `Research/Anarchism and Education/The Dilemma of Praxis.pdf` (3 pp)
- Total extractable text already in hand: ~2.95M characters

The vault note `03-Scrolls/Popular Education Theory Corpus.md` claimed "most
PDFs in this corpus are image-only scans" — that was wrong; corrected in place.

## Local digitizing capability (measured, see OCR-DECISION-NOTE.md)
- ocrmypdf 17.6.0, tesseract 5.5.2 (eng/osd/snum/spa), poppler, ImageMagick
- NO scanner attached to this node; Image Capture app absent. iPhone-photo path
  is the realistic intake route (Brett has used it).
- iPhone OCR damage (measured on 95 raw files): dropped/mangled Spanish
  diacritics, garbage glyph runs on artwork, hyphenation + mid-line breaks,
  header mangling. Needs a repair pass before translation.

## Existing assets
- `/Volumes/documents/icloud-restore/Popular_Education/` — Brett's existing
  PDF corpus (text-layer already on most files).
- `~/.openclaw/workspace/projects/educacion-popular/` — the "Técnicas
  participativas" pipeline; its `books/` holds an image-only 282pp Spanish scan
  (`tomo1-8ed-neuquen.pdf`), a text-layer copy (`tomo1-COMPLETE.pdf`), and 95
  iPhone OCR files in `inbox/`.

## Next
1. Brett sends the book list.
2. Run `book-lookup.py` -> `results.json` + `report.md`.
3. For each `not_found` / `metadata_only`, decide: digitize, or find an
   alternate edition online.
4. Digitization goes through `ocr-pipeline.sh` with the repair pass.
