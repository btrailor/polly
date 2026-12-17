#!/usr/bin/env python3
"""Daemonize the MLX server so it survives the launchd wrapper exiting."""
import os
import subprocess
import sys
import time

PORT = 8889
HOST = "127.0.0.1"
MODEL = "/Users/brettgershon/mnt/polly-workspace/models/syntaxis/conductor-router-v1/fused"
PYTHON = "/Users/brettgershon/.unsloth/studio/unsloth_studio/bin/python"
LOG_DIR = "/Users/brettgershon/.openclaw/workspace/main/syntaxis/finetuning/logs"
STDOUT_LOG = f"{LOG_DIR}/conductor-router-server-{PORT}-stdout.log"
STDERR_LOG = f"{LOG_DIR}/conductor-router-server-{PORT}-stderr.log"

def is_server_running():
    try:
        result = subprocess.run(
            ["lsof", "-t", "-Pi", f"{PORT}", "-sTCP:LISTEN"],
            capture_output=True, text=True, timeout=5
        )
        return result.returncode == 0 and bool(result.stdout.strip())
    except Exception:
        return False

if is_server_running():
    print(f"MLX Conductor Router server already running on port {PORT}")
    sys.exit(0)

os.makedirs(LOG_DIR, exist_ok=True)
env = {
    "HOME": "/Users/brettgershon",
    "USER": "brettgershon",
    "PYTHONUNBUFFERED": "1",
    "TOKENIZERS_PARALLELISM": "false",
    "PATH": "/Users/brettgershon/.unsloth/studio/unsloth_studio/bin:/opt/homebrew/bin:/opt/homebrew/sbin:/usr/bin:/bin:/usr/sbin:/sbin",
}

with open(STDOUT_LOG, "a") as out, open(STDERR_LOG, "a") as err:
    proc = subprocess.Popen(
        [
            PYTHON, "-m", "mlx_lm", "server",
            "--model", MODEL,
            "--host", HOST,
            "--port", str(PORT),
            "--log-level", "INFO",
        ],
        stdout=out,
        stderr=err,
        start_new_session=True,
        env=env,
    )

print(f"Started MLX server (pid {proc.pid}); detaching from launchd...")

# Wait briefly for the port to come up
for i in range(30):
    if is_server_running():
        print(f"MLX Conductor Router server listening on http://{HOST}:{PORT}/v1")
        sys.exit(0)
    time.sleep(1)

print(f"ERROR: server did not bind to port {PORT} within 30 seconds", file=sys.stderr)
sys.exit(1)
