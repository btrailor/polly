# Source notes — corrections and validations

Findings from the parent session's own endpoint probing. Kept separate from
`README.md` so the harness author has the raw detail without re-probing.

## 2026-11-22 — parent session probes

### Standard Ebooks — USABLE (initially mis-recorded as blocked)

The OPDS feed at `/feeds/opds/new-releases` returns 401, but the HTML site is
live and searchable.

**Search endpoint:** `https://standardebooks.org/ebooks?query={urlencoded}`
Returns 200 HTML. Parse ebook slugs from `href="/ebooks/<author-slug>/<title-slug>"`,
keeping only slugs with exactly three path segments.

Search is **fuzzy and produces false positives**:

| Query | Hits | Correct? |
|---|---|---|
| `democracy and education` | 1 — `/ebooks/john-dewey/democracy-and-education` | yes |
| `the commune` | 2 — `/ebooks/ambrose-bierce/poetry`, `/ebooks/john-buchan/short-fiction` | **no** |
| `men and women` | 9, mostly poetry | 1 of 9 |
| `participatory education` | 0 | n/a |
| `facilitating community` | 0 | n/a |
| `pedagogy of the oppressed` | 0 | n/a |
| `the conquest of bread` | 0 (search fails; direct slug works) | n/a |

=> A search hit still has to clear the title-similarity threshold. Never treat
"search returned N hits" as a match.

**Direct slug endpoint is reliable:** `https://standardebooks.org/ebooks/<author-slug>/<title-slug>`

- `/ebooks/peter-kropotkin/the-conquest-of-bread` -> 200, `<title>` "The Conquest of Bread, by Peter Kropotkin"
- `/ebooks/john-dewey/democracy-and-education` -> 200, "Democracy and Education, by John Dewey"
- `/ebooks/borden-parker/colonel-bogey-march-and-the-mississippi` -> 404
- `/ebooks/francesco-guicciardini/the-lives-of-the-most-excellent-men` -> 404

Synthesize candidate slugs from the input title+author (lowercase, strip
punctuation, spaces -> hyphens) and probe 2-3 variants per book.

### Project Gutenberg / Gutendex — USABLE (initially mis-recorded as blocked)

"Timeout" was an impatient 25s client timeout. With 60s it responds.

`https://gutendex.com/books/?search={urlencoded}` -> JSON

- `count`, `results[]`
- Each result: `title`, `authors[]` (`{name, birth_year, death_year}`),
  `formats` (dict of format -> url), `id` (numeric gutenberg id),
  `languages[]`, `download_count`
- Plain text: `formats["text/plain; charset=us-ascii"]`
- EPUB: `formats["application/epub+zip"]`
- HTML: `formats["text/html"]`

Verified live: `search=education` -> count 204; first hit "Democracy and
Education" by Dewey, John, plain-text url `gutenberg.org/files/852/852-0.txt`.
`search=participation` timed out once at 60s — use a 60s timeout, one attempt
only, then move on.

### Google Books — genuinely blocked

429 across three attempts with exponential backoff (`www.googleapis.com` and
`books.googleapis.com` both). `books.google.com` returns a CAPTCHA page. The
stored API key is a Gemini key and is rejected by the Books API
("API keys are not supported by this API").

### `openlibrary.org/search/inside.json` — doing real work on Brett's domain

This is the highest-value endpoint. Measured:

| Query | Total | Notable hits |
|---|---|---|
| `"popular education" "participatory"` | 9123 | `teachingforchang0000unse_n9f1` "Teaching for change : popular education" (borrow_available); `genderinpopulare0000unse` "Gender in popular education" (borrow_available) |
| `"community engagement" "participatory education"` | 127 | `localizingdevelo0000mans` "Localizing development" |
| `"educacion popular"` | 4133 | `educacionpopular0000mija` "Educación popular y desarrollo comunitario" (borrow_available) |

Notes:
- `fields.meta_title` sometimes arrives as a JSON-ish string like
  `'["A community-based approach to literacy"]'` — strip brackets and quotes.
- `availability.status` values seen: `open`, `borrow_available`, `private`,
  and sometimes `None`.
- The `ia=` / `identifier=` query params are IGNORED — it does not filter to
  one item. Filter client-side on `_id.startswith(identifier + "|")`.

### Internet Archive access tiers, measured

`archive.org/download/{id}/{id}_djvu.txt`:
- 200 + bytes -> item is fully open, text downloadable
- 401 -> lending item with print disabled
- 403 -> lending item / IA "Item not available" page

`_djvu.txt` for lending items has `private: true` in the metadata file list.

`{server}/fulltext/inside.php?item_id=&doc=&path=&q=`:
- 200 + `{"indexed":true,"matches":[...]}` on open items. Verified on
  `freire-pedagogy-of-the-oppressed`: `banking` -> 39 matches, `oppressed` ->
  248 matches, `conscientization` -> 0 (genuinely absent from the OCR).
- 403 on lending items.

`advancedsearch.php`:
- `sin=TXT` is INVALID -> 400 "[UNSUPPORTED_VALUE]". Plain `q=` is metadata only.
- `collection:printdisabled AND mediatype:texts` -> 5,469,165 results, all
  `access-restricted-item: true`, all with `_djvu.txt` private and 401 on fetch.

### Semantic Scholar — PARTIALLY usable (new finding)

The regular search endpoint is rate-limited to death, but the **bulk** endpoint
is not:

- `GET /graph/v1/paper/search?query=...` -> **429** on every attempt (3
  attempts, backoff, no key available — there is no
  `~/.openclaw/secrets/semanticscholar_api_key`).
- `GET /graph/v1/paper/search/bulk?query=...` -> **200**. Fields behave the
  same: `title`, `year`, `openAccessPdf.url`, `externalIds` (DOI, CorpusId,
  MAG, PubMedCentral), `publicationTypes`, `venue`. Response includes a
  `token` for pagination.
  - Verified: `"participatory education"` -> total 659, with real OA PDF
    links (e.g. `psychologyandeducation.net/.../article/download/1362/1144`).
- `GET /datasets/v1/release` -> 200 (dataset release manifest).

Caveat for the harness: this endpoint indexes **papers**, not books. It is
useful for finding OA *articles* and for DOI cross-links to books, but it is
not a book catalog. Do not let it outrank OpenLibrary/Internet Archive for
book matching. Treat it as a supplementary source that can turn a
`metadata_only` book into an `oa_pdf` when the book has a DOI and an OA
version.

### Blocked list (final)

| Source | Status |
|---|---|
| HathiTrust catalog | 403 Cloudflare |
| HathiTrust babel (full-text) | 403 Cloudflare |
| DOAB REST | 403 IP block |
| OAPEN REST | 403 IP block |
| Google Books API | 429 |
| books.google.com | CAPTCHA |
| Project MUSE | Cloudflare verification |
| api.archivelab.org searchinside | timeout |
| Standard Ebooks OPDS feed | 401 (HTML site fine) |
| Gutendex | fine with 60s timeout |
| ia-fts.archive.org | connection failed |
| Semantic Scholar `/paper/search` | 429 (use `/paper/search/bulk` instead) |
