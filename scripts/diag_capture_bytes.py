"""Capture the EXACT request bytes each client sends, and diff them.

node's HTTP/1.1 and HTTP/2 clients both reuse a connection 8/8. Python
`requests` fails it consistently. The protocol is not the difference, so
the difference must be in what they put on the wire.

This runs a throwaway listener that records the raw request bytes each
client sends and answers with a minimal valid response, so the requests
can be compared byte for byte.
"""

import socket
import threading
import time

captured: list[bytes] = []
HOST = "127.0.0.1"
PORT = 8097


def listener() -> None:
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind((HOST, PORT))
    srv.listen(16)
    srv.settimeout(120)
    while True:
        try:
            conn, _ = srv.accept()
        except socket.timeout:
            break
        try:
            conn.settimeout(5)
            data = b""
            while b"\r\n\r\n" not in data:
                c = conn.recv(65536)
                if not c:
                    break
                data += c
            head, _, rest = data.partition(b"\r\n\r\n")
            clen = 0
            for line in head.decode("latin1").split("\r\n")[1:]:
                if line.lower().startswith("content-length:"):
                    clen = int(line.split(":", 1)[1].strip())
            while len(rest) < clen:
                c = conn.recv(65536)
                if not c:
                    break
                rest += c
            captured.append(head)
            conn.sendall(
                b"HTTP/1.1 207 Multi-Status\r\n"
                b"Content-Type: text/xml; charset=utf-8\r\n"
                b"Content-Length: 2\r\n"
                b"\r\n"
                b"ok"
            )
        except Exception:  # noqa: BLE001
            pass
        finally:
            try:
                conn.close()
            except Exception:  # noqa: BLE001
                pass
    srv.close()


threading.Thread(target=listener, daemon=True).start()
time.sleep(0.5)

BODY = '<?xml version="1.0"?><propfind xmlns="DAV:"><prop><current-user-principal/></prop></propfind>'
URL = f"http://{HOST}:{PORT}/radicale/brett/"

print("=== python requests ===")
import requests

s = requests.Session()
s.get(URL, data=BODY.encode(), headers={"Depth": "1", "Content-Type": "application/xml"}, timeout=10)
time.sleep(0.3)
print("  --- captured ---")
for line in captured[-1].decode("latin1").split("\r\n"):
    print("    " + line)

captured.clear()

print("\n=== python urllib3 PoolManager ===")
import urllib3

http = urllib3.PoolManager()
http.request("PROPFIND", URL, body=BODY.encode(), headers={"Depth": "1", "Content-Type": "application/xml"}, timeout=10)
time.sleep(0.3)
print("  --- captured ---")
for line in captured[-1].decode("latin1").split("\r\n"):
    print("    " + line)

captured.clear()

print("\n=== node https (HTTP/1.1) ===")
js = f"""
const https = require('https');
const body = {BODY!r};
const req = https.request({{hostname:'127.0.0.1', port:{PORT}, path:'/radicale/brett/', method:'PROPFIND',
  headers:{{'Depth':'1','Content-Type':'application/xml','Content-Length':String(Buffer.byteLength(body))}}}},
  res => {{ res.resume(); }});
req.on('error', e => console.log('   (err ' + e.message + ')'));
req.end(body);
"""
import subprocess

subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=30)
time.sleep(0.3)
print("  --- captured ---")
for line in captured[-1].decode("latin1").split("\r\n"):
    print("    " + line)
