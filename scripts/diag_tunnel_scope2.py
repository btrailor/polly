"""Is the dropped-connection fault specific to the taskhub tunnel, or global?

This machine runs several cloudflared tunnels. If a reused connection over
an unrelated one also drops, the fault is in Cloudflare's edge or in
cloudflared generally, and the remedy is to upgrade cloudflared. If only
the taskhub tunnel drops, that tunnel's setup is at fault.

Uses requests (which reproduces the failure reliably) rather than raw
sockets.
"""

import requests

TARGETS = [
    ("taskhub (proxy -> NAS Task Hub)", "https://taskhub.digitalartifacts.studio/login"),
    ("taskhub-site (static, SAME tunnel)", "https://taskhub-site.digitalartifacts.studio/"),
    ("gateway (OpenClaw gateway)", "https://gateway.digitalartifacts.studio/"),
    ("obsidian-livesync", "https://livesync.digitalartifacts.studio/"),
]

ROUNDS = 8


def trial(label: str, url: str) -> tuple[int, int]:
    ok = fail = 0
    for _ in range(ROUNDS):
        s = requests.Session()
        s.headers["User-Agent"] = "Mozilla/5.0 Chrome/120 Safari/537.36"
        try:
            s.get(url, timeout=40)
            r = s.get(url, timeout=40)
            if r.status_code < 500:
                ok += 1
            else:
                fail += 1
        except Exception:  # noqa: BLE001
            fail += 1
    rate = 100 * fail / ROUNDS
    print(f"  {label:38} second-request ok={ok} fail={fail}  (~{rate:.0f}% drop)")
    return ok, fail


print("=== TWO REQUESTS ON ONE SESSION, per host ===")
results = {}
for label, url in TARGETS:
    results[label] = trial(label, url)

print("\n=== SUMMARY ===")
for label, (ok, fail) in results.items():
    state = "AFFECTED" if fail else "healthy"
    print(f"  {label:38} {state} ({fail}/{ROUNDS} dropped)")
