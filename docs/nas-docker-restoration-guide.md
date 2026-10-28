# NAS Docker Restoration Guide

**Device:** UGREEN NASync DXP4800  
**OS:** UGREEN OS (Debian-based Linux)  
**Date:** 2026-09-04  
**Context:** Firmware corrupted by power outage; reinstalled from boot drive. All Docker containers erased, but `/docker` config directory survived intact.

---

## 1. Assessment Phase

### 1.1 SSH into the NAS

```bash
ssh Brett.Gershon@169.254.13.117
```

> ⚠️ The current IP `169.254.13.117` is link-local (no DHCP lease). Set a static IP as soon as possible — see §2.2.

### 1.2 Check if Docker survived the reinstall

```bash
docker --version
docker compose version
systemctl status docker
```

If Docker is not installed (likely after a firmware wipe), proceed to §2.

### 1.3 Verify /docker survived

```bash
ls -la /docker/
```

You should see subdirectories for each container (e.g. `sonarr`, `radarr`, `plex`, etc.). For each container, check for a `docker-compose.yml`:

```bash
find /docker -name "docker-compose.yml" -o -name "docker-compose.yaml" -o -name "compose.yml" -o -name "compose.yaml"
```

Also check for appdata/config directories:

```bash
ls -la /docker/
```

### 1.4 Check storage layout

```bash
lsblk
df -h
findmnt
```

Identify where your storage pool is mounted and where media files live. Note the paths for later use in compose files.

### 1.5 Check for surviving Docker volumes

If Docker is installed:

```bash
docker volume ls
```

If Docker is not yet installed, skip this — volumes are stored under Docker's data directory and may or may not have survived.

---

## 2. Prerequisites — Installing Docker on UGREEN OS

UGREEN OS is Debian-based, so standard apt installation works.

### 2.1 Install Docker Engine + Compose Plugin

```bash
# Update packages
sudo apt update && sudo apt upgrade -y

# Install prerequisites
sudo apt install -y ca-certificates curl gnupg lsb-release

# Add Docker's official GPG key
sudo install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/debian/gpg | sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg
sudo chmod a+r /etc/apt/keyrings/docker.gpg

# Add Docker repository
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/debian $(lsb_release -cs) stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

# Install Docker
sudo apt update
sudo apt install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin

# Add your user to the docker group
sudo usermod -aG docker Brett.Gershon

# Verify
docker --version
docker compose version

# Start and enable Docker
sudo systemctl enable docker
sudo systemctl start docker
```

> **Alternative:** If UGREEN OS has a Docker option in its built-in app store, you can install it there. Either way, ensure `docker compose` (the plugin, not the old `docker-compose` standalone) works.

### 2.2 Set a Static IP

The current `169.254.x.x` address is link-local and unreliable. Set a static IP via:

- **UGREEN OS web UI** — Network settings → configure static IP
- **Or via command line** — edit your network config (method depends on whether UGREEN OS uses NetworkManager, systemd-networkd, or netplan):

```bash
# Check what network manager is in use
systemctl status NetworkManager 2>/dev/null || systemctl status systemd-networkd 2>/dev/null || systemctl status systemd-networkd 2>/dev/null

# If NetworkManager:
nmcli connection show
nmcli connection modify <connection-name> ipv4.addresses 192.168.1.XXX/24 ipv4.gateway 192.168.1.1 ipv4.dns 1.1.1.1 ipv4.method manual
nmcli connection up <connection-name>
```

Pick an IP outside your router's DHCP range to avoid conflicts.

### 2.3 Configure Docker Data Root (Optional)

If you want Docker to store its data (images, volumes, containers) somewhere other than the default `/var/lib/docker`:

```bash
sudo mkdir -p /etc/docker
sudo tee /etc/docker/daemon.json << 'EOF'
{
  "data-root": "/docker/docker-data"
}
EOF

sudo systemctl restart docker
```

---

## 3. Directory Structure

Your `/docker` directory survived, so the structure should already exist. Verify it:

```bash
ls -la /docker/
```

Expected subdirectories (one per container or service group):

