---
title: "How to Fix Immich Docker Port Mapping on UGREEN NAS"
created: 2026-04-30
updated: 2026-04-30
domain: grids
stage: knowledge
tags:
  - immich
  - docker
  - nas
  - ugreen
  - sop
  - port-mapping
aliases:
  - "Immich connection reset fix"
  - "Immich Docker NAS"
---

# How to Fix Immich Docker Port Mapping on UGREEN NAS

*Resolved during initial Immich setup. Symptom: all containers healthy, curl to localhost:2283 returns "Connection reset by peer." Cause: docker-compose.yml maps the wrong internal port.*

## The problem

Standard Immich docker-compose maps `2283:3001` — host port 2283 to container port 3001. But newer Immich server versions listen internally on port 2283, not 3001. The mapping points to the wrong internal port.

**Diagnosis:** All containers show healthy in `docker compose ps` but curl fails:
```bash
curl http://localhost:2283/api/server-info/ping
# Returns: curl: (56) Recv failure: Connection reset by peer
```

## The fix

Edit `docker-compose.yml`, find the `immich-server` service, change the ports mapping:

```yaml
# Wrong (default from some versions of the compose template):
ports:
  - 2283:3001

# Correct:
ports:
  - 2283:2283
```

Restart:
```bash
docker-compose down
docker-compose up -d
```

Access at `http://[NAS-IP]:2283`.

## Common diagnostic commands

```bash
# Check container health status
docker compose ps

# Check logs (use service name with hyphen, not container name with underscore)
docker compose logs immich-server | tail -50
# OR using container name directly:
docker logs immich_server | tail -50

# Get container IP (useful for direct testing)
docker inspect immich_server | grep IPAddress

# Test server accessibility from NAS shell
curl http://localhost:2283/api/server-info/ping
```

## Note on service vs container names

In Docker Compose, service names use hyphens (`immich-server`) while running container names use underscores (`immich_server`). Use the service name with `docker compose` commands and the container name with `docker` commands directly.

## Related

- [[Home Network Infrastructure Map]] — Immich is part of the NAS Docker stack
- See Immich docs for full docker-compose template: `immich.app/docs/install/docker-compose`

*Domain: [[00_Grids Hub]]*
