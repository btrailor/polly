"""Polly vault tools — handlers and schemas for Obsidian vault queries.

All tools wrap the local Knowledge Skill API (http://127.0.0.1:4201),
which provides FAISS + SQLite semantic retrieval over the vault.
"""

from __future__ import annotations

import json
import logging
import urllib.request
import urllib.error
from typing import Any, Dict, Optional

from tools.registry import tool_error, tool_result

logger = logging.getLogger(__name__)

# Knowledge Skill API endpoint
_API_BASE = "http://127.0.0.1:4201"
_TIMEOUT = 30  # seconds

# Common schema string type
_STRING = {"type": "string"}


# ---------------------------------------------------------------------------
# Availability check
# ---------------------------------------------------------------------------

def _check_vault_available() -> bool:
    """Return True when the Knowledge Skill API is reachable."""
    try:
        req = urllib.request.Request(f"{_API_BASE}/health", method="GET")
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status == 200
    except Exception:
        return False


# ---------------------------------------------------------------------------
# HTTP helper
# ---------------------------------------------------------------------------

def _api_get(path: str) -> Dict[str, Any]:
    """GET request to the Knowledge Skill API."""
    url = f"{_API_BASE}{path}"
    try:
        req = urllib.request.Request(url, method="GET")
        with urllib.request.urlopen(req, timeout=_TIMEOUT) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Knowledge Skill API unreachable: {exc}")
    except Exception as exc:
        raise RuntimeError(f"Knowledge Skill API error: {exc}")


def _api_post(path: str, body: dict) -> Dict[str, Any]:
    """POST request to the Knowledge Skill API."""
    url = f"{_API_BASE}{path}"
    try:
        data = json.dumps(body).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=_TIMEOUT) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Knowledge Skill API unreachable: {exc}")
    except Exception as exc:
        raise RuntimeError(f"Knowledge Skill API error: {exc}")


# ---------------------------------------------------------------------------
# Tool: vault_search
# ---------------------------------------------------------------------------

VAULT_SEARCH_SCHEMA = {
    "name": "vault_search",
    "description": (
        "Search the Polly Obsidian vault semantically — by topic, meaning, or concept, "
        "not just keywords. Returns ranked chunks with relevance scores and retrieval "
        "tiers (DIRECT ≥0.75, ADJACENT 0.45–0.75, ABSENT <0.45). "
        "Use when the user asks about their own notes, projects, decisions, or anything "
        "stored in the vault."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "Natural language query — what topic or concept to search for.",
            },
            "top_k": {
                "type": "integer",
                "description": "Maximum number of results to return. Default 10.",
                "default": 10,
            },
            "include_adjacent": {
                "type": "boolean",
                "description": "Include ADJACENT tier results (score 0.45–0.75). Default true.",
                "default": True,
            },
        },
        "required": ["query"],
    },
}


def _handle_vault_search(args: dict, **kw) -> str:
    """Handle vault_search tool calls."""
    query = args.get("query", "").strip()
    if not query:
        return tool_error("vault_search requires a 'query' parameter")

    top_k = args.get("top_k", 10)
    include_adjacent = args.get("include_adjacent", True)

    try:
        result = _api_post("/search", {
            "query": query,
            "top_k": int(top_k),
            "include_adjacent": bool(include_adjacent),
        })
    except RuntimeError as exc:
        return tool_error(str(exc))

    # Format results for the model
    results = result.get("results", [])
    if not results:
        return tool_result({
            "success": True,
            "count": 0,
            "message": f"No vault content found for query: '{query}'",
            "results": [],
        })

    # Truncate text chunks to keep context manageable
    MAX_TEXT = 500
    formatted = []
    for r in results:
        text = r.get("text", "")
        if len(text) > MAX_TEXT:
            text = text[:MAX_TEXT] + "…"
        formatted.append({
            "title": r.get("title", ""),
            "section": r.get("section", ""),
            "path": r.get("rel_path", ""),
            "domain": r.get("domain", ""),
            "score": r.get("score", 0),
            "tier": r.get("retrieval_tier", ""),
            "text": text,
        })

    return tool_result({
        "success": True,
        "count": len(formatted),
        "query": query,
        "results": formatted,
    })


# ---------------------------------------------------------------------------
# Tool: vault_graph
# ---------------------------------------------------------------------------

VAULT_GRAPH_SCHEMA = {
    "name": "vault_graph",
    "description": (
        "Traverse the wikilink graph from a starting note in the Polly Obsidian vault. "
        "Returns connected notes and their relationships. Useful for exploring how "
        "concepts connect across the vault."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "note_path": {
                "type": "string",
                "description": "Relative path or title of the starting note (e.g. '05-Grids/Polly Vision').",
            },
            "depth": {
                "type": "integer",
                "description": "Graph traversal depth (1–3). Default 1.",
                "default": 1,
            },
        },
        "required": ["note_path"],
    },
}


def _handle_vault_graph(args: dict, **kw) -> str:
    """Handle vault_graph tool calls."""
    note_path = args.get("note_path", "").strip()
    if not note_path:
        return tool_error("vault_graph requires a 'note_path' parameter")

    depth = args.get("depth", 1)
    depth = max(1, min(3, int(depth)))

    try:
        result = _api_post("/graph", {
            "note_path": note_path,
            "depth": depth,
        })
    except RuntimeError as exc:
        return tool_error(str(exc))

    return tool_result({
        "success": True,
        "nodes": result.get("nodes", []),
        "edges": result.get("edges", []),
        "note_count": result.get("note_count", 0),
    })


# ---------------------------------------------------------------------------
# Tool: vault_health
# ---------------------------------------------------------------------------

VAULT_HEALTH_SCHEMA = {
    "name": "vault_health",
    "description": (
        "Check the health and statistics of the vault indexer. Returns note count, "
        "chunk count, and last indexed timestamp."
    ),
    "parameters": {
        "type": "object",
        "properties": {},
    },
}


def _handle_vault_health(args: dict, **kw) -> str:
    """Handle vault_health tool calls."""
    try:
        result = _api_get("/health")
    except RuntimeError as exc:
        return tool_error(str(exc))

    return tool_result({
        "success": True,
        "status": result.get("status", "unknown"),
        "collections": result.get("collections", []),
        "default_collection": result.get("default_collection", ""),
    })