```
/docker/
├── sonarr/
├── radarr/
├── lidarr/
├── prowlarr/
├── qbittorrent/
├── slskd/
├── riven-frontend/
├── plex/
├── overseerr/
├── alldebrid-mount/
├── jackett/
└── scripts/
```

If any are missing, create them:

```bash
sudo mkdir -p /docker/{sonarr,radarr,lidarr,prowlarr,qbittorrent,slskd,riven-frontend,plex,overseerr,alldebrid-mount,jackett,scripts}
```

### Fix Permissions

After a firmware reinstall, file ownership may have changed. Reset permissions for Docker-accessible dirs:

```bash
sudo chown -R Brett.Gershon:docker /docker/
sudo chmod -R 755 /docker/
```

> Some containers (like Plex) may need specific PUID/PGID — check your existing compose files for the values you used before.

---

## 4. Container-by-Container Restoration

Since your `/docker` configs survived, the primary task for each container is:

1. Check if a `docker-compose.yml` exists in `/docker/<container>/`
2. If yes: `cd /docker/<container> && docker compose up -d`
3. If no: use the compose blocks below to create one
4. Check logs for errors
5. Verify web UI is accessible

### 4.1 Sonarr (TV Show Management)

**Port:** 8989  
**What it does:** Tracks, downloads, and organizes TV shows.

```yaml
# /docker/sonarr/docker-compose.yml
services:
  sonarr:
    image: lscr.io/linuxserver/sonarr:latest
    container_name: sonarr
    environment:
      - PUID=1000
      - PGID=1000
      - TZ=America/Detroit
    volumes:
      - /docker/sonarr/config:/config
      - <MEDIA_PATH>/tv:/tv
      - <DOWNLOAD_PATH>:/downloads
    ports:
      - "8989:8989"
    restart: unless-stopped
```

**Verify:** `docker logs -f sonarr` then visit `http://<NAS_IP>:8989`

### 4.2 Radarr (Movie Management)

**Port:** 7878  
**What it does:** Tracks, downloads, and organizes movies.

```yaml
# /docker/radarr/docker-compose.yml
services:
  radarr:
    image: lscr.io/linuxserver/radarr:latest
    container_name: radarr
    environment:
      - PUID=1000
      - PGID=1000
      - TZ=America/Detroit
    volumes:
      - /docker/radarr/config:/config
      - <MEDIA_PATH>/movies:/movies
      - <DOWNLOAD_PATH>:/downloads
    ports:
      - "7878:7878"
    restart: unless-stopped
```

**Verify:** `http://<NAS_IP>:7878`

### 4.3 Lidarr (Music Management)

**Port:** 8686  
**What it does:** Tracks, downloads, and organizes music.

```yaml
# /docker/lidarr/docker-compose.yml
services:
  lidarr:
    image: lscr.io/linuxserver/lidarr:latest
    container_name: lidarr
    environment:
      - PUID=1000
      - PGID=1000
      - TZ=America/Detroit
    volumes:
      - /docker/lidarr/config:/config
      - <MEDIA_PATH>/music:/music
      - <DOWNLOAD_PATH>:/downloads
    ports:
      - "8686:8686"
    restart: unless-stopped
```

**Verify:** `http://<NAS_IP>:8686`

### 4.4 Prowlarr (Indexer Management)

**Port:** 9696  
**What it does:** Manages indexers and proxies for the *arr stack.

```yaml
# /docker/prowlarr/docker-compose.yml
services:
  prowlarr:
    image: lscr.io/linuxserver/prowlarr:latest
    container_name: prowlarr
    environment:
      - PUID=1000
      - PGID=1000
      - TZ=America/Detroit
    volumes:
      - /docker/prowlarr/config:/config
    ports:
      - "9696:9696"
    restart: unless-stopped
```

**Verify:** `http://<NAS_IP>:9696`

### 4.5 qBittorrent (Torrent Client)

**Ports:** 8080 (WebUI), 6881 (torrent traffic TCP/UDP)  
**What it does:** BitTorrent client with web interface.

