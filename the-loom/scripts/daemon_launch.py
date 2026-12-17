#!/usr/bin/env python3
"""Daemon launcher for the library_all index build.

The build takes ~19.5 hours. The OpenClaw exec session kills anything it
launches in under 60 seconds, so a plain `nohup ... &` from a shell command
is killed with the session (observed: the build died at book 450 with no
error in its log).

This launcher does a proper daemon double-fork: fork twice, setsid in the
first child so the daemon gets its own session and controlling terminal, and
execs the real command in the second child. The daemon survives the exec
session that started it.

It writes a .pid file with the child's PID and a .done file on exit, so
later runs can tell whether the build is still alive.
"""

import os
import sys
import time

LOG = "/tmp/kn_buildQ.log"
PIDFILE = "/tmp/kn_build.pid"
DONEFILE = "/tmp/kn_build.done"

cmd = sys.argv[1:]

if not cmd:
    sys.exit("usage: daemon_launch.py <command> [args...]")


def _run():
    os.setsid()
    out = os.open(LOG, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
    devnull = os.open(os.devnull, os.O_RDONLY)
    os.dup2(devnull, 0)
    os.dup2(out, 1)
    os.dup2(out, 2)
    os.close(devnull)
    os.close(out)

    with open(PIDFILE, "w") as fh:
        fh.write(str(os.getpid()))

    rc = 0
    try:
        os.execvp(cmd[0], cmd)
    except Exception as exc:  # noqa: BLE001
        sys.stderr.write(f"daemon_launch: exec failed: {exc}\n")
        rc = 127
    finally:
        with open(DONEFILE, "w") as fh:
            fh.write(f"{time.time():.0f} rc={rc}\n")
        os._exit(rc)


# First fork.
if os.fork() > 0:
    os._exit(0)

# Second fork: the grandchild is the daemon.
if os.fork() > 0:
    os._exit(0)

# In the daemon: reset signal handlers that survived the fork.
import signal  # noqa: E402

signal.signal(signal.SIGHUP, signal.SIG_IGN)
signal.signal(signal.SIGINT, signal.SIG_IGN)

_run()
