#!/usr/bin/env python3
"""Download the Qwen4-35B-A3B-MLX-4bit base model — run ON THE NAS.

WHY THIS RUNS ON THE NAS
-----------------------

The Studio reaches huggingface.co through the OpenClaw secret-egress-proxy.
That proxy refuses large CONNECTs intermittently ("curl (56) CONNECT tunnel
failed, response 407"), which cost this download days of retries and
produced a corrupted shard before it was caught.

The NAS reaches huggingface.co DIRECTLY — no proxy, no egress policy, no
CONNECT handshake to be refused. Measured on the NAS:
  - 104,857,600 bytes at 62.7 MB/s for a single ranged request
  - a 200 from the API with no proxy in the path

So the base model is fetched on the NAS, into the NAS artifact tree, and
the Studio reads it over the SMB mount it already has. The bytes never
cross the proxy at all.

THE RESUME MODEL
----------------

Bytes land in a `.part` side file. It is promoted into the real file only
when it is COMPLETE. Nothing is appended to the real file, and a failed
attempt never discards the bytes it fetched.

  - The range is requested EXPLICITLY (`-r {offset}-`). `--continue-at -`
    does not work against a freshly signed CDN url: curl sends no Range
    header, the CDN answers 200 with the whole file, and curl appends it.
  - The offset is the size of the PART file, not the destination.
  - Each attempt writes to its own file, so a retry never truncates what
    the previous attempt fetched.
  - A failed attempt KEEPS its bytes; they are folded into the part file.
  - `curl -o` truncates, so the range response goes to the part file and
    is never written over an existing one.
  - Stall detection aborts a transfer that stops moving.

Usage (on the NAS):
    python3 download_base_model_nas.py [--dest /volume1/polly-workspace/models/syntaxis/syntaxis-worker-v1/base]
"""

import argparse
import json
import os
import random
import subprocess
import sys
import time
from pathlib import Path

REPO_ID = "unsloth/Qwen4-35B-A3B-MLX-4bit"
MAX_RETRIES = 40
RETRY_DELAY = 10
STALL_SPEED_LIMIT = 102400   # 100 KB/s
STALL_SPEED_TIME = 30        # seconds
RATE_LIMIT = "8M"

DEFAULT_DEST = Path("/volume1/polly-workspace/models/syntaxis/syntaxis-worker-v1/base")


def log(msg: str) -> None:
    print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg}", flush=True)


def remote_url(filename: str) -> str:
    return f"https://huggingface.co/{REPO_ID}/resolve/main/{filename}"


def resolve_cdn_url(url: str) -> str:
    """Resolve the HF redirect chain to the signed CDN url.

    Uses HEAD, not GET. A hop that points at the FILE rather than at
    another redirect would otherwise download the entire 4.9 GB shard
    just to discover there is no further redirect.
    """
    current = url
    for _ in range(4):
        # HEAD first: a hop that points at the FILE would otherwise
        # download the entire shard just to discover there is no further
        # redirect.
        #
        # But the /api/resolve-cache/ hop answers HEAD with 200 and NO
        # redirect -- it is the final URL for the metadata files, and the
        # shard hop needs one more GET to discover its signed CDN url.
        # So when HEAD reports 200 with no redirect, try GET as well, and
        # only then conclude this is the final URL.
        redirect = ""
        try:
            cmd = ["curl", "-s", "-I", "-o", "/dev/null", "-w", "%{redirect_url}", current]
            result = subprocess.run(cmd, check=True, capture_output=True, timeout=20, text=True)
            redirect = (result.stdout or "").strip()
        except Exception:
            pass

        if not redirect.startswith("http"):
            try:
                cmd = ["curl", "-s", "-r", "0-0", "-o", "/dev/null", "-w", "%{redirect_url}", current]
                result = subprocess.run(cmd, check=True, capture_output=True, timeout=20, text=True)
                redirect = (result.stdout or "").strip()
            except Exception:
                return current

        if not redirect.startswith("http"):
            return current
        current = redirect
    return current


def expected_size(filename: str) -> int | None:
    """Content-Length of the real file, or None if it cannot be determined.

    The HEAD must target the resolved CDN url. `curl -I -L` on the
    resolve url reports the length of the 302 redirect BODY (1108 bytes),
    which would make every file look complete the moment it exceeded
    that size -- that is how a 1.2 GB shard was once published as if it
    were the full 4.9 GB one.
    """
    url = resolve_cdn_url(remote_url(filename))
    for _ in range(5):
        cmd = ["curl", "-s", "-I", url]
        try:
            result = subprocess.run(cmd, check=True, capture_output=True, timeout=20, text=True)
        except Exception:
            time.sleep(5)
            continue
        for line in (result.stdout or "").splitlines():
            if line.lower().startswith("content-length:"):
                try:
                    size = int(line.split(":", 1)[1].strip())
                except ValueError:
                    break
                if size < 4096:
                    # A redirect body, not a model shard.
                    return None
                return size
        break
    return None


