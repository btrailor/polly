#!/usr/bin/env python3
"""Download the Qwen4-35B-A3B-MLX-4bit base model.

Robust resume/retry with curl. Uses the HuggingFace `hf` CLI only when an
HF_TOKEN is available. Without a token, unauthenticated downloads of large
files are throttled to reduce connection resets.
"""

import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

REPO_ID = "unsloth/Qwen4-35B-A3B-MLX-4bit"
MAX_RETRIES = 10
INITIAL_DELAY = 30  # seconds
CURL_RATE_LIMIT = "2M"  # per unauthenticated shard


def _env_with_token() -> dict:
    env = os.environ.copy()
    token = env.get("HF_TOKEN") or env.get("HUGGINGFACE_HUB_TOKEN")
    if token:
        env["HF_TOKEN"] = token
        env["HUGGINGFACE_HUB_TOKEN"] = token
    return env


def _hf_bin() -> Path | None:
    candidate = Path.home() / ".unsloth/studio/unsloth_studio/bin/hf"
    if candidate.exists():
        return candidate
    return shutil.which("hf")


def _remote_url(repo_id: str, filename: str) -> str:
    return f"https://huggingface.co/{repo_id}/resolve/main/{filename}"


def _expected_size(repo_id: str, filename: str) -> int | None:
    """Use curl HEAD to learn the Content-Length for a file."""
    url = _remote_url(repo_id, filename)
    cmd = ["curl", "-I", "-L", "-s", url]
    env = _env_with_token()
    token = env.get("HF_TOKEN")
    if token:
        cmd += ["-H", f"Authorization: Bearer {token}"]
    try:
        result = subprocess.run(cmd, check=True, capture_output=True, text=True)
        for line in result.stdout.splitlines():
            if line.lower().startswith("content-length:"):
                size_str = line.split(":", 1)[1].strip()
                return int(size_str)
    except Exception:
        return None
    return None


def _is_complete(dest: Path, expected_size: int | None) -> bool:
    if not dest.exists() or dest.stat().st_size == 0:
        return False
    if expected_size is None:
        # Without a known size we assume non-empty files are complete for
        # small metadata files; shard resumption is handled by curl -C -.
        return True
    return dest.stat().st_size == expected_size


def _hf_download(repo_id: str, filename: str, dest_dir: Path) -> bool:
    """Try `hf download` when a token is available."""
    env = _env_with_token()
    if not env.get("HF_TOKEN"):
        return False
    hf_bin = _hf_bin()
    if not hf_bin:
        return False
    dest = dest_dir / filename
    cmd = [
        str(hf_bin), "download", repo_id, filename,
        "--local-dir", str(dest_dir),
    ]
    try:
        print(f"[hf] {filename}")
        subprocess.run(cmd, check=True, env=env, capture_output=True)
        if dest.exists() and dest.stat().st_size > 0:
            print(f"Done: {dest} ({dest.stat().st_size / 1e9:.2f} GB)")
            return True
    except subprocess.CalledProcessError as e:
        print(f"[hf] failed for {filename}: {e.returncode}", file=sys.stderr)
        if e.stderr:
            print(e.stderr.decode("utf-8", errors="ignore")[-500:], file=sys.stderr)
    return False


