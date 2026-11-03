# Polly / OpenClaw

## Purpose
Polly framework and OpenClaw infrastructure configuration.

## Quick Start
- Workspace root: `~/.openclaw/workspace/projects/polly/`
- Setup log: `POLLY_WORKSPACE.md`
- Router spec: `POLLY_ROUTER_SPEC.md`
- Team roster: `TEAM_ROSTER.md`
- Kanban: `kanban.json`
- Recent audit: `POLLY_SETUP_AUDIT_FOR_CLAUDE_FABLE.md`

## Conventions
- All agent-facing context lives in `.context/`.
- Update `.context/STATE.md` after each setup or infrastructure session.
- Keep `.context/MEMORY.md` focused on durable routing, skill, and write-path decisions.

## Open Questions
- Which audit findings are blockers vs. nice-to-have?
- How should subagents discover and invoke design engines safely?
