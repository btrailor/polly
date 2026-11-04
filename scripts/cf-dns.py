#!/usr/bin/env python3
"""Minimal Cloudflare DNS helper for the Task Hub tunnel hostname.

Uses the Argo tunnel token in ~/.cloudflared/cert.pem to authenticate against
the Cloudflare API, so no separate API token has to be created. Only the two
operations needed here are implemented: delete a record by name, and create a
CNAME pointing at a tunnel.
"""

from __future__ import annotations

import argparse
import base64
import json
import re
import urllib.error
import urllib.request
from pathlib import Path

CERT = Path.home() / ".cloudflared" / "cert.pem"
API = "https://api.cloudflare.com/client/v4"


def load_auth() -> tuple[str, str]:
    raw = CERT.read_text()
    token_b64 = re.search(
        r"-----BEGIN ARGO TUNNEL TOKEN-----(.*?)-----END", raw, re.S
    ).group(1).strip()
    data = json.loads(base64.b64decode(token_b64 + "==").decode())
    return data["apiToken"], data["zoneID"]


def call(token: str, method: str, path: str, body: dict | None = None) -> dict:
    req = urllib.request.Request(
        API + path,
        method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode())
    except urllib.error.HTTPError as exc:
        return {"errors": [{"message": exc.read().decode("utf-8", "replace")[:300]}]}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["list", "delete", "create"])
    parser.add_argument("--name", help="DNS record name to delete/create")
    parser.add_argument("--target", help="tunnel ID for CNAME target")
    args = parser.parse_args()

    token, zone = load_auth()

    if args.action == "list":
        out = call(token, "GET", f"/zones/{zone}/dns_records?per_page=100")
        for r in out.get("result", []):
            print(f"  {r['type']:6} {r['name']:50} -> {r.get('content','')[:70]}")
        return 0

    if args.action == "delete":
        out = call(token, "GET", f"/zones/{zone}/dns_records?per_page=100")
        for r in out.get("result", []):
            if r["name"] == args.name:
                res = call(token, "DELETE", f"/zones/{zone}/dns_records/{r['id']}")
                ok = res.get("success")
                print(f"  delete {args.name}: success={ok}")
                return 0 if ok else 1
        print(f"  {args.name}: not found")
        return 0

    if args.action == "create":
        body = {
            "type": "CNAME",
            "name": args.name,
            "content": f"{args.target}.cfargotunnel.com",
            "ttl": 1,
            "proxied": True,
        }
        res = call(token, "POST", f"/zones/{zone}/dns_records", body)
        print(f"  create {args.name} -> {args.target}.cfargotunnel.com: "
              f"success={res.get('success')}")
        if not res.get("success"):
            print("   ", res.get("errors"))
        return 0 if res.get("success") else 1

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
