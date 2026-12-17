# Ebook Library — how Brett's books are managed

**Status (2026-12-01):** one library, 9,192 books, 7 collections, all paths verified.

## What this is

Brett's books used to live in four incompatible shapes:

| Shape | Count | Problem |
|---|---:|---|
| NAS Calibre library (`Calibre Library/Main Library`) | 335 | Real `metadata.db`, but Calibre refuses to *serve* a NAS library |
| NAS loose pile (`library/Books`) | 8,914 | No database — a book in the pile was invisible to any library |
| Ratta `main_library` (`metadata.db` + `.calnotes`) | 1 | The cloud library the Supernote syncs |
| WebDAV Calibre export | 173 | No database |

Now there is **one** index: `~/Documents/EbookLibrary/library.db`.

**Nothing was copied or moved.** Each book row points at where the file
actually lives. Adding a book to the library never duplicates 43 GB.

## Adding a book (and having it actually become searchable)

```bash
./library.py add ~/Downloads/book.epub
```

One command does three things:

1. **Catalogue** — the book gets a row in `library.db` with title, author,
   collection, format, size, and its file path.
2. **Stage for the index** — the file is copied into
   `library/Books/` on the NAS, which is the only directory the extractor
   walks. Without this step the book would be catalogued but **never
   searchable** — the exact "I add a book and nothing happens" problem.
   Pass `--no-index` to skip this.
3. **Tell you how to finish** — it prints the extraction command, or the
   `Loom Index Update` cron picks it up at 04:00.

Verified end to end with a test EPUB: added → staged on the NAS → visible in
the web UI → removable with `library.py`/SQL.

## Commands

```bash
cd ~/.openclaw/workspace/projects/the-loom/scripts

./library.py build              # rebuild the index (fast; uses the NAS harvest)
./library.py stats              # counts by collection / format / source
./library.py list --collection craft
./library.py list --collection academic --limit 50
./library.py search "anarch"    # title, author, ISBN
./library.py show <id>          # one book in full
./library.py add <path> [...]   # add specific files
./library.py verify             # check every recorded path still resolves
```

## Collections

| Collection | Books | What it is |
|---|---:|---|
| politics | 4,174 | Anarchist Library, Marxist works, "Criticism of Western Civilization" collections, leftist bookshelf |
| academic | 3,434 | CUP / Routledge / Oxford imprints, the academic non-fiction collector's pack |
| fiction | 1,128 | Popular fiction — the "EPub Books" pile (Star Trek, Discworld, Tolkien, Ludlum, Pratchett…) and the Norns/Mistborn cycle |
| other | 261 | Long-tail: 5–14 books each from many authors, no reliable signal |
| craft | 118 | The actual writing-craft books (Thesauruses, outlines, POV, dialogue) |
| autobiography | 37 | Memoirs and "my life" books |
| permaculture | 32 | Permaculture and organic gardening |
| reference | 8 | Technical manuals (SuperCollider, Norns) |

Classification notes: the "EPub Books" pile is organised by **author
folder**, and its titles rarely signal fiction ("Discworld 18", "Chasm City",
"Avenger"), so an author list carries the rule there — and anything under
that pile defaults to fiction. Memoirs are caught first, since "I Am Ozzy" and
"Going Rogue" are not novels. The residual 261 "other" are a long tail of
5–14 books each from many different authors.

`academic` is deliberately its own collection per Brett's instruction.

## Adding books

Three routes, all idempotent:

1. **AI adds a file** — `./library.py add /path/to/book.epub`, or drop it in
   the NAS inbox (`Drive/Add to Calibre/`) and run `add-book.sh`.
2. **Add to the pile** — any `.epub`/`.pdf` under `library/Books/` is picked
   up by the next `library.py build`.
3. **The index** — `add-book.sh` runs extract → chunk → embed → classify →
   bridge so the book is also *queryable*, not just catalogued.

## Browsing the library in a browser

A web UI over the same database, because a 9,192-book collection that can only
be navigated with `list --collection X` is not manageable.

**http://127.0.0.1:4289** — running as a launchd service
(`com.brett.ebook-library-web`, `RunAtLoad` + `KeepAlive`).

