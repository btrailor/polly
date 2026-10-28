# Task: Phase 2 Step 2.1 + 2.2 — Loom HTTP API + Ebook Classification

You are the Code Architect agent working on The Loom ebook RAG system at `~/.openclaw/workspace/projects/the-loom/`.

Read this task fully, then execute steps 2.1 and 2.2 below. Do NOT proceed to steps 2.3-2.5.

## Context

The Loom is Brett's ebook RAG system. It has a CLI-only retrieval tool (`scripts/incisive.py`) and no HTTP API. The goal is to give agents HTTP access and classify the ebook library into creative vs technical categories.

## Step 2.1: Give the Loom an HTTP API

Create `~/.openclaw/workspace/projects/the-loom/scripts/api_server.py` as a FastAPI server wrapping `incisive.py`'s `LoomIndex` class.

Requirements:
1. Read `incisive.py` carefully. Reuse `LoomIndex` (semantic_search, keyword_search, hybrid_search, embed_query). Do NOT reimplement search logic.
2. Create one `LoomIndex` instance at startup and reuse it across requests.
3. Endpoints:
   - `GET /health` → `{"status": "ok", "books": N, "chunks": N}` where `books` = count of distinct book_id in chunks table, `chunks` = total rows in chunks table.
   - `POST /search` → semantic, hybrid, or keyword search
     - Body: `{"query": "string", "mode": "semantic|hybrid|keyword", "top_k": 10, "book_id": null, "excerpt_len": 200}`
     - Response: `{"results": [{"chunk_id", "book_id", "title", "author", "chapter", "score", "excerpt"}], "mode": "hybrid", "total": N}`
     - `mode` behavior:
       - `semantic`: call `LoomIndex.semantic_search`, sort by score, take top_k, return excerpts.
       - `keyword`: call `LoomIndex.keyword_search`, sort by score, take top_k, return excerpts.
       - `hybrid`: call `LoomIndex.hybrid_search` with `use_hybrid=True`.
     - `book_id` filters to a single book when provided.
     - `excerpt_len` truncates `excerpt` to that many characters.
   - `GET /books` → list all books `{"books": [{"book_id", "title", "author", "format"}]}`
   - `GET /books/{book_id}` → book metadata `{"book_id", "title", "author", "format"}` or 404
4. Port: 4202. Use uvicorn programmatically or via CLI.
5. Create `~/.openclaw/workspace/projects/the-loom/scripts/start_loom_api.sh` that activates the appropriate venv (if one exists in the project or parent) and starts the server. Make it executable.
6. DB path configurable via env var `LOOM_DB_PATH` with default `../index/loom-rag.db` relative to `api_server.py`.
7. Add CORS middleware allowing all origins (agents may query from different origins).
8. Include proper startup/shutdown handling: lifespan context that loads `LoomIndex` on startup.
9. Test it: ensure Ollama is running on port 4212 (the embed endpoint in `incisive.py` is `http://localhost:4212/v1/embeddings`). Start the server, hit `/health`, hit `/search` with query "programming recursion" in hybrid mode, and verify results come back. Capture test output for the report.

Notes:
- `incisive.py` expects Ollama/llama-server at `OLLAMA_URL = http://localhost:4212/v1/embeddings`. Verify it's reachable before testing.
- The `LoomIndex.__init__` loads all embeddings into memory; keep a single instance.
- If dependencies are missing in the project environment, install them (`fastapi`, `uvicorn`, `numpy`, `requests`, `python-multipart`). Prefer using a venv if present.

## Step 2.2: Classify ebook library — creative vs. technical

1. Query the SQLite DB `index/loom-rag.db` for all distinct books (book_id, title, author, format if available). If there is no `format` column, derive from file extension or set to "unknown".
2. Classify every book into exactly one category:
   - `technical` — programming, computer science, electronics, web development, software engineering
   - `music-tech` — electronic music, SuperCollider, audio synthesis, MIDI, circuit bending, computer music
   - `creative-writing` — fiction, novels, short stories, poetry, literary criticism, craft of writing
   - `mythology-folklore` — mythology, folklore, symbols, legends, religious texts
   - `philosophy` — philosophy, consciousness, identity, political theory
   - `practical` — bushcraft, survival, household, DIY, health, habits
   - `reference` — dictionaries, encyclopedias, etymology, medical
   - `other` — anything that doesn't fit above
3. Do NOT use keyword matching alone. Apply judgment based on title and author. Edge cases to get right:
   - "DIY MFA" by Gabriela Pereira → `creative-writing` (not `practical`)
   - "If Hemingway Wrote JavaScript" by Angus Croll → `technical` (programming book)
   - "A Canticle For Leibowitz" by Walter M. Miller → `creative-writing` (science fiction novel)
   - "Building a Second Brain" by Tiago Forte → `practical` (productivity methodology)
   - "Algorithms to Live By" by Brian Christian → `technical` (computer science)
   - Books with "Unknown" author or `inbox_` prefix in book_id are likely unprocessed imports — classify by title.
4. Write the classification as a JSON array to `~/.openclaw/workspace/projects/the-loom/index/book-classification.json`:
   ```json
   [{"book_id": "10", "title": "...", "author": "...", "category": "..."}]
   ```
5. Write a summary file at `~/.openclaw/workspace/projects/the-loom/index/classification-summary.md` with a markdown table showing counts per category and total.

## Report

Write a summary report to `~/.openclaw/workspace/main/.context/phase2-progress.md` including:
- What was built (API server, endpoints, classification files)
- API endpoint spec (paths, methods, request/response bodies)
- Test results (health output, search query results summary)
- Book classification summary (counts per category, total)
- Any issues encountered and how they were resolved
- Next steps (steps 2.3-2.5 will be done separately)

## Deliverables Checklist

- [ ] `~/.openclaw/workspace/projects/the-loom/scripts/api_server.py`
- [ ] `~/.openclaw/workspace/projects/the-loom/scripts/start_loom_api.sh` (executable)
- [ ] `~/.openclaw/workspace/projects/the-loom/index/book-classification.json`
- [ ] `~/.openclaw/workspace/projects/the-loom/index/classification-summary.md`
- [ ] `~/.openclaw/workspace/main/.context/phase2-progress.md`

Do only steps 2.1 and 2.2. Stop when complete and report back to main with a concise summary.
