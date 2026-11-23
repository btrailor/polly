"""Is the dropped-connection fault specific to Python's `requests`?

curl and Node's fetch (undici -- the stack React Native's fetch is built
on) both succeed repeatedly on a reused connection, while Python `requests`
fails roughly 40% of the time. `requests` uses urllib3, which is a
different HTTP stack again.

If only urllib3 fails, this is a client-library interaction with
Cloudflare's edge -- not a server-side fault at all -- and the practical
question becomes whether the Supernote plugin is affected.

The plugin uses React Native's fetch, which is implemented in OkHttp on
Android and NSURLSession on iOS. Node's undici is not the same as either,
so the test below also exercises a Go-like client (curl) and reports the
HTTP version negotiated, since a version mismatch is a common cause of
"connection closed without response" on reused connections.
"""

import http.client
import ssl
import subprocess

HOST = "taskhub.digitalartifacts.studio"
PATH = "/login"
ROUNDS = 10

print("=== 1. python http.client (stdlib, urllib3-like) on a reused connection ===")
ctx = ssl.create_default_context()
try:
    ctx.load_verify_locations("/etc/ssl/cert.pem")
except Exception:  # noqa: BLE001
    pass

ok = fail = 0
versions = set()
for _ in range(ROUNDS):
    conn = None
    try:
        conn = http.client.HTTPSConnection(HOST, 443, context=ctx, timeout=30)
        conn.request("GET", PATH, headers={"User-Agent": "Mozilla/5.0 Chrome/120"})
        r1 = conn.getresponse()
        r1.read()
        versions.add(f"{r1.version}/20")
        conn.request("GET", PATH, headers={"User-Agent": "Mozilla/5.0 Chrome/120"})
        r2 = conn.getresponse()
        r2.read()
        ok += 1
    except Exception:  # noqa: BLE001
        fail += 1
    finally:
        if conn:
            try:
                conn.close()
            except Exception:  # noqa: BLE001
                pass
print(f"  ok={ok} fail={fail}   http versions seen: {sorted(versions)}")

print("\n=== 2. curl, one connection, two requests (-: reuses the connection) ===")
ok = fail = 0
for _ in range(ROUNDS):
    r = subprocess.run(
        ["curl", "-s", "-o", "/dev/null", "-w", "%{http_code} %{http_version}\n",
         "-m", "30", f"https://{HOST}{PATH}", f"https://{HOST}{PATH}"],
        capture_output=True, text=True, timeout=90,
    )
    lines = [ln for ln in r.stdout.splitlines() if ln.strip()]
    if len(lines) >= 2 and all(" 200" in ln or ln.startswith("200") for ln in lines[:2]):
        ok += 1
    else:
        fail += 1
print(f"  ok={ok} fail={fail}")

print("\n=== 3. curl FORCING HTTP/1.1 (no h2) ===")
ok = fail = 0
for _ in range(ROUNDS):
    r = subprocess.run(
        ["curl", "-s", "--http1.1", "-o", "/dev/null", "-w", "%{http_code}\n",
         "-m", "30", f"https://{HOST}{PATH}", f"https://{HOST}{PATH}"],
        capture_output=True, text=True, timeout=90,
    )
    lines = [ln for ln in r.stdout.splitlines() if ln.strip()]
    if len(lines) >= 2 and all(ln == "200" for ln in lines[:2]):
        ok += 1
    else:
        fail += 1
print(f"  ok={ok} fail={fail}")

print("\n=== 4. curl FORCING HTTP/2 ===")
ok = fail = 0
for _ in range(ROUNDS):
    r = subprocess.run(
        ["curl", "-s", "--http2", "-o", "/dev/null", "-w", "%{http_code}\n",
         "-m", "30", f"https://{HOST}{PATH}", f"https://{HOST}{PATH}"],
        capture_output=True, text=True, timeout=90,
    )
    lines = [ln for ln in r.stdout.splitlines() if ln.strip()]
    if len(lines) >= 2 and all(ln == "200" for ln in lines[:2]):
        ok += 1
    else:
        fail += 1
print(f"  ok={ok} fail={fail}")

print("\n=== 5. node fetch (undici) ===")
js = f"""
const u = "https://{HOST}{PATH}";
(async () => {{
  let ok = 0, fail = 0;
  for (let i = 0; i < {ROUNDS}; i++) {{
    try {{
      const a = await fetch(u);
      await a.text();
      const b = await fetch(u);
      await b.text();
      if (b.status === 200) ok++; else fail++;
    }} catch (e) {{ fail++; }}
  }}
  console.log(`  ok=${{ok}} fail=${{fail}}`);
}})();
"""
r = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=180)
print(r.stdout.strip() or r.stderr.strip()[:300])