| Route | What it shows |
|---|---|
| `/` | all books, with search across title/author/ISBN/topic |
| `/collection/<name>` | one collection (politics, academic, fiction, craft, ...) |
| `/book/<id>` | one book: metadata, cover flag, size, and the file's NAS path |
| `/api/books` | JSON (`?collection=`, `?q=`, `?limit=`) |
| `/api/stats` | totals and per-collection counts |

Each row carries an **indexed / not indexed** badge showing whether the book's
text is in the full-text search index yet. Book ids are stable across
rebuilds, so saved links keep working.

## Rebuilding after new books land on the NAS

```bash
# 1. harvest metadata ON THE NAS (3-4 min for ~9k books; the same job over
#    SMB from the Mac stalls past 20 minutes)
ssh Brett.Gershon@192.168.1.199 \
  'cat > /volume2/library/harvest_metadata.py' < harvest_metadata.py
ssh Brett.Gershon@192.168.1.199 \
  'python3 /volume2/library/harvest_metadata.py /volume2/library/Books \
     > /volume2/library/Books/loose_meta.jsonl'

# 2. rebuild the index
./library.py build
```

`library.py build` uses `loose_meta.jsonl` when present and skips the slow
per-file reads; file sizes also come from the harvest, because `stat()`ing
9,000 files over SMB blocks the builder for minutes.

## Making the whole library queryable

The Loom's own index (`index/loom-rag.db`) covers only 322 books. The full
library needs its own index, built in two stages because the right machine
differs for each:

| Stage | Where | Script | Measured |
|---|---|---|---|
| 1. extract text | NAS | `extract_to_text.py` | 2.01 s/book (~5 h for 8,914) |
| 2. chunk + embed | Mac | `embed_index.py` | 5 ms/embedding (batched) |
| — move text NAS→Mac | SMB | `ebook-index-stage2.sh` | 9.0 MB/s (~15 min for 8 GB) |

The NAS has Ollama but its CPU is ~85x slower at embedding (24.6 s vs
0.009 s warm), so embedding stays on the Mac.

```bash
# Stage 1 — on the NAS (resumable)
ssh Brett.Gershon@192.168.1.199   'cat > /volume2/library/extract_to_text.py' < extract_to_text.py
ssh Brett.Gershon@192.168.1.199   'python3 /volume2/library/extract_to_text.py       --library /volume2/library/Books       --out /volume2/library/index/text --resume'

# Stage 2 — on the Mac (waits for stage 1, copies text, embeds)
bash ebook-index-stage2.sh
```

Stage 2 is also registered as the cron **"Ebook Index Stage 2"** (every 2
hours), which waits for stage 1 to finish, copies the text across, and
resumes the embed. Output: `~/Documents/EbookLibrary/index/ebooks.db`.

EPUB text is extracted with the **standard library only** (`zipfile` +
regex, honouring the OPF spine order) because the NAS has no `bs4`. PDF
text comes from `pdftotext`.

## Searching the full library

Once the index is built (`~/Documents/EbookLibrary/index/ebooks.db`):

```bash
./search_library.py --fts "anarchism and the state" --limit 5
./search_library.py --sem "how a character discovers their own blind spots" --limit 5
./search_library.py --fts "metaphor" --collection craft
```

`--fts` is keyword search over the FTS5 mirror; `--sem` embeds the query with
the same model used to build the index and ranks by cosine similarity.
`--collection` restricts to one collection (academic, politics, fiction,
craft, permaculture, reference, other).

Collections are attached to the index by `map_collections.py`, which joins the
NAS manifest (NAS paths) to `library.db` (Mac SMB-mount paths) on the path
with the volume prefix swapped — 317 of 318 matched in a spot check.

### Cost of the full index (measured, not estimated)

| Stage | Time | Notes |
|---|---|---|
| extract (NAS) | ~4 h | 0.63 books/s, resumable |
| embed (Mac) | ~8.5 h | 23.2 ms/chunk x 1.31M chunks |

The embed rate is **inherent to the model, not a bug** — measured against
alternatives:

- `nomic-embed-text` (768-dim): **23.2 ms/chunk** — fastest available
- `mxbai-embed-large` (1024-dim): 37.2 ms/chunk — slower
- **Parallelism does not help**: 44 chunks/s at 2, 4 and 6 workers, so the
  model already saturates its threads
