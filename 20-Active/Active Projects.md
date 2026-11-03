# Active Projects

> **Auto-generated** from .context/STATE.md files.
> **Do not edit manually** — run `node scripts/update-active-projects.js` or wait for cron.
> **Last updated**: 2026-10-03 11:45 EDT

## 🔥 Currently Active (0)

_No projects currently active. Time to pick something up or start something new._

## 🛑 Stalled (2)

_These projects haven't seen work in 8–90 days. Consider reviving or parking them._

- **The Underlight** — last worked 2026-08-08 (56d). No blocker recorded.
- **Output Engines** — last worked 2026-08-02 (62d). No blocker recorded.

## ⏳ On Deck (from state files) (1)

_Projects with `status: on-deck` in their .context/STATE.md. They'll appear here until activated._

- **The Loom** — review by not set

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
