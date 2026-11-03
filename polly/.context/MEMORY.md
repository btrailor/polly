# Polly / OpenClaw — Memory

## Decisions
- Polly workspace root: `/Users/brettgershon/.openclaw/workspace/`
- Obsidian CLI integration configured; vault path: `/Volumes/polly-workspace/vault`
- Router spec defines routing rules for agents and personas.
- Design engine discoverability improved with canonical wrapper at `design/engines/flyer/`.
- Shared palette registry (`PALETTE_REGISTRY.js`) created for 7 sensibilities.

## Constraints
- Subagent tool availability varies by runtime/skill configuration.
- Write paths to iCloud, NAS vault, and local workspace must be respected.

## Reusable Patterns
- Setup audit → kanban update → implementation → verification.
- Canonical engine wrapper + manifest → agent instructions in `SENSIBILITY.md`.

## Tooling & Environment
- Workspace root: `~/.openclaw/workspace/projects/polly/`
- Vault: `/Volumes/polly-workspace/vault`
- NAS source: `/volume2/polly-workspace/vault`

## Notes
- Recent audit `POLLY_SETUP_AUDIT_FOR_CLAUDE_FABLE.md` found setup issues to resolve.
- Session ledger in `kanban.json`.