- **Smaller chunks are worse per word**: 200-word chunks cost 9.3 h for the
  corpus vs 6.8 h at 750 words (the per-chunk overhead dominates)
- Benchmarking with *short* strings shows 4 ms/chunk — misleading. Real
  750-word prompts cost 6x that, because the model actually processes the
  tokens.

Both stages are resumable, and the cron re-runs stage 2 every 2 hours, so
the index fills in progressively rather than needing one long uninterrupted run.

## Staging books for the Supernote (USB / Browse & Access)

**There is no WebDAV client for the Supernote.** Checked the official support
docs (they never mention WebDAV — only USB, Browse & Access and cloud), the
app site, InkHub, and the official Partner app (no WebDAV code in it). So
WebDAV, though now enabled on the NAS, is not a delivery route to the device.

The device reads EPUB/PDF from its **`Document`** folder. Two ways in:

**USB (OpenMTP is already installed):**

```bash
./stage_for_device.py --book-id 4989          # one book
./stage_for_device.py --collection craft --limit 10
./stage_for_device.py --from ~/Downloads/book.epub
```

This stages the book on the Mac's own disk under
`~/Documents/EbookLibrary/device-staging/<Title> (<id>)/` with a matching
`metadata.opf` (and a `cover.jpg` when the source has one), so the device
shows a proper title and author rather than a bare filename. Then plug the
Supernote in, open OpenMTP, and drag the staged files into the device's
`Document` folder.

**Browse & Access:** on the device, swipe down → tap **Browse & Access** → it
shows a URL → open it in a browser on the same Wi-Fi → **Upload**. No Mac app
and no credentials needed.

### Serving the full library through the Knowledge API

`build_knowledge_index.py` builds a collection in the Knowledge engine's
**native schema** so the existing API on `:4201` serves it alongside the
others — no separate service:

```bash
./install_knowledge_collection.sh          # build + install + register + restart API
./install_knowledge_collection.sh --status # report only
```

The installer syncs the text and manifest from the NAS, builds the
collection into `~/.openclaw/skills/knowledge/library_all.{db,faiss}`,
registers the collection root in `collections.json`, and restarts the API.
The API then discovers it automatically (it looks for `<name>.db` **and**
`<name>.faiss`) and serves it alongside the other collections.

Result paths resolve because each note's `rel_path` is `<book_id>.txt`,
relative to the registered root (the extracted-text directory) — so a search
result points at the actual extracted text of that book.

Two things are not optional if you want the API to serve it:

- **bge-large-en, not nomic-embed-text.** The engine embeds queries with
  `BAAI/bge-large-en` (1024-dim, normalised, with a "Represent this
  sentence: " prefix). A collection built with a different model is not
  queryable through the API — the vectors are not comparable. bge runs at
  ~42 ms/chunk on this Mac vs ~23 ms for nomic.
- **The engine's schema exactly.** `notes` + `chunks` joined by `note_id`,
  with `faiss_id` as the row index into `<name>.faiss`, and **no FTS table**
  — the engine's own collections have none (verified against the live
  `library_technical.db`); search there is purely FAISS vector search.

### Recovering books the extractor could not read

`ocr_failed_books.py` handles the books the NAS extractor fails on. It
reads `/volume2/library/index/failed_books.json` (written by the extractor),
streams each book down over ssh, OCRs it with `ocrmypdf` (this Mac has
tesseract; the NAS does not), and writes the text into the local cache.
It is safe to re-run — books that already have text are skipped.

```bash
python3 scripts/ocr_failed_books.py \
  --manifest ~/Documents/EbookLibrary/index/text/_manifest.jsonl \
  --text    ~/Documents/EbookLibrary/index/text \
  --workers 8 --ocr-jobs 2
```

It handles all three failure modes: PDFs via `ocrmypdf`, MOBIs via the
`mobi` package (MOBI -> EPUB -> text), and EPUBs via the unescaped-href
fix. `--workers` overlaps the ssh transfer with the OCR; serial OCR managed
about two books a minute.

### Notes on this environment

