#!/usr/bin/env python3
"""
The Loom — Phase 1 test query.
Embed a query with nomic-embed-text and return top-K chunks by cosine similarity.
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import requests

LOCAL_INDEX = Path(__file__).resolve().parent.parent / "index"
DB_PATH = LOCAL_INDEX / "loom-rag.db"
OLLAMA_URL = "http://localhost:4212/v1/embeddings"  # llama-server embed instance (2026-07-19)
MODEL = "nomic-embed-text"


def embed_query(text: str) -> np.ndarray:
    resp = requests.post(OLLAMA_URL, json={"model": MODEL, "input": text}, timeout=120)
    resp.raise_for_status()
    return np.asarray(resp.json()["data"][0]["embedding"], dtype=np.float32)


def cosine(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)))


def query(q: str, top_k: int = 10) -> list[dict]:
    import sqlite3

    qvec = embed_query(q)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute(
        "SELECT rowid, chunk_id, book_id, title, author, chapter, text, embedding FROM chunks"
    )
    results = []
    for row in cur.fetchall():
        emb = np.frombuffer(row["embedding"], dtype=np.float32)
        score = cosine(qvec, emb)
        results.append(
            {
                "score": score,
                "title": row["title"],
                "author": row["author"],
                "chapter": row["chapter"],
                "chunk_id": row["chunk_id"],
                "book_id": row["book_id"],
                "excerpt": row["text"][:600].replace("\n", " "),
            }
        )
    results.sort(key=lambda x: x["score"], reverse=True)
    return results[:top_k]


def main():
    parser = argparse.ArgumentParser(description="Query The Loom index")
    parser.add_argument("query", nargs="+", help="Query string")
    parser.add_argument("-k", type=int, default=10, help="Number of top results")
    args = parser.parse_args()
    q = " ".join(args.query)
    if not q.strip():
        parser.error("Query required")
    print(f"Query: {q}\n")
    results = query(q, args.k)
    for i, r in enumerate(results, 1):
        print(f"#{i}  score={r['score']:.4f}")
        print(f"    {r['title']} / {r['author']}")
        if r["chapter"]:
            print(f"    Chapter: {r['chapter']}")
        print(f"    {r['excerpt']}\n")


if __name__ == "__main__":
    main()
