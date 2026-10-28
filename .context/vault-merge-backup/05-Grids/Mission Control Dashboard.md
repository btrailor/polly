---
title: "Mission Control Dashboard"
created: 2026-08-17
updated: 2026-08-17
domain: grids
stage: knowledge
mutable: true
as-of: 2026-08-17
tags:
  - infrastructure
  - dashboard
  - openclaw
  - nextjs
  - systems
  - tools
  - map
aliases:
  - "Mission Control"
  - "Polly dashboard"
status: active
---

# Mission Control Dashboard

*Next.js server-mode application running on Mac Studio that surfaces workboard cards, skill proposals, project documents, and infrastructure health in a phone-first interface.*

---

## Overview

Mission Control is the primary workspace dashboard for managing AI-assisted projects. It replaced an earlier infrastructure-monitoring grid (17 flat widgets) with a three-tab interface oriented around what actually needs human attention: blocked cards, pending reviews, skill workshop proposals, and dormant work.

**Who it serves**: Brett — single user, accessed from phone (Tailscale) and desktop (local browser).

**What it does**: Aggregates workboard state, skill workshop proposals, project documents, system metrics, cron health, and session activity into a live, auto-refreshing dashboard.

---

## Architecture

**Runtime**: Next.js 16 server mode on Mac Studio, port 3000.

**Data access pattern**: API routes shell out to the OpenClaw CLI (`/opt/homebrew/bin/node /opt/homebrew/bin/openclaw`) and parse JSON output. The CLI provides access to workboard tools, skill workshop, session lists, cron jobs, and gateway health — all of which are only available through the gateway process running on Mac Studio.

**Why CLI shelling**: Simplest approach that works today. No tight coupling to gateway internals. Can swap for a direct HTTP API later if the gateway exposes one. Each CLI call has a 10-second timeout and a 5MB buffer; errors return empty arrays, never throwing.

**Data sources**:

| Source | Access method | Staleness |
|--------|--------------|-----------|
| Workboard cards, boards, stats | CLI shelling (`openclaw workboard list/boards`) | Live |
| Skill workshop proposals | Filesystem read (`~/.openclaw/skill-workshop/proposals.json`) | Live |
| Project documents | Filesystem scan of `~/.openclaw/workspace/projects/*/` | Live |
| Momentum snapshot | Filesystem read (`public/momentum-snapshot.json`) | Up to 24h (nightly sweep cron) |
| Agent status, sessions | CLI shelling (`openclaw tasks list`) | Live |
| Cron jobs | CLI shelling (`openclaw cron list`) | Live |
| Gateway health/status | CLI shelling (`openclaw gateway call health/status`) | Live |
| System metrics (CPU, memory, uptime) | Node.js `os` module + `execSync` | Live |
| Vault stats | Filesystem scan of vault directory | Live |
| Card activity events | Derived from workboard card `events` arrays | Live |
| Write actions (complete, block, promote, claim, unblock) | Direct SQLite writes to workboard DB | Immediate |

The data layer lives in `lib/openclaw-cli.ts` — a 500+ line module that exports typed functions for every data source the dashboard needs. It also includes write-action functions (Phase R7) that execute direct SQL against the workboard SQLite database for card mutations.

---

## Hosting & Access

**Host**: Mac Studio (Brett-Mac-Studio). The NAS cannot run Node 26 or Next.js server mode — Mac Studio is the only viable host.

**Port**: 3000

**Local access**: `http://localhost:3000` on the Mac Studio.

**Remote access**: Via Tailscale (already set up on Mac Studio and phone). A Cloudflare Tunnel is also available as an alternative.

**Why not NAS/Cloudflare Worker**: The NAS lacks Node 26 and Next.js server runtime. The Cloudflare Worker project (`polly-api-worker`) was an empty placeholder — building a full Worker that proxies OpenClaw tool calls is significant effort for no gain since the dashboard doesn't need global distribution. It's a personal dashboard for one user on a home network. The static export experiment (`output: 'export'`) failed — API routes were backed up and the dashboard served mock data. Server mode on Mac Studio is the simplest working solution.

**Process management**: `pm2` or `launchd` for production. `npm run dev` for development.

---

## API Routes

### Active Routes

| Route | Method | Source | Purpose |
|-------|--------|--------|---------|
| `/api/agents` | GET | CLI: `openclaw tasks list` | Agent status and active sessions |
| `/api/messages` | GET | Session `.jsonl` files | Live message feed |
| `/api/costs` | GET | Session files (token usage parsing) | Daily cost tracking (placeholder — no gateway spend API yet) |
| `/api/feedback/pending` | GET | Presentation manifests | Unrated outputs needing review |
| `/api/feedback/rate` | POST | Feedback ledger | Submit output rating |
| `/api/system` | GET | Node.js `os` module + `execSync` | CPU, memory, uptime metrics |
| `/api/vault` | GET | Filesystem scan of vault | Vault note count, last modified |
| `/api/workboard/boards` | GET | CLI: `openclaw workboard boards` | List all workboard boards with counts |
| `/api/workboard/cards` | GET | CLI: `openclaw workboard list` | Cards filtered by status, boardId, or both |
| `/api/workboard/stats` | GET | Computed from card list | Card counts by status, agent, board |
| `/api/skills/pending` | GET | Filesystem (`proposals.json`) | Pending skill workshop proposals |
| `/api/momentum` | GET | Filesystem (`momentum-snapshot.json`) | Nightly momentum snapshot (up to 24h stale) |
| `/api/projects/[id]/documents` | GET | Filesystem scan of project dir | Spec/design documents for a project |
| `/api/activity` | GET | Derived from workboard events | Recent card and session activity (last 24h) |
| `/api/manifests` | GET | Filesystem scan for decision manifests | Unanswered decision manifests |

