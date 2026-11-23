# Corpus Sources — book digitization triage

**Purpose:** before scanning and OCR'ing Brett's physical books on participatory
education and community engagement, find out whether a digitized copy already
exists online. Finding an existing copy removes hours of scanning work per
book.

**Status:** tooling validated, awaiting Brett's book list.

---

## 1. The three questions this answers per book

| Question | Answer source |
|---|---|
| Does a scan of this exact book exist? | Internet Archive + OpenLibrary |
| Can I get the text without a loan? | IA OCR download (`_djvu.txt` 200 = yes) |
| If not, is there an open-access PDF? | OpenAlex / OA repositories |

## 2. Access tiers (the whole point)

| Verdict | Meaning | Cost |
|---|---|---|
| `open_fulltext` | OCR text is directly downloadable | minutes, free |
| `oa_pdf` | open-access PDF exists | minutes, free |
| `borrowable` | IA lending item — OCR exists, needs a free IA account + 1-hour loan | free after login |
| `printdisabled` | lending item, printing disabled (same for text) | free after login |
| `metadata_only` | catalog record exists, no scan anywhere | must digitize |
| `not_found` | nothing found | must digitize |

`borrowable` is the tier people miss. A book that needs a borrow is still a
book we do **not** have to scan — the Internet Archive has already done the
OCR work, and a 1-hour loan gives us the full text.

## 3. How to use it

### Step 1 — give me the list

Paste it however you like. These all parse:

```
Education for Participation - Arvonne S. Fraser (1993)
"Pedagogy of the Oppressed" by Paulo Freire
Pedagogy of the Oppressed / Paulo Freire / 1970
Children as Citizens: Education for Participation (Holden & Clough, 1998) [ISBN 9781858741842]
1. The Tyranny of Structurelessness - Jo Freeman
```

Or hand-write a list of just titles — that works too. If a line is ambiguous
the parser flags it rather than guessing wrong.

### Step 2 — I run the lookup

```bash
/usr/bin/python3 projects/corpus-sources/list-to-json.py /tmp/books.txt
/usr/bin/python3 projects/corpus-sources/book-lookup.py --input /tmp/books.json --out /tmp/book-results
```

### Step 3 — you read the report

`/tmp/book-results/report.md` — one row per book, sorted best-first, with the
exact URL to fetch. `results.json` has the machine-readable version.

## 4. What gets checked

| Source | Endpoint | What it gives |
|---|---|---|
| OpenLibrary | `search.json?q=` | catalog records, links editions to IA scans, `ebook_access` tier |
| Internet Archive | `archive.org/metadata/{id}` | server/dir for full-text calls, OCR file list + size |
| Internet Archive | `archive.org/download/{id}/{id}_djvu.txt` | full OCR text (200 = open; 401/403 = lending) |
| Internet Archive | `{server}/fulltext/inside.php?...&q=` | search inside one book, with page parity |
| OpenLibrary | `search/inside.json?q=` | full-text search across **all** IA scanned books |
| Internet Archive | `advancedsearch.php?q=...` | metadata fallback search |
| OpenAlex | `api.openalex.org/works?type:book` | scholarly monographs + OA PDF links |
| ERIC | `api.ies.ed.gov/eric/` | education literature, some full text |
| Project Gutenberg | `gutendex.com/books/?search=` | 75k+ public-domain books, plain-text URLs |
| Standard Ebooks | `standardebooks.org/ebooks?query=` | curated public-domain classics, EPUB/HTML |

`search/inside.json` is the most powerful one: it searches the full text of
millions of scanned books, so it finds editions whose catalog metadata is
missing or wrong, and it verifies that a candidate is genuinely the right book
before we trust it.

## 5. Matching is deliberately strict

A candidate only counts as a real match when:

- title similarity ≥ 0.80 (also tries the subtitle-stripped form), **and**
- author similarity ≥ 0.60 against any one of the candidate's authors — unless
  the candidate lists no author, in which case it's recorded as
  `author_unverified` rather than rejected, **and**
- year within ±2 — unless the candidate has no year, recorded as
  `year_unverified`

A wrong author is worse than a missing one: it makes us skip a book that
existed. So the parser only extracts an author when the list makes the author
slot explicit, and a missing author just means we skip author verification.

## 6. Known-blocked sources (from this machine)

Do not be surprised if these never appear in the results:

| Source | Status |
|---|---|
| HathiTrust (catalog + full-text) | 403 Cloudflare |
| DOAB / OAPEN | 403 IP block |
| Google Books API + books.google.com | 429 / CAPTCHA |
| Project MUSE | Cloudflare verification |
| `api.archivelab.org` searchinside | timeout |
| Standard Ebooks OPDS feed | 401 (but the HTML site works fine) |

**Standard Ebooks and Gutendex are NOT blocked** — I initially mis-recorded
both as failures. The Standard Ebooks OPDS feed is 401 but the site is live
and searchable; Gutendex "timed out" only at an impatient 25s and returns 204
hits for "education" with a 60s timeout. Both are public domain with direct
download URLs.

Standard Ebooks search is *fuzzy* and returns false positives ("the commune"
→ Bierce poetry), so every hit still has to clear the title threshold. Its
direct slug lookup (`/ebooks/<author>/<title>`) is reliable but needs a
guessed slug.

Google Books is the notable gap — it is a large catalog and its `viewability`
signal is useful. It gets one retry per run; if it is rate-limited, that run
just has no Google Books data.

## 7. When a book is NOT online

Then we digitize. That path is separately validated — see
`OCR-DECISION-NOTE.md` for the measured accuracy, the per-book time cost, and
the recommended intake route (no scanner is currently attached to this
machine, so the iPhone-photo path is the realistic one).

## 8. Files

| File | What it is |
|---|---|
| `list-to-json.py` | paste-a-list → `books.json` |
| `book-lookup.py` | `books.json` → `results.json` + `report.md` |
| `ocr-pipeline.sh` | local scan/OCR path for books we must digitize |
| `OCR-DECISION-NOTE.md` | measured benchmarks + which path to use |
| `books.template.json` | hand-fill template if you prefer |
