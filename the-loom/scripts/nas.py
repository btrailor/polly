#!/usr/bin/env python3
"""
nas.py -- where the NAS lives.

Why this exists
---------------
The NAS (DXP4800-DA81) was at 192.168.1.199 until 2026-12-10, when its
DHCP lease moved it to 192.168.1.233. Every script that hard-coded the
old address silently stopped working -- and because a hostname is
stable while a lease is not, the fix is to use the hostname.

    DXP4800-DA81.local   ->  192.168.1.233

The .local name resolves over mDNS/Bonjour, so it works from the Mac
without any /etc/hosts entry.

If the hostname ever stops resolving, fall back to the IP -- but check
the IP first, because a stale IP is exactly the failure this module
exists to prevent.
"""

import os
import shutil
import socket
import subprocess

NAS_HOSTNAME = os.environ.get("NAS_HOST", "DXP4800-DA81.local")
NAS_FALLBACK_IP = os.environ.get("NAS_IP", "192.168.1.233")
NAS_USER = os.environ.get("NAS_USER", "Brett.Gershon")

# The ports the NAS serves.
GRIMMORY_PORT = 6060
SUPERNOTE_CLOUD_PORT = 19072
SUPERNOTE_INTERNAL_PORT = 18072
CALIBRE_PORT = 5005


def nas_address() -> str:
    """The NAS's address: the hostname if it resolves, else the fallback IP."""
    try:
        socket.getaddrinfo(NAS_HOSTNAME, None)
        return NAS_HOSTNAME
    except socket.gaierror:
        return NAS_FALLBACK_IP


def ssh_target() -> str:
    """The user@host argument for ssh and scp."""
    return f"{NAS_USER}@{nas_address()}"


def grimmory_base() -> str:
    return f"http://{nas_address()}:{GRIMMORY_PORT}/api/v1"


def cloud_base() -> str:
    return f"http://{nas_address()}:{SUPERNOTE_CLOUD_PORT}"


def reachable(host: str = None, port: int = GRIMMORY_PORT, timeout: int = 3) -> bool:
    """Can we open a TCP connection to this host and port?"""
    import socket as _socket
    host = host or nas_address()
    try:
        with _socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def resolve_report() -> str:
    """A one-line summary of where the NAS is and whether it answers."""
    addr = nas_address()
    resolved = ""
    try:
        resolved = socket.gethostbyname(addr)
    except OSError:
        resolved = "(unresolved)"
    ok = reachable()
    return (f"the NAS: {NAS_USER}@{addr} ({resolved}); "
            f"Grimmory on :{GRIMMORY_PORT} "
            f"{'reachable' if ok else 'NOT reachable'}")


if __name__ == "__main__":
    print(resolve_report())