```yaml
# /docker/qbittorrent/docker-compose.yml
services:
  qbittorrent:
    image: lscr.io/linuxserver/qbittorrent:latest
    container_name: qbittorrent
    environment:
      - PUID=1000
      - PGID=1000
      - TZ=America/Detroit
      - WEBUI_PORT=8080
    volumes:
      - /docker/qbittorrent/config:/config
      - <DOWNLOAD_PATH>:/downloads
    ports:
      - "8080:8080"
      - "6881:6881"
      - "6881:6881/udp"
    restart: unless-stopped
```

**Verify:** `http://<NAS_IP>:8080`  
> Default qBittorrent credentials may be printed in the logs on first start: `docker logs qbittorrent 2>&1 | grep password`

### 4.6 slskd (Soulseek Client)

**Port:** 5030  
**What it does:** Soulseek music sharing client with web UI.

```yaml
# /docker/slskd/docker-compose.yml
services:
  slskd:
    image: slskd/slskd:latest
    container_name: slskd
    environment:
      - TZ=America/Detroit
    volumes:
      - /docker/slskd/config:/app/config
      - /docker/slskd/data:/app/data
      - <MEDIA_PATH>/music:/music
      - <DOWNLOAD_PATH>:/downloads
    ports:
      - "5030:5030"
      - "5031:5031"
    restart: unless-stopped
```

**Verify:** `http://<NAS_IP>:5030`  
> slskd uses port 5031 for Soulseek peer connections. Check your existing config for any custom port settings.

### 4.7 Plex (Media Server)

**Port:** 32400  
**What it does:** Streams your media library to devices.

```yaml
# /docker/plex/docker-compose.yml
services:
  plex:
    image: lscr.io/linuxserver/plex:latest
    container_name: plex
    network_mode: host
    environment:
      - PUID=1000
      - PGID=1000
      - TZ=America/Detroit
      - VERSION=docker
    volumes:
      - /docker/plex/config:/config
      - <MEDIA_PATH>/tv:/tv
      - <MEDIA_PATH>/movies:/movies
      - <MEDIA_PATH>/music:/music
    restart: unless-stopped
```

**Verify:** `http://<NAS_IP>:32400/web`  
> Plex uses `network_mode: host` for simplest networking (required for some features like DLNA). If your existing config used a bridge network with port mappings, use that instead — check the surviving compose file.

### 4.8 Overseerr (Request Management)

**Port:** 5055  
**What it does:** Lets users request movies/shows; integrates with Sonarr/Radarr.

```yaml
# /docker/overseerr/docker-compose.yml
services:
  overseerr:
    image: lscr.io/linuxserver/overseerr:latest
    container_name: overseerr
    environment:
      - PUID=1000
      - PGID=1000
      - TZ=America/Detroit
    volumes:
      - /docker/overseerr/config:/config
    ports:
      - "5055:5055"
    restart: unless-stopped
```

**Verify:** `http://<NAS_IP>:5055`  
> Overseerr needs to be re-linked to Plex, Sonarr, and Radarr after restoration — check if config survived in `/docker/overseerr/config/`.

### 4.9 Jackett (Indexer Proxy)

**Port:** 9117  
**What it does:** Proxy server that translates tracker sites into API endpoints for the *arr stack.

```yaml
# /docker/jackett/docker-compose.yml
services:
  jackett:
    image: lscr.io/linuxserver/jackett:latest
    container_name: jackett
    environment:
      - PUID=1000
      - PGID=1000
      - TZ=America/Detroit
    volumes:
      - /docker/jackett/config:/config
      - <DOWNLOAD_PATH>:/downloads
    ports:
      - "9117:9117"
    restart: unless-stopped
```

**Verify:** `http://<NAS_IP>:9117`

### 4.10 alldebrid-mount (AllDebrid Mount Service)

**What it does:** Mounts AllDebrid cloud downloads as a filesystem.  
> This one is the most likely to need manual reconfiguration — rclone/fuse mounts have kernel-level dependencies.