### Removed Routes

| Route | Reason |
|-------|--------|
| `/api/kanban` | Replaced by workboard API (local `kanban.json` with mock data) |
| `/api/routines` | Routines never implemented |
| `/api/calendar` | Calendar integration never wired up |
| `/api/crons` | Replaced by momentum cron health |
| `/api/actions` | Quick Actions widget removed (Brett uses Telegram, not dashboard buttons) |
| `/api/status` | Trivial health check, unnecessary |

### Planned Routes (Phase R7)

| Route | Method | Purpose |
|-------|--------|---------|
| `/api/workboard/promote` | POST | Promote a blocked card back to ready |
| `/api/workboard/complete` | POST | Complete a review card |
| `/api/skills/apply` | POST | Approve a skill workshop proposal |
| `/api/skills/reject` | POST | Reject a skill workshop proposal |

---

## Views

The dashboard uses a three-tab navigation: **Attention** (default), **Projects**, and **System**.

### Attention View (default, phone-first)

A prioritized queue of things needing Brett's input. Single-column on phone, two-column on desktop.

**Sections in priority order**:

1. **Blocked Cards** — Cards with `blocked` status across all boards. Shows title, board, days blocked, blocker reason. Sorted by days blocked (longest first).
2. **Review Queue** — Cards with `review` status. Shows title, board, days in review.
3. **Skill Workshop Proposals** — Pending proposals from the skill workshop. Shows name, action type (create/update), status, age.
4. **Decision Queue** — The "Daily Five" from the momentum snapshot — cards needing a human decision. Shows title, recommended action, days in status, copy-to-clipboard command options.
5. **Dormant Cards** — Cards in the same status for 30+ days. Flagged but not alarming — projects naturally sit for months when focus is elsewhere.
6. **Recently Completed** — Cards completed in the last 7 days. Collapsed by default.

**Age buckets**: green (<7 days), yellow (7–14 days), orange (14–30 days), dormant (30+ days). Computed client-side from `updatedAt` timestamps.

### Projects View (portfolio)

**Desktop**: Grid of project cards, one per workboard board. Each shows board name, icon, progress bar (done/in-flight/blocked/dormant), card count by status, age distribution bar, and WIP cap status.

**Phone**: Accordion list. Each project is a row with name, total card count, and compact progress indicator. Tap to expand.

**Project drill-down**: All cards for the board, grouped by status (todo, ready, running, review, blocked, done). Each card shows title, priority, age, labels. Sortable by age or priority.

**Project discovery**: Auto-discovered from `~/.openclaw/workspace/projects/*/` directories plus workboard card tenants and labels. No manual registration.

### System View (infrastructure, collapsed by default)

**Desktop**: Grid of infrastructure widgets — Agent Status Grid (grouped by autonomy level), Cron Health Table, System Status (compact single row), Vault Health (single-line metric), Daily Cost (sparkline), Live Message Feed.

**Phone**: A compact status bar at the bottom of the screen — gateway status dot, active agent count, cron error count, daily cost. Tap to expand into the full widget list.

---

## Project Document Surfacing

A feature that auto-discovers spec and design documents from project directories and surfaces them in the dashboard with an in-app markdown viewer.

**Discovery convention**: Scans each project directory (`~/.openclaw/workspace/projects/{projectId}/`) for `.md` files matching `*SPEC*`, `*DESIGN*`, `*REDESIGN*`, `*SPECIFICATION*` (case-insensitive).

**Exclusions**: `.context/` subdirectory, `README.md`, `PROJECT_STATE.md`, anything under `node_modules/`.

**API route**: `/api/projects/[id]/documents` — returns `{ filename, path, lastModified, size }[]`.

**Viewer route**: `/projects/[id]/documents/[filename]` — renders the markdown file as HTML using `react-markdown` or `marked`. Includes back navigation to the project drill-down, handles missing files with 404, restricts to `.md` files only (no path traversal).

**Navigation flow**: Projects view → project drill-down → Documents section (below card listing) → tap document link → markdown viewer page → back to drill-down.

**Why convention-based**: No per-project configuration needed. If a file has "SPEC" or "DESIGN" in its name, it surfaces. The in-dashboard viewer works from any device (phone via Tailscale, desktop browser), not just the Mac Studio's local browser.

---

## Implementation Phases

