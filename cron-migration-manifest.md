# Cron → Session Migration Manifest

## Category Mapping

Based on the Telegram topic groupings and job purposes, I'm mapping to these category sessions:

| Session Key | Group | Telegram Topics | Jobs |
|---|---|---|---|
| `cron-infra` | Cron — Infra | topic:5 (group), 1774246574:topic:3 | All infrastructure/health monitoring jobs |
| `cron-knowledge` | Cron — Knowledge | topic:2 | Knowledge gap, research, career, morning brief |
| `cron-vault` | Cron — Vault | topic:3, 1774246574:topic:3 | Vault scans, janitor, archival, continuation |
| `cron-memory` | Cron — Memory | topic:6 | Daily memory log, wiki lint, weekly wiki audit |
| `cron-loom` | Cron — Loom | topic:822 | Loom index, pensive, daily production |
| `cron-projects` | Cron — Projects | topic:7 | Repertoire, project staleness, gardener |
| `cron-personal` | Cron — Personal | (various) | Kenpo check-in, Saturday phase, sefirot |
| `cron-quarterly` | Cron — Quarterly | 1774246574:topic:5 | Quarterly workspace review |

## Active Jobs (to migrate — 29 active, 9 disabled to skip)

### cron-infra (13 jobs)
1. d050e85d Knowledge Gap Research Dispatcher — topic:2 — **WAIT this is knowledge not infra**
2. 51e2dee0 Vault Mount Watchdog — 1774246574:topic:3 — **WAIT this is vault not infra**

Let me redo this properly...

---

## Corrected Category Mapping

### cron-infra — Infrastructure & Health Monitoring (13 jobs)
Jobs that check system health, service status, node monitoring, cleanup, etc.

| # | ID | Name | Telegram Target | Status |
|---|---|---|---|---|
| 1 | 7da3d6e9 | Learning Sweep | topic:5 | ok |
| 2 | ee176466 | Janitor Daily | topic:5 | ok |
| 3 | 6a20cf63 | Knowledge Skill Health | topic:5 | ok |
| 4 | 7a63c16f | AllDebrid Cleanup | topic:5 | ok |
| 5 | f464e736 | AllDebrid Key Health Monitor | topic:5 | ok |
| 6 | 21d6dd26 | Mac Studio Node Duplicate Count Monitor | topic:5 | ok |
| 7 | 76e69475 | Ecosystem Scout — Weekly GitHub Discovery | topic:5 | ok |
| 8 | aa517067 | Weekly Router Audit | topic:5 | ok |
| 9 | bcce5ef3 | Media Stack Weekly Health Check | topic:5 | ok |
| 10 | 71976baa | Model Landscape Scout | topic:5 | ok |
| 11 | acee2892 | Tension Audit | topic:5 | disabled |
| 12 | 0b047c9c | Llamacpp Beachhead Verification | topic:5 | disabled |
| 13 | 448ce394 | Gardener Weekly Stale Check | topic:5 | disabled |

### cron-knowledge — Knowledge, Research & Career (8 jobs)
| # | ID | Name | Telegram Target | Status |
|---|---|---|---|---|
| 1 | d050e85d | Knowledge Gap Research Dispatcher | topic:2 | ok |
| 2 | 0e1d7348 | Morning Brief | topic:2 | ok |
| 3 | f78f4d8e | Daily Job Scan — U-M + EMU | topic:2 | ok |
| 4 | 97ad9629 | Knowledge Gap Review Gate | topic:2 | ok |
| 5 | 6b46ce51 | Sefirot Skill Pilot - Midweek Check-in | topic:2 | ok |
| 6 | 85e2e00d | Saturday Kenpo + Phase Check-in | topic:2 | ok |
| 7 | b7168bb0 | Weekly Synthesis | topic:2 | ok |
| 8 | 2354ec3b | Polly Research Portfolio — Nightly Check-in | topic:2 | disabled |

### cron-vault — Vault, Janitor & Archival (5 jobs)
| # | ID | Name | Telegram Target | Status |
|---|---|---|---|---|
| 1 | 51e2dee0 | Vault Mount Watchdog | 1774246574:topic:3 | ok |
| 2 | 3feff276 | Overnight Polly Architecture Check-in 1 | topic:3 | ok |
| 3 | 1018b3ea | Continuation Nightly Sweep | topic:3 | error(2x) |
| 4 | 20fc56ac | Janitor — Daily Vault Scan | topic:3 | ok |
| 5 | 2114a874 | Janitor — Weekly Deep Audit | topic:3 | ok |
| 6 | f4db3c0c | Continuation Morning Dispatcher | topic:3 | ok |

### cron-memory — Memory & Wiki Maintenance (3 jobs)
| # | ID | Name | Telegram Target | Status |
|---|---|---|---|---|
| 1 | 2f507d9a | Daily Memory Log | topic:6 | ok |
| 2 | a61633ae | Daily Wiki Lint | topic:6 | ok |
| 3 | 5de6aab7 | Weekly Wiki Deep Audit | topic:6 | error(6x) |

### cron-loom — Loom (3 jobs)
| # | ID | Name | Telegram Target | Status |
|---|---|---|---|---|
| 1 | a746bf7d | Loom Index Update | topic:822 | ok |
| 2 | 1aa72e20 | Loom Pensive Session | topic:822 | disabled |
| 3 | 7a81e3df | Loom Daily Production | topic:822 | disabled |

### cron-projects — Projects & Repertoire (3 jobs)
| # | ID | Name | Telegram Target | Status |
|---|---|---|---|---|
| 1 | d5bb9bd7 | Repertoire Growth | topic:7 | error(3x) |
| 2 | 3f05dfb3 | Project Staleness Report | topic:7 | disabled |
| 3 | 4ed4c64e | Aleph Emulator Daily Test | topic:4 | disabled |

### cron-quarterly — Quarterly Review (1 job)
| # | ID | Name | Telegram Target | Status |
|---|---|---|---|---|
| 1 | 80581f0f | Quarterly Workspace Review | 1774246574:topic:5 | idle |

### cron-personal — Pocket Bloom (1 job)
| # | ID | Name | Telegram Target | Status |
|---|---|---|---|---|
| 1 | 361581da | Pocket Bloom — Daily Filing | 1774246574:topic:3 | disabled |

## Active Jobs to Migrate: 29
## Disabled Jobs to Skip: 9

## Migration Plan

For each active job:
1. `openclaw automations edit <id> --session session:cron-<category> --no-deliver --clear-to --clear-channel`
2. The session will be auto-created on first run
3. Assign the session to the "Cron — <Category>" group via `sessions patch`

Session groups to create:
- Cron — Infra
- Cron — Knowledge
- Cron — Vault
- Cron — Memory
- Cron — Loom
- Cron — Projects
- Cron — Quarterly