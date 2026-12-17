#!/usr/bin/env python3
"""
The Loom — Phase 4: Pensive Mode lateral discovery engine.

Controlled continuous loop that surfaces passages and makes deliberate lateral
jumps across books/domains. Writes an incremental surfacing report.

Usage:
    pensive.py [--jumps 20] [--seed random|recent|previous|<chunk_id>]
               [--output pensive/YYYY-MM-DD.md] [--word-cap 6000]
"""

import argparse
import json
import os
import re
import sqlite3
import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Optional

import numpy as np
import requests

PROJECT_DIR = Path(__file__).resolve().parent.parent
INDEX_DIR = PROJECT_DIR / "index"
DB_PATH = INDEX_DIR / "loom-rag.db"
PENSIVE_DIR = PROJECT_DIR / "pensive"
CRON_LOG = INDEX_DIR / "cron-log.md"

OLLAMA_EMBED_URL = "http://localhost:11434/api/embeddings"  # Ollama native embed endpoint (2026-09-07)
OLLAMA_GEN_URL = "http://localhost:4211/v1/chat/completions"  # Muse Glimmer 30B llama-server (2026-09-07)
OLLAMA_CHAT_URL = "http://127.0.0.1:11434/api/chat"  # Ollama native chat (2026-11-15)
EMBED_MODEL = "nomic-embed-text"
EMBED_DIM = 768
GEN_MODEL = "muse-glimmer-30b"

# Theme extraction runs once per jump, on every jump, for the whole session.
# Muse Glimmer is a reasoning model: it emits reasoning_content before the
# answer, and that overhead dominated the call. Measured 2026-11-15 on the
# live server: 37s, 110s and >120s for the same trivial "list 3 themes" prompt
# (the runs of 2026-11-09/10/11 died on "read timeout=90" twenty times).
#
# The same prompt through the local qwen3:8b takes ~7s and returns the same
# JSON array. Theme extraction is a classification task, not a reasoning task,
# so the small model is the right tool for it. Muse Glimmer stays on the
# bridge note, which is the part that actually benefits from reasoning.
#
# Set PENSIVE_THEME_MODEL="" to force Muse Glimmer back onto this path.
THEME_MODEL = os.environ.get("PENSIVE_THEME_MODEL", "qwen3:8b-ctx40k")
THEME_TIMEOUT = int(os.environ.get("PENSIVE_THEME_TIMEOUT", "45"))

DEFAULT_JUMPS = 20
DEFAULT_WORD_CAP = 6000
DEFAULT_EXCERPT = 300
WORD_BUFFER_HEADROOM = 400  # stop a little before the cap to leave room for summary


