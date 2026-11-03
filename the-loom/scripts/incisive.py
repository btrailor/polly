#!/usr/bin/env python3
"""
The Loom — Phase 2: Incisive mode retrieval interface.

Production CLI tool for semantic + hybrid search over the loom-rag.db index.
Usage:
    ./incisive.py "humility and silence in Orthodox prayer"
    ./incisive.py "first-person narration techniques" --top-k 20 --excerpt 300
    ./incisive.py "modular patching" --json --no-hybrid
    cat query.txt | ./incisive.py --json
"""

import argparse
import json
import os
import re
import sqlite3
import sys
from pathlib import Path

import numpy as np
import requests

LOCAL_INDEX = Path(__file__).resolve().parent.parent / "index"
DB_PATH = LOCAL_INDEX / "loom-rag.db"
OLLAMA_URL = os.environ.get("LOOM_EMBED_URL", "http://localhost:11434/v1/embeddings")  # Ollama /v1/embeddings (nomic-embed-text)
MODEL = "nomic-embed-text"
DIM = 768

SEMANTIC_WEIGHT = 0.7
KEYWORD_WEIGHT = 0.3


class LoomIndex:
    """Loads chunk metadata + embeddings once for fast repeated queries."""

    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.conn = sqlite3.connect(str(db_path), check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self._load()

    def _load(self):
        cur = self.conn.cursor()
        cur.execute(
            "SELECT rowid, chunk_id, book_id, title, author, chapter, text, embedding FROM chunks"
        )
        rows = cur.fetchall()
        if not rows:
            raise RuntimeError("No chunks found in index; run build first.")

        self.rowids = []
        self.meta = {}
        embeddings = []
        for row in rows:
            rid = row["rowid"]
            self.rowids.append(rid)
            self.meta[rid] = {
                "chunk_id": row["chunk_id"],
                "book_id": row["book_id"],
                "title": row["title"],
                "author": row["author"],
                "chapter": row["chapter"],
                "text": row["text"],
            }
            emb = np.frombuffer(row["embedding"], dtype=np.float32)
            if emb.shape[0] != DIM:
                # Defensive: pad/truncate should not happen for nomic-embed-text
                emb = np.resize(emb, DIM)
            embeddings.append(emb)

        self.matrix = np.vstack(embeddings)
        # Pre-normalize so cosine similarity is just dot product later.
        norms = np.linalg.norm(self.matrix, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        self.normed = self.matrix / norms

        # Map rowid -> matrix index for hybrid merges
        self.rid_to_idx = {rid: idx for idx, rid in enumerate(self.rowids)}

    def embed_query(self, text: str) -> np.ndarray:
        try:
            resp = requests.post(
                OLLAMA_URL,
                json={"model": MODEL, "input": text},
                timeout=120,
            )
        except requests.exceptions.ConnectionError as e:
            raise RuntimeError(
                f"Could not connect to Ollama at {OLLAMA_URL}. Is Ollama running? ({e})"
            )
        resp.raise_for_status()
        data = resp.json()
        # llama-server /v1/embeddings (OpenAI shape, 2026-07-19)
        rows = data.get("data") or []
        if not rows or "embedding" not in rows[0]:
            raise RuntimeError(f"llama-server response missing embedding: {str(data)[:200]}")
        return np.asarray(rows[0]["embedding"], dtype=np.float32)

    def semantic_search(self, qvec: np.ndarray, book_id: str = None) -> dict[int, float]:
        """Return {rowid: cosine_score}."""
        if qvec.shape[0] != DIM:
            qvec = np.resize(qvec, DIM)
        qvec = qvec / (np.linalg.norm(qvec) or 1.0)
        scores = self.normed @ qvec

        if book_id:
            mask = np.array(
                [self.meta[rid]["book_id"] == book_id for rid in self.rowids],
                dtype=bool,
            )
            scores = scores[mask]
            rowids = [rid for rid in self.rowids if self.meta[rid]["book_id"] == book_id]
        else:
            rowids = self.rowids

        return {rid: float(score) for rid, score in zip(rowids, scores)}

    def keyword_search(self, query: str, book_id: str = None) -> dict[int, float]:
        """Return {rowid: keyword_score} using FTS5 rank."""
        cur = self.conn.cursor()
        # SQLite FTS5 rank is BM25-like where lower is better; invert it.
        # Build query tokens: strip punctuation, quote individual terms to avoid syntax errors.
        tokens = [t for t in re.split(r"[^\w]", query) if t.strip()]
        if not tokens:
            return {}
        match_expr = " ".join(f'"{t}"' for t in tokens)

        params = [match_expr]
        sql = "SELECT rowid, rank FROM chunks_fts WHERE chunks_fts MATCH ?"
        if book_id:
            sql += " AND rowid IN (SELECT rowid FROM chunks WHERE book_id = ?)"
            params.append(book_id)
        sql += " ORDER BY rank"

        try:
            cur.execute(sql, params)
        except sqlite3.Error as e:
            raise RuntimeError(f"FTS5 query failed ({e}): {sql} params={params}")

        rows = cur.fetchall()
        if not rows:
            return {}

        # Convert ranks to raw scores; rank is typically negative.
        raw = {row["rowid"]: float(row["rank"]) for row in rows}
        worst = min(raw.values())  # most negative
        # Invert so larger is better, then shift to non-negative range.
        # If all ranks are equal (rare), give them a flat score.
        if worst == 0 and all(v == 0 for v in raw.values()):
            return {rid: 1.0 for rid in raw}
        # Shift: best (least negative / closest to 0) gets highest score.
        shifted = {rid: v - worst for rid, v in raw.items()}
        best_shifted = max(shifted.values())
        if best_shifted == 0:
            return {rid: 0.0 for rid in raw}
        return {rid: v / best_shifted for rid, v in shifted.items()}

    def hybrid_search(
        self,
        query: str,
        qvec: np.ndarray,
        top_k: int,
        book_id: str = None,
        use_hybrid: bool = True,
    ) -> list[dict]:
        semantic = self.semantic_search(qvec, book_id=book_id)
        if not use_hybrid or not semantic:
            combined = semantic
        else:
            keyword = self.keyword_search(query, book_id=book_id)
            if not keyword:
                combined = semantic
            else:
                # Normalize semantic to [0, 1] within this result set.
                sem_min, sem_max = min(semantic.values()), max(semantic.values())
                sem_range = sem_max - sem_min or 1.0
                sem_norm = {rid: (s - sem_min) / sem_range for rid, s in semantic.items()}

                combined = {}
                for rid, sem_score in sem_norm.items():
                    kw_score = keyword.get(rid, 0.0)
                    combined[rid] = SEMANTIC_WEIGHT * sem_score + KEYWORD_WEIGHT * kw_score

        # Sort and take top-K
        ranked = sorted(combined.items(), key=lambda kv: kv[1], reverse=True)[:top_k]
        results = []
        for rank, (rid, score) in enumerate(ranked, 1):
            m = self.meta[rid]
            results.append(
                {
                    "rank": rank,
                    "score": round(score, 4),
                    "title": m["title"],
                    "author": m["author"],
                    "chapter": m["chapter"],
                    "excerpt": m["text"],
                    "chunk_id": m["chunk_id"],
                    "book_id": m["book_id"],
                }
            )
        return results

    def close(self):
        self.conn.close()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Incisive mode retrieval for The Loom ebook corpus.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="Examples:\n"
        '  incisive.py "humility and silence in prayer"\n'
        "  incisive.py --top-k 5 --excerpt 300 'modular patching'\n"
        '  echo "narration techniques" | incisive.py --json\n'
        '  incisive.py "DIY punk zines" --book-id 12345\n',
    )
    parser.add_argument(
        "query",
        nargs="*",
        help="Natural language query (positional args joined with spaces). If empty, reads from stdin.",
    )
    parser.add_argument(
        "--top-k",
        type=int,
        default=10,
        help="Number of top results to return (default: 10).",
    )
    parser.add_argument(
        "--excerpt",
        type=int,
        default=500,
        help="Excerpt length in characters (default: 500).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output JSON array instead of human-readable text.",
    )
    parser.add_argument(
        "--no-hybrid",
        action="store_true",
        help="Disable FTS5 keyword search; use pure semantic search.",
    )
    parser.add_argument(
        "--book-id",
        type=str,
        default=None,
        help="Restrict results to a single Calibre book_id.",
    )
    return parser


def get_query(args) -> str:
    if args.query:
        return " ".join(args.query).strip()
    if not sys.stdin.isatty():
        return sys.stdin.read().strip()
    return ""


def format_human(results: list[dict], excerpt_len: int) -> str:
    lines = []
    for r in results:
        lines.append(f"#{r['rank']}  score={r['score']:.4f}")
        lines.append(f"    {r['title']} / {r['author']}")
        if r.get("chapter"):
            lines.append(f"    Chapter: {r['chapter']}")
        excerpt = r["excerpt"][:excerpt_len].replace("\n", " ")
        lines.append(f"    {excerpt}")
        lines.append("")
    return "\n".join(lines)


def main():
    parser = build_parser()
    args = parser.parse_args()

    query = get_query(args)
    if not query:
        parser.error("Query required. Provide as arguments or via stdin.")

    if not DB_PATH.exists():
        print(f"Index not found: {DB_PATH}", file=sys.stderr)
        sys.exit(1)

    index = LoomIndex(DB_PATH)
    try:
        qvec = index.embed_query(query)
        results = index.hybrid_search(
            query,
            qvec,
            top_k=args.top_k,
            book_id=args.book_id,
            use_hybrid=not args.no_hybrid,
        )
        # Trim excerpts after scoring so JSON/human both respect --excerpt.
        for r in results:
            r["excerpt"] = r["excerpt"][: args.excerpt]

        if args.json:
            json.dump(results, sys.stdout, ensure_ascii=False, indent=2)
            print()
        else:
            print(f"Query: {query}\n")
            print(format_human(results, args.excerpt))
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    finally:
        index.close()


if __name__ == "__main__":
    main()