- **Don't read the NAS through the SMB mount for bulk work.** While the
  extractor was writing thousands of files, `/Volumes/library/index/text`
  showed only 184 of 2,862 text files, and `ls` on it hung. Streaming the
  same data with `ssh NAS 'tar -C ... -cf - .' | tar -C ... -xf -` took
  **89 seconds for the whole set** and was never stale. The installer uses
  tar for exactly this reason.
- A long build can cross a sleep cycle and be suspended mid-run; the
  installer now wraps the build in `caffeinate -dimsu`.

- `cp`, `mv` and `rm` are aliased to their `-i` (interactive) forms here, so
  a copy that should overwrite **prompts and silently does nothing**. Use
  `\cp -f` / `\mv -f` / `\rm -f` (leading backslash bypasses the alias) or
  `command cp ...`.
- Backgrounding a long job from an exec session kills it when the session
  ends. Launch detached instead:
  `python3 -c "import subprocess; subprocess.Popen([...], start_new_session=True)"`.

## Getting books onto the Supernote

The device reads EPUB/PDF from its **`Document`** folder. Officially
documented routes (support.supernote.com):

- **USB Type-C** — plug in; on macOS use an MTP client (**OpenMTP** is
  installed) and drag files into `Document`.
- **Browse & Access** — on the device, swipe down → tap **Browse & Access** →
  open the URL it shows in a browser → **Upload**. No Mac app needed.
- **Cloud** — upload into the `Document` folder of the Supernote Cloud the
  device syncs with (yours is the self-hosted one on the NAS).
- **Partner app** (phone) — Supernote Linking; files land in `INBOX`.

`publish_to_supernote.py` copies book directories into the WebDAV library
(`WebDAV/main_library/<topic>/<Author>/<Title> (<id>)/` with `metadata.opf`
and `cover.jpg`) — the Calibre-export shape. The device does not read that
library (there is no WebDAV client for the Supernote), but it is a valid
Calibre-style library, and `stage_for_device.py` uses the same book-directory
shape for the USB hand-off.

### Where the cloud stores files

Extracted from `supernote-service.jar` (`application.properties`):
`local.file.directory=/home/supernote/data`, and the container mounts
`/volume2/docker/supernote-cloud/supernote_data -> /home/supernote/data`.

**The cloud stores file bytes locally on the NAS** — there is no S3/minio in
the stack. An upload lands at
`/volume2/docker/supernote-cloud/supernote_data/<user>/<folder>/` and the
device syncs it from there. A uploader must therefore go through the cloud
**API** (which writes the `f_user_file` rows the device relies on); writing
files into `supernote_data/` directly would create bytes the database knows
nothing about, and the device would never show them.

## Why not Calibre

Calibre refuses to host a library on a NAS, which is what put it "out". But
the delivery target is a local folder the Supernote reads over USB — nothing
needs to be *served* over the network. So a Mac-local Calibre library is
viable; this library is the alternative, built from tools already present
(ebooklib, BeautifulSoup, pdftotext, sqlite3) with no extra dependency.

`brew install --cask calibre` fails on this Mac: SSL certificate error
fetching `download.calibre-ebook.com` (curl 60).

## Guard against deleting NAS data

`/Volumes/library`, `/Volumes/documents` and `/Volumes/polly-workspace` are
**SMB mounts of live NAS shares** — not local caches. On 2026-12-01 a
`rm -rf /Volumes/library/index/text/*.txt` intended to clear a local cache
actually deleted the NAS's live extraction output (~660 books and the
manifest). No source books were harmed, but the index work was lost.

`~/Documents/EbookLibrary/guard_paths.sh` warns and refuses when a
destructive command targets a NAS-mounted path:

```bash
bash ~/Documents/EbookLibrary/guard_paths.sh      # show the mapping
. ~/Documents/EbookLibrary/guard_paths.sh         # wrap rm/mv in this shell
```

## Files

| File | Purpose |
|---|---|
| `library.py` | The library: build, list, search, add, verify |
| `harvest_metadata.py` | Runs on the NAS; extracts EPUB metadata to JSONL |
| `add-book.sh` | Add a book to the corpus (extract→chunk→embed→classify→bridge) |
| `import_loose_books.py` | Stage the loose pile into the Loom index layout |
| `publish_to_supernote.py` | Copy books into the device library |