| Phase | Name | Summary |
|-------|------|---------|
| R1 | Server Mode + Data Wiring | Remove static export, restore API routes, add workboard/skill/momentum routes via CLI shelling |
| R2 | Attention View | Build the primary phone-first surface with blocked/review/proposals/decision/dormant/completed sections |
| R3 | Projects View | Portfolio grid with progress bars, drill-down, project document surfacing, and in-dashboard markdown viewer |
| R4 | System View | Reorganize infrastructure widgets into compact System tab, remove 10 dead widgets and their routes |
| R5 | Mobile Polish + PWA | PWA manifest, pull-to-refresh, swipe gestures, haptic feedback, Tailscale/Cloudflare Tunnel testing |
| R6 | Live Data + Auto-Refresh | SWR/React Query with 60s polling, visibility check, loading skeletons, error states |
| R7 | Write Actions | Card mutations (complete, block, promote, unblock, claim) and skill proposal approvals/rejections from the dashboard |

---

## Key Files

| File | Purpose |
|------|---------|
| `~/.openclaw/workspace/projects/mission-control/` | Project root directory |
| `~/.openclaw/workspace/projects/mission-control/REDESIGN_SPEC.md` | Full redesign specification — the authoritative design document |
| `lib/openclaw-cli.ts` | Data layer: all CLI shelling, filesystem reads, SQLite write actions, type definitions |
| `next.config.ts` | Next.js config (server mode, no static export) |
| `package.json` | Dependencies and scripts |
| `components/views/attention-view.tsx` | Attention tab — the primary phone surface |
| `components/views/projects-view.tsx` | Projects tab — portfolio grid with drill-down |
| `components/views/system-view.tsx` | System tab — infrastructure widgets |
| `components/widgets/` | Individual widget components (kept widgets from the redesign) |
| `components/momentum/` | Momentum view components (AgingHeatmap, DecisionQueue, WipCaps, etc.) |
| `app/api/` | All API route handlers |
| `app/projects/[id]/documents/[filename]/page.tsx` | Document viewer page (markdown → HTML) |

---

## Dependencies

| Dependency | Version | Purpose |
|------------|---------|---------|
| Node.js | 26 | Runtime (via Homebrew at `/opt/homebrew/bin/node`) |
| Next.js | 16.2.7 | Web framework (server mode) |
| React | 19.2.4 | UI library |
| Tailwind CSS | v4 | Styling |
| shadcn/ui | 4.10+ | Component library |
| OpenClaw CLI | Current | Data access via `openclaw workboard list`, `openclaw tasks list`, `openclaw cron list`, etc. |
| SQLite3 | System | Workboard database mutations (Phase R7 write actions) |
| lucide-react | 1.17+ | Icon set |
| @dnd-kit | 6.3+ | Drag-and-drop (used in card interactions) |

---

## Operational Notes

### Starting the dashboard

```bash
cd ~/.openclaw/workspace/projects/mission-control
npm run dev    # development mode
# or
npm run build && npm start    # production mode
# or via pm2/launchd for persistent hosting
```

### Stopping the dashboard

```bash
# If running via npm:
# Ctrl+C in the terminal

# If running via pm2:
pm2 stop mission-control

# Check what's on port 3000:
lsof -iTCP:3000
```

### Troubleshooting

**Dashboard won't load**:
1. Check the process is running: `lsof -iTCP:3000` — should show a Node process
2. Check Node version: `/opt/homebrew/bin/node --version` — should be v26+
3. Check the app boots: `cd ~/.openclaw/workspace/projects/mission-control && npm run dev`

**API routes return empty data**:
1. Verify the OpenClaw CLI works: `/opt/homebrew/bin/node /opt/homebrew/bin/openclaw workboard list --json`
2. Check the gateway is running: `/opt/homebrew/bin/node /opt/homebrew/bin/openclaw gateway call health --json`
3. Check that `~/.openclaw/skill-workshop/proposals.json` exists for skill proposals
4. Check that `public/momentum-snapshot.json` exists for the momentum route

**Workboard write actions fail**:
1. Verify SQLite3 is available: `/usr/bin/sqlite3 --version`
2. Verify the workboard DB exists: `ls ~/.openclaw/plugins/workboard/workboard.sqlite`

**Remote access (Tailscale) not working**:
1. Verify Tailscale is running on Mac Studio: `tailscale status`
2. Verify port 3000 is accessible: `curl http://<mac-studio-tailscale-ip>:3000`

### Auto-refresh behavior

The dashboard polls data every 60 seconds using SWR. Polling pauses when the browser tab is hidden (`document.visibilityState`) to avoid unnecessary load on mobile battery and network.

---

## Related

- [[Infrastructure Hub]] — canonical infrastructure index in the vault
- [[00_Grids Hub]] — Grids domain hub
- [[Home Network Infrastructure Map]] — hardware and network topology
- [[UGREEN NAS Home Server]] — NAS setup, why the dashboard can't run there
- [[Spec As Code]] — the specification-first methodology behind the redesign
- [[OpenClaw]] — gateway and CLI that the dashboard shells out to
- [[Polly Is an Infrastructure-Aware Assistant That Maintains Organization So Brett Can Focus on Creative Pursuits]] — the vision Mission Control serves

*Domain: [[00_Grids Hub]]*