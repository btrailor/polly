"""Polly Web plugin — local-first web search and page fetch.

Registers two tools into the ``polly_web`` toolset:
  - web_search  → DuckDuckGo HTML scraping (no API key needed)
  - web_fetch   → fetch a URL and extract readable text

No external API keys or cloud services required.
"""

from __future__ import annotations

from .tools import (
    WEB_SEARCH_SCHEMA,
    WEB_FETCH_SCHEMA,
    _handle_web_search,
    _handle_web_fetch,
    _check_web_available,
)


_TOOLS = (
    ("web_search", WEB_SEARCH_SCHEMA, _handle_web_search, "🔍"),
    ("web_fetch",  WEB_FETCH_SCHEMA,  _handle_web_fetch,  "🌐"),
)


def register(ctx) -> None:
    """Register all Polly web tools. Called once by the plugin loader."""
    for name, schema, handler, emoji in _TOOLS:
        ctx.register_tool(
            name=name,
            toolset="polly_web",
            schema=schema,
            handler=handler,
            check_fn=_check_web_available,
            emoji=emoji,
        )