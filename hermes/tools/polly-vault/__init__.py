"""Polly Vault plugin — semantic search over the Obsidian vault.

Registers three tools into the ``polly_vault`` toolset:
  - vault_search    → semantic search by topic/meaning
  - vault_graph     → traverse wikilink graph from a note
  - vault_health    → check indexer health and stats

All tools call the local Knowledge Skill API at http://127.0.0.1:4201.
No external API keys or cloud services needed.
"""

from __future__ import annotations

from .tools import (
    VAULT_GRAPH_SCHEMA,
    VAULT_HEALTH_SCHEMA,
    VAULT_SEARCH_SCHEMA,
    _handle_vault_graph,
    _handle_vault_health,
    _handle_vault_search,
    _check_vault_available,
)


_TOOLS = (
    ("vault_search", VAULT_SEARCH_SCHEMA, _handle_vault_search, "🔍"),
    ("vault_graph",  VAULT_GRAPH_SCHEMA,  _handle_vault_graph,  "🕸️"),
    ("vault_health", VAULT_HEALTH_SCHEMA, _handle_vault_health, "❤️"),
)


def register(ctx) -> None:
    """Register all Polly vault tools. Called once by the plugin loader."""
    for name, schema, handler, emoji in _TOOLS:
        ctx.register_tool(
            name=name,
            toolset="polly_vault",
            schema=schema,
            handler=handler,
            check_fn=_check_vault_available,
            emoji=emoji,
        )