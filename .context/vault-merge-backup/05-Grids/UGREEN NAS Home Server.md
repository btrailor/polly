---
title: "UGREEN NASync Home Server"
created: 2025-12-29
updated: 2026-05-21
domain: grids
stage: mature
maturity: bearing
status: active
tags:
  - ugreen
  - nas
  - nasync
  - docker
  - media-server
  - plex
  - immich
  - ghost
  - tailscale
  - self-hosted
  - infrastructure
aliases:
  - "NAS"
  - "Home Server"
---

# UGREEN NASync Home Server

**Status**: 🍎 Bearing — fully operational, actively maintained
**Hardware**: UGREEN NASync DXP2800 (Intel N100, 16GB RAM)
**Storage**: 15TB pool1 (2×8TB RAID), 4TB pool2 (2×4TB RAID)
**Network**: 192.168.1.233 (eth1, via network switch), Tailscale mesh VPN
**Last updated**: 2026-12-06

---

## Hardware

| Component | Spec |
|---|---|
| Model | UGREEN NASync DXP2800 |
| CPU | Intel N100 (4c/4t, 6W TDP) |
| RAM | 16GB DDR5 |
| Storage Pool 1 | 2× 8TB HDD (RAID 1) = ~15TB usable |
| Storage Pool 2 | 2× 4TB HDD (RAID 1) = ~3.7TB usable |
| OS | UGREEN NASync OS (Linux-based) |

### Disk Usage

| Pool | Size | Used | Avail | Use% | Mount |
|---|---|---|---|---|---|
| pool1-volume1 | 15T | 1.2T | 14T | 8% | /volume1, /home |
| pool2-volume1 | 3.7T | 173G | 3.5T | 5% | /volume2 |

### Debrid Mounts

| Mount | Size | Purpose |
|---|---|---|
| zurg (RealDebrid) | 1.0P (virtual) | Media library via Zurg |
| debrid (union) | 1.0P (virtual) | Combined debrid access |
| alldebrid | 100G (virtual) | AllDebrid mount via rclone |

---

## Network

| Interface | IP | Purpose |
|---|---|---|
| eth0 | 169.254.13.117 | Link-local fallback (retired — moved to switch) |
| eth1 | 192.168.1.233 | Primary LAN (via network switch) |
| Tailscale | 100.65.22.77 | Mesh VPN (all devices) |

### Tailscale Mesh

| Device | Tailscale IP | OS | Status |
|---|---|---|---|
| networkStorage | 100.65.22.77 | Linux | Always-on |
| brett-mac-studio | 100.98.236.120 | macOS | Active |
| bretts-macbook-pro | 100.104.104.17 | macOS | Standby |
| iphone-15-pro | 100.124.115.21 | iOS | Mobile |

---

## Docker Services

### Media Stack (*arr + Riven)

| Container | Image | Port | Purpose |
|---|---|---|---|
| **Plex** | plexinc/pms-docker | — | Media server (via bridge) |
| **Riven** | spoked/riven | 8079 | Content curation / debrid orchestration |
| **Riven Frontend** | spoked/riven-frontend | 3000 | Web UI for Riven |
| **Riven DB** | postgres:16-alpine | — | PostgreSQL for Riven |
| **Sonarr** | linuxserver/sonarr | 8989 | TV series management |
| **Radarr** | linuxserver/radarr | 7878 | Movie management |
| **Lidarr** | linuxserver/lidarr | 8686 | Music management |
| **Prowlarr** | linuxserver/prowlarr | 9696 | Indexer management |
| **Jackett** | linuxserver/jackett | 9117 | Legacy indexer proxy |
| **FlareSolverr** | ghcr.io/flaresolverr | 8191 | Cloudflare bypass |
| **Soularr** | mrusse08/soularr | — | Soulseek → Lidarr bridge |
| **SLSKD** | slskd/slskd | 5030-5031, 50300 | Soulseek client |
| **Overseerr** | linuxserver/overseerr | 5055 | Media request UI |
| **Zurg** | debridmediamanager/zurg | 9998 | RealDebrid library manager |
| **AllDebrid Mount** | rclone/rclone | — | AllDebrid FUSE mount |
| **Debrid Union** | rclone/rclone | — | Unified debrid mount |

