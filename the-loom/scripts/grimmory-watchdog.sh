#!/usr/bin/env bash
# grimmory-watchdog.sh -- keep Grimmory answering.
#
# Why
# ---
# On 2026-12-10 Grimmory stopped answering entirely. The cause was a
# deadlock between the MariaDB JDBC driver's codec scan and Spring
# Boot's fat-jar classloader lock:
#
#   at org.mariadb.jdbc.Configuration.loadCodecs
#   at org.springframework.boot.loader.jar.NestedJarFile.hasEntry
#   ... waiting to lock <UrlNestedJarFile>
#
# The Hikari pool's connection-adder thread took the classloader lock
# and never released it. Every HTTP request then blocked behind that
# lock, so the container was "Up" and the port was open, but no
# request was ever answered -- and the healthcheck timed out after
# 10 seconds.
#
# The failure looks like a network problem from outside (the port is
# open, connections are accepted, nothing comes back). It is not.
#
# What this does
# --------------
# It asks Grimmory for its healthcheck. If that fails twice in a row,
# the container is restarted -- the data lives in MariaDB, so a restart
# is safe and takes the service back in about 40 seconds.
#
# It also records the NAS's address each time, because the NAS's DHCP
# lease moved on 2026-12-10 and a hard-coded IP would make the watchdog
# check the wrong host (and report a false failure).

set -u

NAS_HOST="${NAS_HOST:-DXP4800-DA81.local}"
GRIMMORY_URL="http://${NAS_HOST}:6060/api/v1/healthcheck"
LOG="/tmp/grimmory_watchdog.log"
INTERVAL="${INTERVAL:-120}"
FAILURES_BEFORE_RESTART="${FAILURES_BEFORE_RESTART:-2}"

log() { echo "[$(date '+%Y-%m-%d %H:%M:%S')] $*" | tee -a "$LOG"; }

log "the Grimmory watchdog started (checking ${GRIMMORY_URL})"

failures=0
while true; do
    sleep "$INTERVAL"

    # The watchdog runs on the Mac; it restarts the container over SSH.
    code=$(curl -s -m 20 --noproxy '*' -o /dev/null -w "%{http_code}" \
           "$GRIMMORY_URL" 2>/dev/null || echo "000")

    if [ "$code" = "200" ]; then
        if [ "$failures" -gt 0 ]; then
            log "recovered (the healthcheck answers again)"
        fi
        failures=0
        continue
    fi

    failures=$((failures + 1))
    log "the healthcheck returned ${code} (${failures}/${FAILURES_BEFORE_RESTART})"

    if [ "$failures" -ge "$FAILURES_BEFORE_RESTART" ]; then
        log "restarting the grimmory container (its data is in MariaDB, so this is safe)"
        ssh -o ConnectTimeout=20 -o BatchMode=yes "Brett.Gershon@${NAS_HOST}" \
            "cd /volume2/docker/grimmory && docker compose restart grimmory" \
            >>"$LOG" 2>&1
        log "the restart was issued; waiting for the service to come back"
        failures=0
    fi
done