class PensiveIndex:
    """Lightweight wrapper around loom-rag.db for Pensive retrieval."""

    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.conn = sqlite3.connect(str(db_path))
        self.conn.row_factory = sqlite3.Row
        self._load()

    def _load(self):
        cur = self.conn.cursor()
        cur.execute(
            "SELECT rowid, chunk_id, book_id, title, author, chapter, chunk_index, text, embedding "
            "FROM chunks"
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
                "rowid": rid,
                "chunk_id": row["chunk_id"],
                "book_id": row["book_id"],
                "title": row["title"],
                "author": row["author"],
                "chapter": row["chapter"],
                "chunk_index": row["chunk_index"],
                "text": row["text"],
            }
            emb = np.frombuffer(row["embedding"], dtype=np.float32)
            if emb.shape[0] != EMBED_DIM:
                emb = np.resize(emb, EMBED_DIM)
            embeddings.append(emb)

        self.matrix = np.vstack(embeddings)
        norms = np.linalg.norm(self.matrix, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        self.normed = self.matrix / norms
        self.rid_to_idx = {rid: idx for idx, rid in enumerate(self.rowids)}

    def embed_text(self, text: str) -> np.ndarray:
        try:
            resp = requests.post(
                OLLAMA_EMBED_URL,
                json={"model": EMBED_MODEL, "prompt": text[:16000]},
                timeout=120,
            )
        except requests.exceptions.ConnectionError as e:
            raise RuntimeError(f"Cannot connect to Ollama at {OLLAMA_EMBED_URL} ({e})")
        resp.raise_for_status()
        data = resp.json()
        # Ollama /api/embeddings native shape: {"embedding": [...]}
        if "embedding" not in data:
            raise RuntimeError(f"Ollama embedding response malformed: {str(data)[:200]}")
        vec = np.asarray(data["embedding"], dtype=np.float32)
        if vec.shape[0] != EMBED_DIM:
            vec = np.resize(vec, EMBED_DIM)
        return vec

    def nearest_neighbors(
        self,
        qvec: np.ndarray,
        exclude_books: Optional[set] = None,
        exclude_rowids: Optional[set] = None,
        current_book_id: Optional[str] = None,
        current_author: Optional[str] = None,
        current_title: Optional[str] = None,
        visited_works: Optional[set] = None,
        top_k: int = 20,
    ) -> list[dict]:
        """Return top-K diverse candidates with raw cosine scores.

        Diversity rules:
        - never return a chunk from the current book
        - never return a chunk from the same (title, author) work already visited
        - penalize same author and same title
        - boost first occurrence of a new book
        """
        if qvec.shape[0] != EMBED_DIM:
            qvec = np.resize(qvec, EMBED_DIM)
        qvec = qvec / (np.linalg.norm(qvec) or 1.0)
        scores = self.normed @ qvec

        candidates = []
        seen_books = set(exclude_books) if exclude_books else set()
        for rid, score in zip(self.rowids, scores):
            if exclude_rowids and rid in exclude_rowids:
                continue
            m = self.meta[rid]
            # Hard exclusion: same book or same (title, author) cannot be a lateral jump.
            if current_book_id and m["book_id"] == current_book_id:
                continue
            work = (m.get("title") or "", m.get("author") or "")
            if visited_works and work in visited_works:
                continue
            candidates.append({"rid": rid, "score": float(score), "meta": m})

        # Diversity boost: prefer different author and never the same title.
        for c in candidates:
            m = c["meta"]
            boost = 0.0
            if current_author and m["author"] != current_author:
                boost += 0.02
            if current_title and m["title"] != current_title:
                boost += 0.03
            # slight novelty boost for unseen books
            if m["book_id"] not in seen_books:
                boost += 0.01
            c["diversity_score"] = c["score"] + boost

        candidates.sort(key=lambda c: c["diversity_score"], reverse=True)
        return candidates[:top_k]

    def get_random_chunk(self) -> dict:
        rid = int(np.random.choice(self.rowids))
        return self.meta[rid]

    def get_chunk_by_id(self, chunk_id: str) -> Optional[dict]:
        for rid, m in self.meta.items():
            if m["chunk_id"] == chunk_id:
                return m
        return None

    def close(self):
        self.conn.close()


def ollama_generate(prompt: str, model: str = GEN_MODEL, timeout: int = 120, max_tokens: int = 2048) -> str:
    """Call Muse Glimmer (OpenAI-compatible chat completions) and return stripped text.

    Muse Glimmer is a reasoning model: it emits reasoning_content first, then
    the final answer in content. max_tokens must be large enough for both.
    """
    try:
        resp = requests.post(
            OLLAMA_GEN_URL,
            json={"model": model, "messages": [{"role": "user", "content": prompt}], "max_tokens": max_tokens},
            timeout=timeout,
        )
    except requests.exceptions.ConnectionError as e:
        raise RuntimeError(f"Cannot connect to Muse Glimmer at {OLLAMA_GEN_URL} ({e})")
    resp.raise_for_status()
    data = resp.json()
    # OpenAI-compatible response: choices[0].message.content
    choices = data.get("choices") or []
    if not choices or "message" not in choices[0]:
        raise RuntimeError(f"Muse Glimmer response missing choices[0].message: {str(data)[:200]}")
    return choices[0]["message"]["content"].strip()


def fast_generate(prompt: str, model: str = THEME_MODEL, timeout: int = THEME_TIMEOUT) -> str:
    """Call Ollama's native chat endpoint with thinking disabled.

    Used for the high-frequency, low-complexity calls (theme extraction).
    Returns the assistant's content text.
    """
    resp = requests.post(
        OLLAMA_CHAT_URL,
        json={
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "stream": False,
            "think": False,
        },
        timeout=timeout,
    )
    resp.raise_for_status()
    data = resp.json()
    message = data.get("message") or {}
    content = (message.get("content") or "").strip()
    if not content:
        raise RuntimeError(f"Ollama chat response missing message.content: {str(data)[:200]}")
    return content


def extract_themes(passage_text: str) -> list[str]:
    """Use a lightweight local LLM to extract 3-5 themes as a JSON-like list."""
    prompt = (
        "List 3 to 5 key themes, topics, or concepts in the following passage. "
        "Return only a JSON array of short phrases (no markdown, no explanation).\n\n"
        f"Passage:\n{passage_text[:1200]}\n\n"
        "Themes:"
    )
    try:
        if THEME_MODEL:
            raw = fast_generate(prompt)
        else:
            raw = ollama_generate(prompt, timeout=90)
    except Exception as e:
        print(f"[warning] theme extraction failed: {e}", file=sys.stderr)
        return []
    # Try to parse JSON array.
    m = re.search(r"\[.*?\]", raw, re.DOTALL)
    if m:
        try:
            arr = json.loads(m.group(0))
            if isinstance(arr, list):
                return [str(x).strip().lower() for x in arr if str(x).strip()][:5]
        except json.JSONDecodeError:
            pass
    # Fallback: split by commas or newlines.
    #
    # The `.lower("", x)` here was a typo: str.lower() takes no arguments, so
    # this raised "str.lower() takes no arguments (2 given)" whenever the
    # model replied with something that was not a JSON array. The path is
    # only reached when the JSON parse fails, so it hid until a jump
    # produced non-array output. It made the whole pensive session die at
    # the first such jump (Loom Pensive Session cron, 2026-12-15).
    items = re.split(r"[,\n]", raw)
    themes = [re.sub(r'^[-\d.\s"\']+', "", x).strip().lower() for x in items]
    themes = [t for t in themes if t and len(t) > 2][:5]
    return themes


def generate_bridge(passage_a: dict, passage_b: dict, themes: list[str]) -> str:
    """Generate a 2-3 sentence bridge note between two passages."""
    excerpt_a = passage_a["text"][:700]
    excerpt_b = passage_b["text"][:700]
    prompt = (
        "In 2-3 sentences, articulate the conceptual bridge between these two passages. "
        "What theme, image, structure, or idea connects them across their different contexts? "
        "Be specific but concise.\n\n"
        f"Passage A ({passage_a['title']} / {passage_a['author']}):\n{excerpt_a}\n\n"
        f"Passage B ({passage_b['title']} / {passage_b['author']}):\n{excerpt_b}\n\n"
        "Bridge:"
    )
    try:
        return ollama_generate(prompt, timeout=120)
    except Exception as e:
        print(f"[warning] bridge generation failed: {e}", file=sys.stderr)
        theme1 = themes[0] if themes else "shared resonance"
        theme2 = themes[1] if len(themes) > 1 else "contrasting context"
        return (
            f"Both passages share a current of {theme1} despite arising from different books "
            f"and concerns ({theme2} surfaces in each, differently shaped)."
        )


def find_previous_final_chunk_id(output_dir: Path) -> Optional[str]:
    """Find the most recent pensive report and extract its final chunk_id."""
    if not output_dir.exists():
        return None
    files = sorted(output_dir.glob("*.md"), reverse=True)
    for f in files:
        try:
            text = f.read_text(encoding="utf-8")
            # Look for final_chunk in frontmatter or last Jump's To chunk_id.
            m = re.search(r"final_chunk:\s*\"([^\"]+)\"", text)
            if m:
                return m.group(1)
            # Fallback: last **To** line with chunk_id.
            m = re.search(r"\*\*To\*\*: .*?`chunk_id:([^`]+)`", text)
            if m:
                return m.group(1)
        except Exception:
            continue
    return None


def count_words(text: str) -> int:
    return len(re.findall(r"\b\w+\b", text))


def format_meta(passage: dict) -> str:
    title = passage.get("title") or "Untitled"
    author = passage.get("author") or "Unknown"
    chapter = passage.get("chapter") or ""
    chunk_id = passage.get("chunk_id") or ""
    parts = [f"*{title}* / {author}"]
    if chapter:
        parts.append(f" / {chapter}")
    line = "".join(parts)
    if chunk_id:
        line += f" `chunk_id:{chunk_id}`"
    return line


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Pensive Mode lateral discovery for The Loom ebook corpus.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="Examples:\n"
        "  pensive.py --jumps 20 --seed random\n"
        "  pensive.py --jumps 10 --seed previous\n"
        "  pensive.py --jumps 5 --seed 25_000042 --output pensive/test.md\n",
    )
    parser.add_argument(
        "--jumps",
        type=int,
        default=DEFAULT_JUMPS,
        help=f"Number of lateral jumps per session (default: {DEFAULT_JUMPS}).",
    )
    parser.add_argument(
        "--seed",
        type=str,
        default="random",
        help="Seed strategy: random, recent, previous, or explicit chunk_id.",
    )
    parser.add_argument(
        "--output",
        type=str,
        default=None,
        help="Output report path (default: pensive/YYYY-MM-DD.md).",
    )
    parser.add_argument(
        "--word-cap",
        type=int,
        default=DEFAULT_WORD_CAP,
        help=f"Approximate maximum report word count (default: {DEFAULT_WORD_CAP}).",
    )
    parser.add_argument(
        "--excerpt",
        type=int,
        default=DEFAULT_EXCERPT,
        help=f"Character length of passage excerpts (default: {DEFAULT_EXCERPT}).",
    )
    parser.add_argument(
        "--model",
        type=str,
        default=GEN_MODEL,
        help=f"Ollama generation model (default: {GEN_MODEL}).",
    )
    parser.add_argument(
        "--log",
        action="store_true",
        help=f"Append a short status line to {CRON_LOG}.",
    )
    return parser


