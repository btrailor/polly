#!/usr/bin/env python3
"""
supernote_upload.py -- put an ebook into the Supernote CLOUD.

Why this exists
---------------
Brett has a Supernote cloud running on the NAS
(http://192.168.1.233:19072). It was completely unused: no files, no
equipment, and no working mailer. The cloud's own web UI would need a
real inbox to receive a verification code, and Brett's cloud account
already exists with the username "Brett Gershon"
(brett.gershon@gmail.com) but with no password we knew.

This script does the whole flow with no mailbox and no GUI, and it is
VERIFIED end to end: a 1 MB epub went in, and the file appeared on disk
with a matching f_user_file row (correct size and MD5).

The flow
--------
  1. log in          POST /official/user/account/login/new
  2. request a code  POST /user/mail/validcode
  3. read the code   from redis (the cloud has no working mailer, so it
                     is never actually mailed -- it is logged too)
  4. validate it     POST /user/check/validcode
  5. apply           POST /file/upload/apply   -> a signed URL
  6. POST the bytes  to that URL as multipart/form-data, field "file"
  7. finish          POST /file/upload/finish

Details that cost time to find
------------------------------
- The password is hashed TWICE, differently:
    registration stores MD5(password)
    login sends       SHA256(MD5(password) + randomCode)
  where randomCode comes from /official/user/query/random/code.
- The upload is a POST, not a PUT, and the body is multipart/form-data
  with the field named "file". The frontend's own helper
  (uploadFileLocal in function.vue) does exactly this.
- The upload URL is used AS-IS -- it already contains the API base, so
  prefixing it again gives a 404.
- The root directory cannot be an upload target ("Cannot be operated
  from the root directory!"). Use a real folder id -- the built-in
  INBOX folder id is 919207418741653504.
- `epub` and `pdf` are both in the cloud's FILE_TYPE, so books are
  first-class uploads. FILE_MAX is 1 GB.
- /file/delete is a SOFT delete into the recycle bin. Call
  /file/recycle/clear afterwards to actually remove it.

Usage:
    ./supernote_upload.py --password '...'  <file.epub> [more...]
    ./supernote_upload.py --password '...' --folder-id 919207418741653504 <file>
    ./supernote_upload.py --password '...' --list
"""

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

CLOUD = "http://192.168.1.233:19072/api"
NAS = "Brett.Gershon@192.168.1.233"
REDIS_PASSWORD = "3CDdi3iz3FBfHIEwz9yhyzzY"

# The cloud's built-in folders, discovered from
# POST /file/folder/list/query {"directoryId":"0","idList":["0"]}
FOLDERS = {
    "INBOX": "919207418741653504",
    "Note": "919207418653573120",
    "Document": "919207417579831296",
    "Export": "919207418699710464",
    "Screenshot": "919207418720681984",
    "Mystyle": "919207418678738944",
}


def ssh(cmd, timeout=90):
    r = subprocess.run(
        ["ssh", "-o", "ConnectTimeout=20", "-o", "BatchMode=yes", NAS, cmd],
        capture_output=True, timeout=timeout)
    return r.stdout.decode("utf-8", "replace")


def post(path, body, token=None, timeout=60):
    cmd = ["curl", "-s", "-m", str(timeout), "--noproxy", "*", "-X", "POST",
           "-H", "Content-Type: application/json"]
    if token:
        cmd += ["-H", f"x-access-token: {token}"]
    cmd += ["-d", json.dumps(body), CLOUD + path]
    r = subprocess.run(cmd, capture_output=True, timeout=timeout + 15)
    try:
        return json.loads(r.stdout.decode("utf-8", "replace"))
    except ValueError:
        return {"_raw": r.stdout.decode("utf-8", "replace")[:400]}


def redis_get(key):
    out = ssh(f"docker exec supernote-redis redis-cli -a '{REDIS_PASSWORD}' "
               f"--no-auth-warning GET '{key}' 2>/dev/null")
    return out.strip().strip('"')