```yaml
# /docker/alldebrid-mount/docker-compose.yml
services:
  alldebrid-mount:
    image: rclone/rclone:latest
    container_name: alldebrid-mount
    cap_add:
      - SYS_ADMIN
    security_opt:
      - apparmor:unconfined
    devices:
      - /dev/fuse
    environment:
      - TZ=America/Detroit
    volumes:
      - /docker/alldebrid-mount/config:/config/rclone
      - <MOUNT_PATH>:/data:shared
    command: mount alldebrid: /data --allow-other --allow-non-empty --vfs-cache-mode full --vfs-cache-max-size 10G
    restart: unless-stopped
```

**Setup steps:**
1. Ensure `fuse` is installed on the host: `sudo apt install -y fuse fuse3`
2. Check if your rclone config survived: `cat /docker/alldebrid-mount/config/rclone.conf`
3. If the config is gone, reconfigure: `docker run --rm -it -v /docker/alldebrid-mount/config:/config/rclone rclone/rclone config`
4. You'll need your AllDebrid API key — get it from https://alldebrid.com/apikeys/

> ⚠️ rclone mounts require `--cap-add SYS_ADMIN` and `--device /dev/fuse`. If UGREEN OS has AppArmor restrictions, you may need the `--security-opt apparmor:unconfined` flag (shown above).

### 4.11 riven-frontend (Riven Media Manager)

**What it does:** Frontend for the Riven media management system.

```yaml
# /docker/riven-frontend/docker-compose.yml
services:
  riven-frontend:
    image: rivenmedia/riven-frontend:latest
    container_name: riven-frontend
    environment:
      - TZ=America/Detroit
    volumes:
      - /docker/riven-frontend/config:/config
    ports:
      - "<RIVEN_PORT>:80"
    restart: unless-stopped
```

**Verify:** `http://<NAS_IP>:<RIVEN_PORT>`  
> Check your surviving config for the port Riven was using. If there's a riven-backend container too, include it in the same compose file.

---

## 5. Full Consolidated docker-compose.yml

If you prefer a single compose file for all containers, create `/docker/docker-compose.yml`:

```yaml
services:
  sonarr:
    image: lscr.io/linuxserver/sonarr:latest
    container_name: sonarr
    environment:
      - PUID=1000
      - PGID=1000
      - TZ=America/Detroit
    volumes:
      - /docker/sonarr/config:/config
      - <MEDIA_PATH>/tv:/tv
      - <DOWNLOAD_PATH>:/downloads
    ports:
      - "8989:8989"
    restart: unless-stopped

  radarr:
    image: lscr.io/linuxserver/radarr:latest
    container_name: radarr
    environment:
      - PUID=1000
      - PGID=1000
      - TZ=America/Detroit
    volumes:
      - /docker/radarr/config:/config
      - <MEDIA_PATH>/movies:/movies
      - <DOWNLOAD_PATH>:/downloads
    ports:
      - "7878:7878"
    restart: unless-stopped

  lidarr:
    image: lscr.io/linuxserver/lidarr:latest
    container_name: lidarr
    environment:
      - PUID=1000
      - PGID=1000
      - TZ=America/Detroit
    volumes:
      - /docker/lidarr/config:/config
      - <MEDIA_PATH>/music:/music
      - <DOWNLOAD_PATH>:/downloads
    ports:
      - "8686:8686"
    restart: unless-stopped

  prowlarr:
    image: lscr.io/linuxserver/prowlarr:latest
    container_name: prowlarr
    environment:
      - PUID=1000
      - PGID=1000
      - TZ=America/Detroit
    volumes:
      - /docker/prowlarr/config:/config
    ports:
      - "9696:9696"
    restart: unless-stopped

  qbittorrent:
    image: lscr.io/linuxserver/qbittorrent:latest
    container_name: qbittorrent
    environment:
      - PUID=1000
      - PGID=1000
      - TZ=America/Detroit
      - WEBUI_PORT=8080
    volumes:
      - /docker/qbittorrent/config:/config
      - <DOWNLOAD_PATH>:/downloads
    ports:
      - "8080:8080"
      - "6881:6881"
      - "6881:6881/udp"
    restart: unless-stopped

  slskd:
    image: slskd/slskd:latest
    container_name: slskd
    environment:
      - TZ=America/Detroit
    volumes:
      - /docker/slskd/config:/app/config
      - /docker/slskd/data:/app/data
      - <MEDIA_PATH>/music:/music
      - <DOWNLOAD_PATH>:/downloads
    ports:
      - "5030:5030"
      - "5031:5031"
    restart: unless-stopped

  plex:
    image: lscr.io/linuxserver/plex:latest
    container_name: plex
    network_mode: host
    environment:
      - PUID=1000
      - PGID=1000
      - TZ=America/Detroit
      - VERSION=docker
    volumes:
      - /docker/plex/config:/config
      - <MEDIA_PATH>/tv:/tv
      - <MEDIA_PATH>/movies:/movies
      - <MEDIA_PATH>/music:/music
    restart: unless-stopped

  overseerr:
    image: lscr.io/linuxserver/overseerr:latest
    container_name: overseerr
    environment:
      - PUID=1000
      - PGID=1000
      - TZ=America/Detroit
    volumes:
      - /docker/overseerr/config:/config
    ports:
      - "5055:5055"
    restart: unless-stopped

  jackett:
    image: lscr.io/linuxserver/jackett:latest
    container_name: jackett
    environment:
      - PUID=1000
      - PGID=1000
      - TZ=America/Detroit
    volumes:
      - /docker/jackett/config:/config
      - <DOWNLOAD_PATH>:/downloads
    ports:
      - "9117:9117"
    restart: unless-stopped

  alldebrid-mount:
    image: rclone/rclone:latest
    container_name: alldebrid-mount
    cap_add:
      - SYS_ADMIN
    security_opt:
      - apparmor:unconfined
    devices:
      - /dev/fuse
    environment:
      - TZ=America/Detroit
    volumes:
      - /docker/alldebrid-mount/config:/config/rclone
      - <MOUNT_PATH>:/data:shared
    command: mount alldebrid: /data --allow-other --allow-non-empty --vfs-cache-mode full --vfs-cache-max-size 10G
    restart: unless-stopped

  riven-frontend:
    image: rivenmedia/riven-frontend:latest
    container_name: riven-frontend
    environment:
      - TZ=America/Detroit
    volumes:
      - /docker/riven-frontend/config:/config
    ports:
      - "<RIVEN_PORT>:80"
    restart: unless-stopped
```