### Content / Publishing

| Container | Image | Port | Purpose |
|---|---|---|---|
| **Ghost** | ghost:5-alpine | 2368 | Blog / publishing (digitalartifacts.studio) |
| **Ghost DB** | mysql:8.0 | — | Ghost database |

### Photo Management

| Container | Image | Port | Purpose |
|---|---|---|---|
| **Immich Server** | immich-server | 2283 | Photo/video backup (Google Photos replacement) |
| **Immich Microservices** | immich-server | — | Background jobs |
| **Immich ML** | immich-ml | — | Face/object recognition |
| **Immich Postgres** | pgvecto-rs | — | Vector search database |
| **Immich Redis** | redis:6.2 | — | Job queue / cache |

### Total Active Containers: 22

---

## Port Reference

| Port | Service |
|---|---|
| 80/443 | NAS web UI / reverse proxy |
| 2368 | Ghost blog |
| 2283 | Immich photos |
| 3000 | Riven frontend |
| 7878 | Radarr |
| 8079 | Riven backend |
| 8686 | Lidarr |
| 8989 | Sonarr |
| 9443 | NAS admin panel |
| 9696 | Prowlarr |
| 9998 | Zurg |
| 9999 | NAS default HTTPS |
| 9117 | Jackett |
| 8191 | FlareSolverr |
| 5055 | Overseerr |
| 5030-5031, 50300 | SLSKD (Soulseek) |
| 445/139 | SMB shares |

---

## Data Layout

```
/volume1/
├── @home/Brett.Gershon/
│   ├── vault/           # Obsidian vault (SMB: /Volumes/polly-workspace/)
│   ├── documents/       # Documents area
│   └── Archive/         # Personal archive
├── media/
│   ├── movies/           # Radarr output
│   ├── tv/               # Sonarr output
│   ├── music/            # Lidarr output
│   ├── photos/           # Immich library
│   ├── realdebrid/       # Zurg mount
│   ├── debrid/           # Union mount
│   └── alldebrid/        # AllDebrid mount
└── containers/           # Docker volumes

/volume2/
└── (secondary storage, 173G used)
```

---

## Key Integrations

| Integration | How It Works |
|---|---|
| **Polly Knowledge** | Vault on NAS, indexed by Knowledge Skill (port 4201) |
| **Riven + Plex** | Riven fetches via debrid, Plex streams from mounted library |
| **Soulseek → Lidarr** | Soularr bridges SLSKD downloads to Lidarr ingestion |
| **Immich Mobile** | iOS app syncs photos via Tailscale to NAS |
| **Ghost Publishing** | digitalartifacts.studio blog, self-hosted |
| **Mac Studio Access** | SMB mount for vault, SSH for deep scans |
| **Static IP** | Set via router DHCP reservation or NAS control panel (see Maintenance Notes) |

---

## Maintenance Notes

- **Static IP**: Recommend reserving `192.168.1.233` in your router's DHCP settings, or setting a manual IP in the NAS control panel under **Settings → Network → Ethernet → Manual / Static IP**.
- **RAID Health**: Monitor via UGREEN web UI
- **Docker Updates**: Weekly image pulls via Portainer or cron
- **Backup Strategy**: 
  - Pool1: RAID 1 (mirrored)
  - Pool2: RAID 1 (mirrored)
  - Critical data: Supernote + iCloud as tertiary
- **Debrid Rotation**: RealDebrid primary, AllDebrid fallback, TorBox tertiary

---

## Related Notes

- [[Debrid Migration Runbook]] — Pivoting between debrid services
- [[NAS Media Server Terrain Map]] — Container-by-container deep dive
- [[Home Network Infrastructure Map]] — Router, switches, VLANs

---

Back to: [[00_Grids Hub]]
