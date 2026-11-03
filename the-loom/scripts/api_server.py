#!/usr/bin/env python3
"""
The Loom — HTTP API server for semantic/keyword/hybrid search.

Wraps incisive.py's LoomIndex in a FastAPI application. Loads the index once at
startup and reuses it across requests.

Usage:
    python api_server.py
    uvicorn api_server:app --host 0.0.0.0 --port 4202
"""

import os
import sqlite3
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional

import numpy as np
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

# Reuse the LoomIndex class from incisive.py.
from incisive import LoomIndex

DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "index" / "loom-rag.db"
HOST = os.environ.get("LOOM_API_HOST", "0.0.0.0")
PORT = int(os.environ.get("LOOM_API_PORT", "4202"))

# Shared app state: created once at startup.
index: Optional[LoomIndex] = None
_db_path: Optional[Path] = None


def _get_db_path() -> Path:
    raw = os.environ.get("LOOM_DB_PATH")
    if raw:
        return Path(raw).expanduser().resolve()
    return DEFAULT_DB_PATH


def _format_book(row: sqlite3.Row) -> dict:
    return {
        "book_id": row["book_id"],
        "title": row["title"],
        "author": row["author"],
        "format": row["format"] or "unknown",
    }


@asynccontextmanager
async def lifespan(app: FastAPI):
    global index, _db_path
    _db_path = _get_db_path()
    if not _db_path.exists():
        raise RuntimeError(f"Index database not found: {_db_path}")
    index = LoomIndex(_db_path)
    yield
    if index is not None:
        index.close()
        index = None


app = FastAPI(
    title="The Loom API",
    description="HTTP API for semantic, keyword, and hybrid search over the Loom ebook corpus.",
    version="0.2.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class SearchRequest(BaseModel):
    query: str = Field(..., min_length=1, description="Search query text.")
    mode: str = Field("hybrid", description="One of: semantic, hybrid, keyword.")
    top_k: int = Field(10, ge=1, le=1000, description="Maximum number of results.")
    book_id: Optional[str] = Field(None, description="Restrict results to a single book_id.")
    excerpt_len: int = Field(200, ge=0, description="Maximum excerpt length in characters.")


class SearchResult(BaseModel):
    chunk_id: str
    book_id: str
    title: str
    author: str
    chapter: Optional[str]
    score: float
    excerpt: str


class SearchResponse(BaseModel):
    results: list[SearchResult]
    mode: str
    total: int


@app.get("/health")
def health() -> dict:
    """Return server health along with index size metrics."""
    conn = sqlite3.connect(str(_db_path))
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute("SELECT COUNT(DISTINCT book_id) FROM chunks")
    books = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM chunks")
    chunks = cur.fetchone()[0]
    conn.close()
    return {"status": "ok", "books": books, "chunks": chunks}


@app.get("/books")
def list_books() -> dict:
    """List all books in the index."""
    conn = sqlite3.connect(str(_db_path))
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute("SELECT book_id, title, author, format FROM books ORDER BY title")
    books = [_format_book(row) for row in cur.fetchall()]
    conn.close()
    return {"books": books}


@app.get("/books/{book_id}")
def get_book(book_id: str) -> dict:
    """Return metadata for a single book."""
    conn = sqlite3.connect(str(_db_path))
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute(
        "SELECT book_id, title, author, format FROM books WHERE book_id = ?",
        (book_id,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise HTTPException(status_code=404, detail=f"Book {book_id} not found")
    return _format_book(row)


@app.post("/search", response_model=SearchResponse)
def search(req: SearchRequest) -> dict:
    """Run semantic, keyword, or hybrid search and return ranked results."""
    if index is None:
        raise HTTPException(status_code=503, detail="Index not loaded")

    mode = req.mode.lower()
    if mode not in {"semantic", "keyword", "hybrid"}:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid mode: {req.mode}. Must be semantic, hybrid, or keyword.",
        )

    try:
        if mode == "keyword":
            scores = index.keyword_search(req.query, book_id=req.book_id)
            ranked = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)[: req.top_k]
        elif mode == "semantic":
            qvec = index.embed_query(req.query)
            scores = index.semantic_search(qvec, book_id=req.book_id)
            ranked = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)[: req.top_k]
        else:  # hybrid
            qvec = index.embed_query(req.query)
            results = index.hybrid_search(
                req.query,
                qvec,
                top_k=req.top_k,
                book_id=req.book_id,
                use_hybrid=True,
            )
            ranked = []
            for r in results:
                rid = index.rid_to_idx.get(r["chunk_id"])
                # hybrid_search returns chunk_id, so map back to rowid if needed.
                # Actually hybrid_search already returns the full metadata.
                # We'll adapt below.
            # Easier: get raw scores and reconstruct.
            semantic = index.semantic_search(qvec, book_id=req.book_id)
            keyword = index.keyword_search(req.query, book_id=req.book_id)
            # Mirror incisive.py's hybrid weighting.
            SEMANTIC_WEIGHT = 0.7
            KEYWORD_WEIGHT = 0.3
            if not keyword:
                combined = semantic
            else:
                sem_min, sem_max = min(semantic.values()), max(semantic.values())
                sem_range = sem_max - sem_min or 1.0
                sem_norm = {rid: (s - sem_min) / sem_range for rid, s in semantic.items()}
                combined = {}
                for rid, sem_score in sem_norm.items():
                    kw_score = keyword.get(rid, 0.0)
                    combined[rid] = SEMANTIC_WEIGHT * sem_score + KEYWORD_WEIGHT * kw_score
            ranked = sorted(combined.items(), key=lambda kv: kv[1], reverse=True)[: req.top_k]
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))

    results = []
    for rid, score in ranked:
        m = index.meta[rid]
        excerpt = m["text"][: req.excerpt_len]
        results.append(
            {
                "chunk_id": m["chunk_id"],
                "book_id": m["book_id"],
                "title": m["title"],
                "author": m["author"],
                "chapter": m["chapter"],
                "score": round(float(score), 4),
                "excerpt": excerpt,
            }
        )

    return {"results": results, "mode": mode, "total": len(results)}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("api_server:app", host=HOST, port=PORT, reload=False)