def login(email, password):
    """Log in. The password is MD5'd, then SHA256'd with a random code."""
    md5pw = hashlib.md5(password.encode()).hexdigest()
    rc = post("/official/user/query/random/code",
              {"countryCode": "+1", "account": email})
    rand, ts = rc.get("randomCode"), rc.get("timestamp")
    if not rand:
        return None, f"the random code failed: {rc}"
    pw = hashlib.sha256((md5pw + rand).encode()).hexdigest()
    rl = post("/official/user/account/login/new", {
        "countryCode": "+1", "account": email, "password": pw,
        "browser": "Polly/1.0", "equipment": "1", "loginMethod": "1",
        "timestamp": ts, "language": "en"})
    if not rl.get("success"):
        return None, f"the login failed: {rl.get('errorMsg')} ({rl.get('errorCode')})"
    return rl.get("token"), None


def ensure_code(email):
    """The cloud has no working mailer, so the code is never mailed.

    It IS written to redis, and the key is the address + '_validCode'.
    """
    post("/user/mail/validcode", {"language": "en", "email": email})
    import time
    time.sleep(3)
    code = redis_get(f"{email}_validCode")
    if not code:
        return None, "the verification code was not found in redis"
    rv = post("/user/check/validcode",
              {"validCode": code, "validCodeKey": f"{email}_validCode"})
    if not rv.get("success"):
        return None, f"the code was rejected: {rv}"
    return code, None


def upload(path, token, directory_id):
    """Upload one file. Returns (ok, message)."""
    path = Path(path)
    if not path.exists():
        return False, "the file does not exist"
    data = path.read_bytes()
    md5 = hashlib.md5(data).hexdigest()
    name = path.name.strip()

    ap = post("/file/upload/apply", {
        "size": len(data), "fileName": name,
        "directoryId": directory_id, "md5": md5})
    if not ap.get("success"):
        return False, f"the apply failed: {ap.get('errorMsg')} ({ap.get('errorCode')})"
    url, inner = ap.get("fullUploadUrl"), ap.get("innerName")

    # POST (not PUT) the bytes as multipart/form-data, field "file".
    r = subprocess.run(
        ["curl", "-s", "-m", "600", "--noproxy", "*", "-X", "POST",
         "-H", f"x-access-token: {token}", "-F", f"file=@{path}", url],
        capture_output=True, timeout=640)
    try:
        res = json.loads(r.stdout.decode("utf-8", "replace"))
    except ValueError:
        return False, f"the upload returned: {r.stdout[:200]!r}"
    if not res.get("success"):
        return False, f"the upload failed: {res.get('errorMsg')} ({res.get('errorCode')})"

    fin = post("/file/upload/finish", {
        "directoryId": directory_id, "fileName": name,
        "fileSize": len(data), "innerName": inner, "md5": md5})
    if not fin.get("success"):
        return False, f"the finish failed: {fin.get('errorMsg')} ({fin.get('errorCode')})"
    return True, f"{name} -> the folder {directory_id} ({len(data):,} bytes)"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="*")
    ap.add_argument("--email", default="brett.gershon@gmail.com")
    ap.add_argument("--password", required=True,
                    help="the cloud account password (not stored)")
    ap.add_argument("--folder", default="INBOX", choices=sorted(FOLDERS),
                    help="the target folder (default INBOX)")
    ap.add_argument("--folder-id", default=None,
                    help="an explicit folder id, overriding --folder")
    ap.add_argument("--list", action="store_true",
                    help="list the cloud's folders and files")
    args = ap.parse_args()

    token, err = login(args.email, args.password)
    if not token:
        print(f"  {err}")
        if "code" in (err or "").lower() or "expired" in (err or "").lower():
            code, cerr = ensure_code(args.email)
            if cerr:
                print(f"  {cerr}")
            else:
                print(f"  the verification code is {code}")
        return 1
    print(f"  logged in as {args.email}")

    if args.list:
        r = post("/file/folder/list/query",
                 {"directoryId": "0", "idList": ["0"]}, token=token)
        for f in (r.get("folderVOList") or []):
            print(f"    {f.get('fileName'):16} id={f.get('id')}")
        c = post("/file/capacity/query", {}, token=token)
        print(f"  the capacity: {c.get('usedCapacity')} of {c.get('totalCapacity')} bytes")
        return 0

    if not args.files:
        ap.error("give at least one file, or --list")

    directory_id = args.folder_id or FOLDERS[args.folder]
    ok = 0
    for f in args.files:
        good, msg = upload(f, token, directory_id)
        print(f"  {'OK ' if good else 'ERR'} {msg}")
        ok += good
    print(f"\n  {ok} of {len(args.files)} uploaded")
    return 0 if ok == len(args.files) else 1


if __name__ == "__main__":
    raise SystemExit(main())