def is_complete(path: Path, size: int | None) -> bool:
    """True when the file is present and the right size.

    When the size could not be determined, a file that already exists and
    is non-empty is treated as complete for the small metadata files
    (config.json, tokenizer.json, ...) -- those are a few hundred KB and
    re-fetching them in a retry loop is pure noise. Model shards are never
    treated this way: they are only ever considered complete when their
    size is known AND matches.
    """
    if not path.exists() or path.stat().st_size == 0:
        return False
    if size is None:
        # Only trust an unknown size for a small file.
        return path.stat().st_size < 1024 * 1024
    return path.stat().st_size == size


def download_file(filename: str, dest_dir: Path) -> bool:
    dest = dest_dir / filename
    part = dest.with_suffix(dest.suffix + ".part")
    want = expected_size(filename)

    if is_complete(dest, want):
        log(f"skip {filename} (complete)")
        return True
    if part.exists() and is_complete(part, want):
        os.replace(part, dest)
        log(f"promoted {filename} from a complete .part")
        return True

    for attempt in range(1, MAX_RETRIES + 1):
        have = part.stat().st_size if part.exists() else 0
        if want is not None and have >= want:
            os.replace(part, dest)
            log(f"done {filename} ({dest.stat().st_size / 1e9:.2f} GB)")
            return True
        if want is None and 0 < have < 1024 * 1024:
            os.replace(part, dest)
            log(f"done {filename} ({dest.stat().st_size} bytes, size unknown)")
            return True

        if attempt > 1:
            time.sleep(random.randint(3, 12))

        url = resolve_cdn_url(remote_url(filename))
        attempt_part = part.with_suffix(part.suffix + f".try{attempt}")
        cmd = [
            "curl",
            "--max-time", "0",
            "--speed-limit", str(STALL_SPEED_LIMIT),
            "--speed-time", str(STALL_SPEED_TIME),
            "--limit-rate", RATE_LIMIT,
            "-r", f"{have}-",
            "-o", str(attempt_part),
            url,
        ]
        log(f"{filename} attempt {attempt}/{MAX_RETRIES} from {have / 1e9:.2f} GB")

        try:
            subprocess.run(cmd, check=True)
        except subprocess.CalledProcessError as e:
            fetched = attempt_part.stat().st_size if attempt_part.exists() else 0
            if fetched:
                with open(part, "ab") as out, open(attempt_part, "rb") as fh:
                    while True:
                        chunk = fh.read(16 * 1024 * 1024)
                        if not chunk:
                            break
                        out.write(chunk)
            attempt_part.unlink(missing_ok=True)
            log(f"  failed ({e}); {fetched / 1e9:.2f} GB kept for resume")
            time.sleep(RETRY_DELAY * (2 ** min(attempt - 1, 3)) + random.randint(0, 10))
            continue

        if attempt_part.exists():
            with open(part, "ab") as out, open(attempt_part, "rb") as fh:
                while True:
                    chunk = fh.read(16 * 1024 * 1024)
                    if not chunk:
                        break
                    out.write(chunk)
            attempt_part.unlink(missing_ok=True)

    return False


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dest", default=str(DEFAULT_DEST))
    args = parser.parse_args()
    dest_dir = Path(args.dest)
    dest_dir.mkdir(parents=True, exist_ok=True)

    # The index first: it lists the shards.
    index_name = "model.safetensors.index.json"
    if not download_file(index_name, dest_dir):
        log(f"could not fetch {index_name}")
        return 1

    index_path = dest_dir / index_name
    try:
        data = json.loads(index_path.read_text())
    except Exception as e:
        log(f"could not parse the index: {e}")
        return 1

    shards = []
    for weight_file in data.get("weight_map", {}).values():
        if weight_file not in shards:
            shards.append(weight_file)

    for name in ["config.json", "generation_config.json", "tokenizer.json", "tokenizer_config.json"]:
        download_file(name, dest_dir)

    for shard in sorted(shards):
        if not download_file(shard, dest_dir):
            log(f"FAILED {shard}")
            return 1

    log("all base model files downloaded")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
