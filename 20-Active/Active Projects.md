# Active Projects

> **Auto-generated** from .context/STATE.md files.
> **Do not edit manually** — run `node scripts/update-active-projects.js` or wait for cron.
> **Last updated**: 2026-12-16 12:45 EDT

## 🔥 Currently Active (1)

### ⚡ The Loom

- **Status**: 🔥 active
- **Last worked**: 2026-12-12 (4 days ago)
- **Description**: Project State: The Loom
- **Next action**: Area 6: Build `riff.py` — daily story generation pipeline
- **State file**: [`the-loom/.context/STATE.md`](/Users/brettgershon/.openclaw/workspace/projects/the-loom/.context/STATE.md)

## 🛑 Stalled (1)

_These projects haven't seen work in 8–90 days. Consider reviving or parking them._

- **Factory** — last worked 2026-10-27 (50d). No blocker recorded.

---

## How This Works

1. Each project in `projects/<name>/` has a `.context/STATE.md` (legacy `PROJECT_STATE.md` is supported as a redirect)
2. This script reads them, extracts frontmatter + status
3. Projects are sorted by status (active → stalled → on-deck → dormant → complete)
4. Within each status, projects sort by recency (most recently worked first)
5. A cron job updates this file daily at 07:45 EDT

## Project State Frontmatter Schema

```yaml
---
name: "Human-readable Name"
status: active | on-deck | stalled | dormant | complete
last_worked: YYYY-MM-DD
momentum: high | medium | low | stalled
next_session: YYYY-MM-DD
review_by: YYYY-MM-DD
blocked_by: "Description or null"
---
```
