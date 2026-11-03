"""Polly web tools — local-first web search and page fetch.

web_search: Uses the ddgs package for DuckDuckGo search (no API key required)
web_fetch:  Fetch a URL and extract readable text using requests + html.parser

No cloud API keys required. Uses ddgs (already in Hermes venv) and requests.
"""

from __future__ import annotations

import json
import logging
import re
import urllib.parse
from html.parser import HTMLParser
from typing import Any, Dict, List, Optional

import requests

from tools.registry import tool_error, tool_result

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

_REQUEST_TIMEOUT = 20  # seconds
_MAX_FETCH_CHARS = 5000  # truncate page content for web_fetch
_MAX_SEARCH_RESULTS = 20  # hard cap on search results
_USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/125.0.0.0 Safari/537.36"
)


# ---------------------------------------------------------------------------
# Availability check
# ---------------------------------------------------------------------------

def _check_web_available() -> bool:
    """Return True when the ddgs package is importable and network works."""
    try:
        import ddgs  # noqa: F401
        return True
    except ImportError:
        return False


# ---------------------------------------------------------------------------
# HTML text extractor (stdlib HTMLParser)
# ---------------------------------------------------------------------------

class _TextExtractor(HTMLParser):
    """Extract readable text from an HTML page, skipping non-content tags."""

    SKIP_TAGS = {"script", "style", "noscript", "nav", "footer", "header",
                 "aside", "form", "iframe", "svg"}

    def __init__(self):
        super().__init__()
        self._skip_depth = 0
        self._text_parts: List[str] = []

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP_TAGS:
            self._skip_depth += 1

    def handle_endtag(self, tag):
        if tag in self.SKIP_TAGS and self._skip_depth > 0:
            self._skip_depth -= 1

    def handle_data(self, data):
        if self._skip_depth > 0:
            return
        text = data.strip()
        if text:
            self._text_parts.append(text)

    def get_text(self) -> str:
        text = "\n".join(self._text_parts)
        # Collapse excessive whitespace
        text = re.sub(r"\n{3,}", "\n\n", text)
        text = re.sub(r"[ \t]{2,}", " ", text)
        return text.strip()


def _extract_title(html: str) -> str:
    """Extract the page title from HTML using regex."""
    match = re.search(r"<title[^>]*>(.*?)</title>", html, re.IGNORECASE | re.DOTALL)
    if match:
        return match.group(1).strip()
    return ""


# ---------------------------------------------------------------------------
# Tool: web_search
# ---------------------------------------------------------------------------

WEB_SEARCH_SCHEMA = {
    "name": "web_search",
    "description": (
        "Search the web using DuckDuckGo — no API key required. "
        "Returns titles, URLs, and snippets for each result. "
        "Use for looking up current information, documentation, or any web content."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "The search query.",
            },
            "limit": {
                "type": "integer",
                "description": "Maximum number of results to return. Default 5.",
                "default": 5,
            },
        },
        "required": ["query"],
    },
}


def _handle_web_search(args: dict, **kw) -> str:
    """Handle web_search tool calls using the ddgs package."""
    query = args.get("query", "").strip()
    if not query:
        return tool_error("web_search requires a 'query' parameter")

    limit = args.get("limit", 5)
    limit = max(1, min(_MAX_SEARCH_RESULTS, int(limit)))

    try:
        from ddgs import DDGS
    except ImportError as exc:
        return tool_error(f"ddgs package not available: {exc}")

    try:
        with DDGS() as ddgs:
            raw_results = list(ddgs.text(query, max_results=limit))
    except Exception as exc:
        logger.error("DuckDuckGo search failed: %s", exc)
        return tool_error(f"Web search failed: {exc}")

    if not raw_results:
        return tool_result({
            "success": True,
            "count": 0,
            "query": query,
            "message": f"No results found for: '{query}'",
            "results": [],
        })

    # Normalize results — ddgs returns 'href' for URL, 'body' for snippet
    results = []
    for r in raw_results:
        results.append({
            "title": r.get("title", ""),
            "url": r.get("href", r.get("url", "")),
            "snippet": r.get("body", r.get("snippet", "")),
        })

    return tool_result({
        "success": True,
        "count": len(results),
        "query": query,
        "results": results,
    })


# ---------------------------------------------------------------------------
# Tool: web_fetch
# ---------------------------------------------------------------------------

WEB_FETCH_SCHEMA = {
    "name": "web_fetch",
    "description": (
        "Fetch a web page and extract readable text content. "
        "Returns the first ~5000 characters of cleaned text with HTML tags removed. "
        "Use to read the content of a specific URL found via web_search or provided by the user."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "url": {
                "type": "string",
                "description": "The URL to fetch.",
            },
            "max_chars": {
                "type": "integer",
                "description": "Maximum characters to return. Default 5000.",
                "default": 5000,
            },
        },
        "required": ["url"],
    },
}


def _extract_text(html: str, max_chars: int) -> str:
    """Extract readable text from HTML, removing scripts, styles, and tags."""
    extractor = _TextExtractor()
    try:
        extractor.feed(html)
    except Exception as exc:
        logger.warning("HTML text extraction error: %s", exc)
    text = extractor.get_text()

    if len(text) > max_chars:
        text = text[:max_chars] + "\n\n[... content truncated]"
    return text


def _handle_web_fetch(args: dict, **kw) -> str:
    """Handle web_fetch tool calls."""
    url = args.get("url", "").strip()
    if not url:
        return tool_error("web_fetch requires a 'url' parameter")

    # Normalize URL
    if not url.startswith(("http://", "https://")):
        url = "https://" + url

    max_chars = args.get("max_chars", _MAX_FETCH_CHARS)
    max_chars = max(500, min(50000, int(max_chars)))

    try:
        resp = requests.get(
            url,
            headers={"User-Agent": _USER_AGENT},
            timeout=_REQUEST_TIMEOUT,
            allow_redirects=True,
        )
        resp.raise_for_status()
    except requests.RequestException as exc:
        logger.error("Web fetch failed for %s: %s", url, exc)
        return tool_error(f"Failed to fetch {url}: {exc}")

    # Check content type
    content_type = resp.headers.get("Content-Type", "")
    if "text/html" not in content_type and "text/plain" not in content_type and "application/xml" not in content_type:
        return tool_result({
            "success": False,
            "url": url,
            "message": f"Unsupported content type: {content_type}. Only HTML and text pages are supported.",
        })

    text = _extract_text(resp.text, max_chars)

    if not text:
        return tool_result({
            "success": False,
            "url": url,
            "message": "No readable text content found on this page.",
        })

    return tool_result({
        "success": True,
        "url": url,
        "title": _extract_title(resp.text),
        "content": text,
        "content_length": len(text),
    })