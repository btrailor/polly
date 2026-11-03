# Codemap — Follow-up Work

Tracking items from the codemap prototype. Each has a workboard card on the `syntaxis` board, linked as a child of the completed prototype card (`0308a812`).

## Enhancement cards (created)

| # | Item | Card ID | Priority |
|---|------|---------|----------|
| 1 | Call graph extraction (needs tree-sitter or clang frontend) | `71468082` | normal |
| 2 | Multi-language signature extraction (Lua, Python, Rust, Go) | `68fc0bb9` | ✅ done |
| 3 | Path-aware include resolution (same-name headers in different dirs) | `077f98c8` | low |

## Already tracked (existing cards)

| # | Item | Card ID | Status |
|---|------|---------|--------|
| 4 | Context budgets: per-domain injection token allocation | `15be744d` | backlog |
| 5 | Syntaxis SPEC v2: document the full tool suite | `2c9221d1` | todo |

Item 4 covers the OpenClaw injection pipeline integration — how much context to allocate to codemaps per domain. Item 5 will document codemaps as part of the Syntaxis tool suite.

## Not yet carded (minor / future)

_(All items now have cards — see tables above.)_

## Done

| # | Item | Date |
|---|------|------|
| ✅ | Codemap generator (`codemap.sh`) | 2026-08-10 |
| ✅ | Prototype on aleph codebase (1244 files, ~12.5K tokens full / ~4.7K compact) | 2026-08-10 |
| ✅ | README with usage and design docs | 2026-08-10 |
| ✅ | Sample output (`sample-aleph-codemap.md`) | 2026-08-10 |
| ✅ | Multi-language signature extraction (Lua, Python, JS/TS, Rust, Go) | 2026-08-10 |
| ✅ | Call graph extraction (clang AST) | 2026-08-10 |
| ✅ | Path-aware include resolution | 2026-08-10 |
| ✅ | OpenClaw injection pipeline integration | 2026-08-12 |
| ✅ | Section-based output (`--sections` flag) | 2026-08-13 |

## OpenClaw Integration (completed 2026-08-12)

Delivered:
- `codemap-inject.sh` — cache management + invalidation + injection output
- `codemap-register.sh` — register new codebases in the registry
- `~/.openclaw/codemaps/registry.json` — codebase registry with config
- `~/.openclaw/codemaps/aleph.md` — cached codemap for aleph (25KB, ~6.4K tokens compact)
- `codemap-injection` skill — Skill Workshop proposal for triggering codemap loading
- AGENTS.md § Codemap Protocol — documented procedure for all agents
- README.md updated with integration architecture docs

## Remaining work (tracked on workboard)

| # | Item | Card ID | Priority |
|---|------|---------|----------|
| 9 | ~~Section-based output (`--sections` flag)~~ | `691657fd` | ✅ done |
| 10 | ~~Diff mode (show what changed since last codemap)~~ | `16c28486` | ✅ done |
| 11 | Register norns codebase + run prototype | `199ef9fb` | low |
| 12 | Diff: call graph delta (function-level call changes) | `4b37c8ec` | low |
| 13 | Diff: file-level diff for non-git codebases (sidecar) | `a0a984ec` | low |

Items 12–13 are children of the completed diff mode card (`16c28486`).

Note: The `codemap-injection` skill was applied on 2026-08-12. Full-mode codemap for complex refactoring is available via per-codebase `mode: "full"` in `registry.json` — no separate card needed.