**Before running, replace all placeholders:**
- `<MEDIA_PATH>` — your media library root (e.g. `/mnt/pool1/media`)
- `<DOWNLOAD_PATH>` — your downloads directory (e.g. `/mnt/pool1/downloads`)
- `<MOUNT_PATH>` — where AllDebrid should mount (e.g. `/mnt/alldebrid`)
- `<RIVEN_PORT>` — the port Riven frontend was using

**To bring everything up:**

```bash
cd /docker
docker compose up -d
```

> ⚠️ **Use your existing compose files if they survived.** The above is a reference template. Your original configs may have custom settings (different PUID/PGID, custom ports, additional environment variables, specific volume paths) that you should preserve. Check each `/docker/<container>/docker-compose.yml` first.

---

## 6. Post-Restoration Validation

### 6.1 Check all containers are running

```bash
docker ps
docker compose ps  # if using a single compose file
```

### 6.2 Check for containers that failed to start

```bash
docker ps -a --filter "status=exited"
docker ps -a --filter "status=restarting"
```

### 6.3 Check logs for errors

For each container:

```bash
docker logs --tail 50 <container_name>
```

Or all at once:

```bash
for c in sonarr radarr lidarr prowlarr qbittorrent slskd plex overseerr jackett alldebrid-mount riven-frontend; do
  echo "=== $c ==="
  docker logs --tail 20 $c 2>&1
  echo
done
```

### 6.4 Verify web UIs are accessible

```bash
# From your computer, test each port:
for port in 8989 7878 8686 9696 8080 5030 32400 5055 9117; do
  echo -n "Port $port: "
  curl -s -o /dev/null -w "%{http_code}" http://<NAS_IP>:$port
  echo
done
```

### 6.5 Recreate Health Check Script

Create `/docker/scripts/media-health-check.sh`:

```bash
#!/bin/bash
# Media Stack Health Check
# Created: 2026-09-04

CONTAINERS=(
  "sonarr"
  "radarr"
  "lidarr"
  "prowlarr"
  "qbittorrent"
  "slskd"
  "plex"
  "overseerr"
  "jackett"
  "alldebrid-mount"
  "riven-frontend"
)

PORTS=(
  "sonarr:8989"
  "radarr:7878"
  "lidarr:8686"
  "prowlarr:9696"
  "qbittorrent:8080"
  "slskd:5030"
  "plex:32400"
  "overseerr:5055"
  "jackett:9117"
)

NAS_IP="<NAS_IP>"
ERRORS=0

echo "=== Media Stack Health Check ==="
echo "Date: $(date)"
echo

# Check container status
echo "--- Container Status ---"
for c in "${CONTAINERS[@]}"; do
  status=$(docker inspect -f '{{.State.Status}}' "$c" 2>/dev/null)
  if [ "$status" = "running" ]; then
    echo "  ✓ $c: RUNNING"
  else
    echo "  ✗ $c: NOT RUNNING (status: ${status:-not found})"
    ERRORS=$((ERRORS + 1))
  fi
done
echo

# Check port accessibility
echo "--- Port Checks ---"
for entry in "${PORTS[@]}"; do
  name="${entry%%:*}"
  port="${entry##*:}"
  code=$(curl -s -o /dev/null -w "%{http_code}" --max-time 5 "http://${NAS_IP}:${port}" 2>/dev/null)
  if [ "$code" != "000" ] && [ -n "$code" ]; then
    echo "  ✓ $name (port $port): HTTP $code"
  else
    echo "  ✗ $name (port $port): UNREACHABLE"
    ERRORS=$((ERRORS + 1))
  fi
done
echo

echo "=== Summary: $ERRORS error(s) ==="
exit $ERRORS
```

Make it executable:

```bash
chmod +x /docker/scripts/media-health-check.sh
```

Run it:

```bash
/docker/scripts/media-health-check.sh
```

### 6.6 Re-link services

After containers are running, some services need re-linking:

- **Overseerr** → Settings → Plex, Sonarr, Radarr (re-enter API keys)
- **Sonarr** → Settings → Indexers (verify Prowlarr/Jackett integration)
- **Radarr** → Settings → Indexers (verify Prowlarr/Jackett integration)
- **Plex** → Sign in to Plex account, verify library access
- **Prowlarr** → Settings → Apps (verify sync to Sonarr/Radarr/Lidarr)

> If configs survived in `/docker/*/config/`, most of these links may already be intact.

---

## 7. Backup & Prevention Strategy

### 7.1 Back Up Docker Configs

Create a tar backup of the entire `/docker` directory:

```bash
sudo tar -czf /tmp/docker-backup-$(date +%Y%m%d).tar.gz /docker/
```

Store a copy off the NAS (e.g. on your Mac Studio):

```bash
# From your Mac:
scp Brett.Gershon@<NAS_IP>:/tmp/docker-backup-$(date +%Y%m%d).tar.gz ~/Backups/
```

### 7.2 Git Repo for Compose Files (Recommended)

Keep your compose files in a git repo so you can track changes and quickly restore:

```bash
cd /docker
git init
cat > .gitignore << 'EOF'
# Ignore large/sensitive data
*/config/
*/data/
*.tar.gz
.env
EOF

git add docker-compose.yml .gitignore
# Add individual compose files
find . -name "docker-compose.yml" -not -path "*/config/*" -exec git add {} \;
git commit -m "Docker configs - restored after firmware reinstall"
```

### 7.3 Automated Backup Cron Job

Create a weekly backup:

```bash
sudo tee /etc/cron.d/docker-backup << 'EOF'
# Weekly Docker config backup - Sunday 3am
0 3 * * 0 root tar -czf /tmp/docker-backup-$(date +\%Y\%m\%d).tar.gz /docker/ && find /tmp/docker-backup-*.tar.gz -mtime +30 -delete
EOF
```

### 7.4 UPS Setup (Once Received)

When your protective device arrives:

1. Connect the NAS to the UPS battery-backed outlet
2. Install UPS monitoring software:
   ```bash
   sudo apt install -y nut nut-client
   ```
3. Configure `nut` based on your UPS model (USB-connected UPS is simplest)
4. Set up automatic graceful shutdown on power loss — this prevents the kind of firmware corruption that caused this outage
5. Test by pulling the UPS plug while the NAS is running

### 7.5 What to Back Up

| Priority | What | Where | How |
|----------|------|-------|-----|
| Critical | docker-compose.yml files | Git repo + tar backup | Git commit + tar.gz |
| Critical | .env files (API keys) | Encrypted backup only | tar.gz + gpg encryption |
| High | Container configs (/docker/*/config/) | tar backup | Weekly cron |
| Medium | Docker volumes | tar or restic backup | Monthly |
| Low | Media files | Raid is not a backup — but large, so prioritize critical data | As needed |

### 7.6 Quick Recovery Checklist for Next Time

1. Install Docker: `apt install docker-ce docker-ce-cli containerd.io docker-compose-plugin`
2. Restore `/docker` from backup: `tar -xzf docker-backup-YYYYMMDD.tar.gz -C /`
3. `cd /docker && docker compose up -d`
4. Run health check: `/docker/scripts/media-health-check.sh`
5. Done

---

## 8. UGREEN OS Specific Notes

### 8.1 Platform

- UGREEN OS is Debian-based — standard Linux commands and apt packages work
- The DXP4800 has an Intel N100/N305 processor and 8GB+ RAM — plenty for all 11 containers
- 4 drive bays — configure storage pools via UGREEN OS web UI

### 8.2 Docker on UGREEN OS

- Docker should work with standard apt installation (no need for UGREEN-specific packages)
- If UGREEN OS ships with Docker pre-installed in its app store, that's fine too — just ensure `docker compose` (plugin) works
- Check if UGREEN OS has any firewall rules that might block container ports

### 8.3 Storage Considerations

- Identify your storage pool mount point with `lsblk` and `df -h`
- Common mount points on UGREEN: `/mnt/pool1/`, `/data/`, or similar
- Docker's data-root (images, volumes) should ideally be on your storage pool, not the system drive
- Set `data-root` in `/etc/docker/daemon.json` if needed (see §2.3)

### 8.4 Kernel Modules

Some containers need specific kernel modules:

```bash
# Check if fuse is loaded (needed for rclone mounts)
lsmod | grep fuse

# Load if missing
sudo modprobe fuse

# Ensure it loads on boot
echo "fuse" | sudo tee -a /etc/modules-load.d/modules.conf
```

### 8.5 Potential Issues

- **AppArmor:** If UGREEN OS enforces AppArmor, rclone mount container needs `--security-opt apparmor:unconfined`
- **Network mode host (Plex):** Some UGREEN OS configurations may restrict host networking — if Plex can't bind ports, switch to bridge mode with explicit port mappings
- **Storage driver:** Docker defaults to `overlay2` which should work fine on UGREEN OS's filesystem
- **Updates:** When UGREEN OS updates, Docker may be removed — always back up configs before OS updates

---

## Quick Start Summary

If you just want to get going fast:

```bash
# 1. SSH in
ssh Brett.Gershon@169.254.13.117

# 2. Install Docker
sudo apt update && sudo apt install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin
# (If apt doesn't find it, add Docker's repo — see §2.1)

# 3. Add yourself to docker group
sudo usermod -aG docker Brett.Gershon
# Log out and back in for this to take effect

# 4. Verify your configs survived
ls -la /docker/

# 5. Find your compose files
find /docker -name "docker-compose.yml" -o -name "compose.yml"

# 6. Start everything up
cd /docker
docker compose up -d
# Or if each container has its own compose file:
# for d in /docker/*/; do [ -f "$d/docker-compose.yml" ] && cd "$d" && docker compose up -d; done

# 7. Check status
docker ps

# 8. Set static IP via UGREEN OS web UI

# 9. Run health check once script is recreated
/docker/scripts/media-health-check.sh
```

---

*Guide created 2026-09-04. Adjust paths, ports, and environment variables to match your original configuration.*