def _curl_download_file(repo_id: str, filename: str, dest_dir: Path, expected_size: int | None) -> None:
    url = _remote_url(repo_id, filename)
    dest = dest_dir / filename
    dest.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "curl", "-L", "--retry", "5", "--continue-at", "-",
        "--max-time", "0",
        "--progress-bar",
    ]
    env = _env_with_token()
    token = env.get("HF_TOKEN")
    if token:
        cmd += ["-H", f"Authorization: Bearer {token}"]
    else:
        cmd += ["--limit-rate", CURL_RATE_LIMIT]
    cmd += ["-o", str(dest), url]

    for attempt in range(1, MAX_RETRIES + 1):
        if expected_size is not None and dest.exists():
            remaining = expected_size - dest.stat().st_size
            if remaining <= 0:
                print(f"Done: {dest} ({dest.stat().st_size / 1e9:.2f} GB)")
                return
            print(f"[curl] {filename} attempt {attempt}/{MAX_RETRIES} ({dest.stat().st_size / 1e9:.2f} GB done, ~{remaining / 1e9:.2f} GB left)")
        else:
            print(f"[curl] {filename} attempt {attempt}/{MAX_RETRIES}...")
        try:
            subprocess.run(cmd, check=True)
            print(f"Done: {dest} ({dest.stat().st_size / 1e9:.2f} GB)")
            return
        except subprocess.CalledProcessError as e:
            print(f"WARN: attempt {attempt} failed for {filename}: {e}", file=sys.stderr)
            if attempt == MAX_RETRIES:
                raise
            delay = INITIAL_DELAY * (2 ** (attempt - 1))
            print(f"Retrying in {delay} seconds...", file=sys.stderr)
            time.sleep(delay)


def download_file(repo_id: str, filename: str, dest_dir: Path) -> None:
    dest = dest_dir / filename
    expected_size = _expected_size(repo_id, filename)
    if _is_complete(dest, expected_size):
        print(f"Skipping complete {filename}")
        return
    if dest.exists() and dest.stat().st_size > 0:
        print(f"Resuming {filename} ({dest.stat().st_size / 1e9:.2f} GB already)")
    if _hf_download(repo_id, filename, dest_dir):
        return
    _curl_download_file(repo_id, filename, dest_dir, expected_size)


def _files_to_download(repo_id: str, dest_dir: Path) -> list[str]:
    """Return the list of files to fetch, reading shard names from the index."""
    base_files = [
        "config.json",
        "generation_config.json",
        "tokenizer.json",
        "tokenizer_config.json",
        "model.safetensors.index.json",
    ]
    # Ensure the index is present first so we can discover shards from it.
    download_file(repo_id, "model.safetensors.index.json", dest_dir)
    index_path = dest_dir / "model.safetensors.index.json"
    shards: list[str] = []
    if index_path.exists():
        with index_path.open() as f:
            data = json.load(f)
        seen = set()
        for weight_file in data.get("weight_map", {}).values():
            if weight_file not in seen:
                seen.add(weight_file)
                shards.append(weight_file)
    else:
        print("ERROR: could not read model index", file=sys.stderr)
        sys.exit(1)
    return base_files[:-1] + ["model.safetensors.index.json"] + sorted(shards)


def main() -> int:
    # Resolve the NAS root the same way retrain_worker.sh does, so the two
    # scripts can never disagree about where the artifacts live.
    #
    # /Volumes is root-owned on this machine and a non-root process cannot
    # create the mount point there, so the share actually lives at
    # $HOME/mnt/polly-workspace. NAS_ROOT overrides both.
    nas_root = os.environ.get("NAS_ROOT")
    if not nas_root:
        if Path("/Volumes/polly-workspace").is_dir():
            nas_root = "/Volumes/polly-workspace"
        else:
            nas_root = str(Path.home() / "mnt" / "polly-workspace")

    dest_dir = Path(nas_root) / "models" / "syntaxis" / "syntaxis-worker-v1" / "base"
    dest_dir.mkdir(parents=True, exist_ok=True)
    if not os.environ.get("HF_TOKEN") and not os.environ.get("HUGGINGFACE_HUB_TOKEN"):
        print(
            "WARNING: no HF_TOKEN set. Large file downloads may be rate-limited. "
            "Set HF_TOKEN in the environment or pass it to this script.",
            file=sys.stderr,
        )
    files = _files_to_download(REPO_ID, dest_dir)
    for filename in files:
        try:
            download_file(REPO_ID, filename, dest_dir)
        except subprocess.CalledProcessError as e:
            print(f"ERROR downloading {filename}: {e}", file=sys.stderr)
            return 1
    print("All base model files downloaded.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