def choose_seed_chunk(index: PensiveIndex, seed_arg: str) -> dict:
    if seed_arg == "random":
        return index.get_random_chunk()
    if seed_arg == "previous":
        prev = find_previous_final_chunk_id(PENSIVE_DIR)
        if prev:
            chunk = index.get_chunk_by_id(prev)
            if chunk:
                return chunk
        print("[warning] no previous final chunk found; falling back to random", file=sys.stderr)
        return index.get_random_chunk()
    if seed_arg == "recent":
        # Approximate: random for now; future can track recent queries.
        print("[info] 'recent' seed not yet tracked; using random fallback", file=sys.stderr)
        return index.get_random_chunk()
    # Explicit chunk_id
    chunk = index.get_chunk_by_id(seed_arg)
    if chunk:
        return chunk
    print(f"[warning] chunk_id {seed_arg} not found; falling back to random", file=sys.stderr)
    return index.get_random_chunk()


def run_session(args) -> Path:
    if not DB_PATH.exists():
        raise RuntimeError(f"Index not found: {DB_PATH}")

    PENSIVE_DIR.mkdir(parents=True, exist_ok=True)
    output_path = Path(args.output) if args.output else PENSIVE_DIR / f"{date.today().isoformat()}.md"
    output_path.parent.mkdir(parents=True, exist_ok=True)

    index = PensiveIndex(DB_PATH)
    try:
        seed_chunk = choose_seed_chunk(index, args.seed)

        session_id = datetime.utcnow().strftime("pensive-%Y%m%d-%H%M%S")
        visited_books: set[str] = set()
        visited_rowids: set[int] = set()
        visited_works: set[tuple[str, str]] = set()
        jumps_data: list[dict] = []

        # Write frontmatter incrementally to disk.
        frontmatter = (
            "---\n"
            f"date: {date.today().isoformat()}\n"
            f"session: {session_id}\n"
            f"jumps: {args.jumps}\n"
            f"seed_chunk: {seed_chunk['chunk_id']}\n"
            f"seed_book: \"{seed_chunk['title']} / {seed_chunk['author']}\"\n"
            f"model: {args.model}\n"
            "total_words: ~0\n"
            "final_chunk: \"\"\n"
            "---\n\n"
            f"# Pensive Surfacing — {date.today().isoformat()}\n\n"
        )
        output_path.write_text(frontmatter, encoding="utf-8")

        current = seed_chunk
        visited_books.add(current["book_id"])
        visited_rowids.add(current["rowid"])
        visited_works.add((current.get("title") or "", current.get("author") or ""))

        for jump_num in range(1, args.jumps + 1):
            print(f"[jump {jump_num}/{args.jumps}] from {current['chunk_id']}", file=sys.stderr)

            # 3. Identify signature
            themes = extract_themes(current["text"])
            if not themes:
                themes = ["theme"]

            # Compose query: themes + excerpt for embedding-based jump.
            query_text = ", ".join(themes) + "\n" + current["text"][:600]
            qvec = index.embed_text(query_text)

            # 4. Lateral jump with diversity constraints.
            candidates = index.nearest_neighbors(
                qvec,
                exclude_books=visited_books,
                exclude_rowids=visited_rowids,
                current_book_id=current["book_id"],
                current_author=current["author"],
                current_title=current["title"],
                visited_works=visited_works,
                top_k=30,
            )

            fallback = False
            if not candidates:
                # Fallback 1: relax work exclusion but still forbid same book.
                fallback = True
                candidates = index.nearest_neighbors(
                    qvec,
                    exclude_rowids=visited_rowids,
                    current_book_id=current["book_id"],
                    current_author=current["author"],
                    current_title=current["title"],
                    top_k=30,
                )
            if not candidates:
                # Fallback 2: pure random different book.
                fallback = True
                for _ in range(100):
                    rid = int(np.random.choice(index.rowids))
                    m = index.meta[rid]
                    if m["book_id"] != current["book_id"]:
                        candidates = [{"rid": rid, "score": 0.0, "diversity_score": 0.0, "meta": m}]
                        break
            if not candidates:
                raise RuntimeError(f"Could not find any diverse candidate at jump {jump_num}")

            chosen = candidates[0]
            next_chunk = chosen["meta"]

            # 6. Bridge note
            bridge = generate_bridge(current, next_chunk, themes)

            jump_record = {
                "jump": jump_num,
                "from": current,
                "to": next_chunk,
                "themes": themes,
                "score": chosen["score"],
                "diversity_score": chosen.get("diversity_score", chosen["score"]),
                "fallback": fallback,
                "bridge": bridge,
            }
            jumps_data.append(jump_record)

            # Write this jump incrementally.
            excerpt_from = current["text"][: args.excerpt].replace("\n", " ").strip()
            excerpt_to = next_chunk["text"][: args.excerpt].replace("\n", " ").strip()
            fallback_note = "\n*Fallback jump: diversity constraint relaxed to avoid deadlock.*\n" if fallback else ""
            section = (
                f"## Jump {jump_num}\n\n"
                f"**From**: {format_meta(current)}\n"
                f"> {excerpt_from}\n\n"
                f"**Themes identified**: {', '.join(themes)}\n\n"
                f"**To**: {format_meta(next_chunk)}  "
                f"_(similarity {chosen['score']:.4f})_\n"
                f"> {excerpt_to}\n\n"
                f"**Bridge**: {bridge}\n"
                f"{fallback_note}"
                "---\n\n"
            )
            with output_path.open("a", encoding="utf-8") as f:
                f.write(section)

            # Advance state
            visited_books.add(next_chunk["book_id"])
            visited_rowids.add(next_chunk["rowid"])
            visited_works.add((next_chunk.get("title") or "", next_chunk.get("author") or ""))
            current = next_chunk

            # Word-count check with headroom.
            current_words = count_words(output_path.read_text(encoding="utf-8"))
            if current_words >= args.word_cap - WORD_BUFFER_HEADROOM:
                print(
                    f"[info] approaching word cap ({current_words}/{args.word_cap}); stopping early",
                    file=sys.stderr,
                )
                break

        # Session summary
        books_visited = sorted({j["from"]["title"] for j in jumps_data} | {j["to"]["title"] for j in jumps_data})
        authors_visited = sorted({j["from"]["author"] for j in jumps_data} | {j["to"]["author"] for j in jumps_data})
        # Top bridges by score.
        top = sorted(jumps_data, key=lambda j: j["diversity_score"], reverse=True)[:3]
        summary = (
            "## Session Summary\n\n"
            f"- Jumps completed: {len(jumps_data)}\n"
            f"- Unique books visited: {len(books_visited)}\n"
            f"- Unique authors visited: {len(authors_visited)}\n"
            f"- Final chunk: `{current['chunk_id']}`\n"
            f"- Books visited: {', '.join(books_visited[:12])}{'...' if len(books_visited) > 12 else ''}\n\n"
            "### Strongest connections\n\n"
        )
        for j in top:
            summary += (
                f"- **Jump {j['jump']}**: {j['from']['title']} → {j['to']['title']} "
                f"(score {j['diversity_score']:.4f}) — {j['bridge'][:180]}{'...' if len(j['bridge']) > 180 else ''}\n"
            )

        with output_path.open("a", encoding="utf-8") as f:
            f.write(summary)

        final_text = output_path.read_text(encoding="utf-8")
        total_words = count_words(final_text)
        final_text = final_text.replace("total_words: ~0", f"total_words: ~{total_words}")
        final_text = final_text.replace('final_chunk: ""', f"final_chunk: \"{current['chunk_id']}\"")
        output_path.write_text(final_text, encoding="utf-8")

        if args.log:
            with CRON_LOG.open("a", encoding="utf-8") as f:
                f.write(f"--- {datetime.utcnow().isoformat()}Z Pensive session {session_id} done: {len(jumps_data)} jumps, {total_words} words ---\n")

        return output_path
    finally:
        index.close()


def main():
    parser = build_parser()
    args = parser.parse_args()
    try:
        out = run_session(args)
        print(str(out))
    except Exception as e:
        print(f"Pensive session failed: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
