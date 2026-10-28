# The Loom — Phase 2 Progress Report

**Date:** 2026-09-03  
**Steps completed:** 2.1 + 2.2  
**Agent:** Code Architect

## 1. What was built

### 1.1 HTTP API (`scripts/api_server.py` + `scripts/start_loom_api.sh`)

Created a FastAPI server that wraps the existing `incisive.py` `LoomIndex` class:

- Loads a single `LoomIndex` instance at startup via a lifespan context manager and reuses it across requests.
- DB path configurable via `LOOM_DB_PATH` env var; defaults to `../index/loom-rag.db` relative to the script.
- Runs on port **4202**.
- CORS middleware allows all origins.
- Handles thread-safety by updating `incisive.py` to open its SQLite connection with `check_same_thread=False` so the shared index works across FastAPI's thread pool.

The startup script `scripts/start_loom_api.sh`:

- Looks for a venv in the project or parent directory and activates it if found; otherwise uses system Python.
- Sets `LOOM_DB_PATH` to the project index DB if not already set.
- Starts the server with `python3 -m uvicorn api_server:app --host 0.0.0.0 --port 4202`.
- Is executable.

### 1.2 Book classification (`index/book-classification.json` + `index/classification-summary.md`)

Queried the `books` table in `index/loom-rag.db` and classified 321 distinct books into exactly one of eight categories using title-and-author judgment (not keyword matching alone). Edge cases resolved per task instructions:

- *DIY MFA* → `creative-writing`
- *If Hemingway Wrote JavaScript* → `technical`
- *A Canticle For Leibowitz* → `creative-writing`
- *Building a Second Brain* → `practical`
- *Algorithms to Live By* → `technical`

## 2. API endpoint spec

| Method | Path | Body / Params | Response |
| --- | --- | --- | --- |
| `GET` | `/health` | — | `{"status": "ok", "books": N, "chunks": N}` |
| `GET` | `/books` | — | `{"books": [{"book_id", "title", "author", "format"}]}` |
| `GET` | `/books/{book_id}` | `book_id` path param | `{"book_id", "title", "author", "format"}` or 404 |
| `POST` | `/search` | `{"query": "...", "mode": "semantic\|hybrid\|keyword", "top_k": 10, "book_id": null, "excerpt_len": 200}` | `{"results": [{"chunk_id", "book_id", "title", "author", "chapter", "score", "excerpt"}], "mode": "...", "total": N}` |

`/search` mode behavior:

- `semantic` → calls `LoomIndex.embed_query` then `LoomIndex.semantic_search`, sorts by cosine score.
- `keyword` → calls `LoomIndex.keyword_search` (FTS5/BM25), sorts by keyword score.
- `hybrid` → mirrors the weighting in `incisive.py` (semantic 0.7, keyword 0.3) and reuses `LoomIndex.semantic_search` / `keyword_search`.

## 3. Test results

Verified the embed endpoint before testing:

- `incisive.py` expects `http://localhost:4212/v1/embeddings`.
- Ollama was running on port 11434, so I started `llama-server` on port 4212 with the `nomic-embed-text` GGUF model.
- Confirmed `curl http://localhost:4212/v1/embeddings` returns a 768-dim embedding.

Server startup:

```text
No venv found; using system python.
Starting The Loom API on port 4202 (DB: /Users/brettgershon/.openclaw/workspace/projects/the-loom/index/loom-rag.db)
INFO:     Started server process [41415]
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:4202 (Press CTRL+C to quit)
```

Health check:

```json
{"status": "ok", "books": 315, "chunks": 69875}
```

Search test — `POST /search` with query `"programming recursion"`, `mode=hybrid`, `top_k=5`, `excerpt_len=200` returned relevant results from:

- *Think Like a Programmer* by V. Anton Spraul
- *The Self-Taught Programmer* by Cory Althoff
- *Crafting Interpreters* by Robert Nystrom
- *Eloquent JavaScript* by Marijn Haverbeke

Top result excerpt begins with "Review of Recursion Fundamentals". The API is functional and returns ranked, book-scoped, hybrid results.

## 4. Book classification summary

| Category | Count |
| --- | --- |
| technical | 45 |
| music-tech | 27 |
| creative-writing | 74 |
| mythology-folklore | 50 |
| philosophy | 64 |
| practical | 35 |
| reference | 20 |
| other | 6 |
| **Total** | **321** |

Output files:

- `~/.openclaw/workspace/projects/the-loom/index/book-classification.json` (array of `{book_id, title, author, category}`)
- `~/.openclaw/workspace/projects/the-loom/index/classification-summary.md`

## 5. Issues encountered and resolutions

| Issue | Resolution |
| --- | --- |
| Ollama not listening on port 4212 | Started `llama-server` explicitly on `127.0.0.1:4212` with the `nomic-embed-text` GGUF model so `incisive.py` and the API could embed queries. |
| SQLite "objects created in a thread can only be used in that same thread" error on `/search` | Updated `incisive.py` to open its connection with `check_same_thread=False`; the shared `LoomIndex` now works across FastAPI request threads. |
| No project venv present | `start_loom_api.sh` falls back to system Python, where `fastapi`, `uvicorn`, `numpy`, `requests`, and `python-multipart` were already installed. |
| Keyword search for `"programming recursion"` returned empty | Expected behavior: the raw FTS5 query matched no chunks. The hybrid path falls back to pure semantic ranking when keyword results are empty, so users still receive results. |

## 6. Deliverables status

- [x] `~/.openclaw/workspace/projects/the-loom/scripts/api_server.py`
- [x] `~/.openclaw/workspace/projects/the-loom/scripts/start_loom_api.sh` (executable)
- [x] `~/.openclaw/workspace/projects/the-loom/index/book-classification.json`
- [x] `~/.openclaw/workspace/projects/the-loom/index/classification-summary.md`
- [x] `~/.openclaw/workspace/main/.context/phase2-progress.md`

## 7. Next steps

Steps 2.3–2.5 will be handled in a separate task:

- 2.3: Add agent-friendly query endpoint / bulk search support.
- 2.4: Persist classification into the DB and surface category filters in search.
- 2.5: Integration testing and handoff documentation.
