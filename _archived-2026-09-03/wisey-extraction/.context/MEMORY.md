# Wisey Extraction — Memory

## Decisions
- Two extraction paths documented: Charles Proxy (network) and iMazing (filesystem/backup).

## Constraints
- iOS app extraction requires macOS + Charles Proxy and/or iMazing license.
- Certificate pinning or encrypted traffic may block Charles Proxy method.

## Reusable Patterns
- Proxy setup → capture traffic → identify endpoints → export data.
- Backup extraction → decrypt/inspect app container → extract databases/files.

## Tooling & Environment
- Workspace root: `~/.openclaw/workspace/projects/wisey-extraction/`
- Tools: Charles Proxy, iMazing

## Notes
- Session ledger in `ledger/history.jsonl` and `ledger/stats.json`.
