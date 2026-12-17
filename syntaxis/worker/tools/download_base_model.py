#!/usr/bin/env python3
"""Download the Qwen4-35B-A3B-MLX-4bit base model.

Robust resume/retry with curl. Uses the HuggingFace `hf` CLI only when an
HF_TOKEN is available. Without a token, unauthenticated downloads of large
files are throttled to reduce connection resets.
"""

import json
import os
import random
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

REPO_ID = "unsloth/Qwen4-35B-A3B-MLX-4bit"
# Attempts per shard. The connection through the egress proxy is refused
# intermittently (407), and each refusal now costs one attempt because
# curl's internal --retry was removed -- so this is set generously.
MAX_RETRIES = 40
INITIAL_DELAY = 30  # seconds

# Pause between download attempts.
#
# The OpenClaw egress proxy rate-limits by refusing CONNECT (407). Firing
# retries back to back keeps it in that state, so every attempt fails the
# same way and the transfer never advances. 20s, doubling to 160s, gives
# it room to recover.
RETRY_DELAY = 30

# How many times to re-attempt a shard that has not reached its expected
# size. Each round resumes from the bytes already on disk, so a round is
# cheap when it makes progress.
MAX_SHARD_ROUNDS = 20

# Stall detection: abort a transfer that moves less than CURL_SPEED_LIMIT
# bytes/sec for CURL_SPEED_TIME seconds.
CURL_SPEED_LIMIT = 102400   # 100 KB/s
CURL_SPEED_TIME = 30        # seconds
# Rate limit for unauthenticated downloads.
#
# This was 2M (2 MB/s). At that rate a 5 GB shard takes ~42 minutes, and
# the OpenClaw secret-egress-proxy in front of huggingface.co drops the
# long-lived connection before the transfer finishes -- which is what
# produced the "curl (18) transfer closed" and "curl (56) CONNECT tunnel
# failed" failures on 2026-12-16 and 2026-12-17.
#
# HuggingFace's guidance for unauthenticated large-file fetches is to
# keep the transfer moving without saturating the link. 8M finishes a
# shard in ~10 minutes, which stays well inside the proxy's connection
# lifetime.
#
# With HF_TOKEN set this limit is not applied at all -- the authenticated
# path gets the provider's full bandwidth.
CURL_RATE_LIMIT = "8M"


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


def _resolve_cdn_url(url: str) -> str:
    """Resolve a HuggingFace resolve/ URL to its CDN URL.

    WHY THIS EXISTS

    huggingface.co/.../resolve/main/<file> answers with a 302 to a
    signed CDN URL (us.aws.cdn.hf.co). Fetching that with `curl -L` sends
    the Range header through the redirect hop, and the OpenClaw
    secret-egress-proxy in front of it refuses that combination:

      curl: (56) CONNECT tunnel failed, response 407

    with zero bytes transferred. Small API calls are unaffected, which is
    why this looked like a flaky network rather than a header problem.

    Resolving the redirect FIRST and then fetching the CDN URL directly
    works: the same request returns 206 Partial Content and streams
    normally. Measured 2026-12-17: a 1 MB range came back at 2.4 MB/s
    direct from the CDN, and 0 bytes with -L through the redirect.

    Falls back to the original URL if the redirect cannot be resolved, so
    a transient failure here does not abort the download.
    """
    # Follow the redirect chain by hand.
    #
    # huggingface.co sometimes answers with a 307 to an /api/resolve-cache/
    # URL, which then answers with a 302 to the signed CDN URL. Asking
    # curl for one hop at a time (and following until we stop being
    # redirected) reaches the CDN every time.
    #
    # `curl -L` would also follow the chain, but it re-sends the Range
    # header through the hops, which the egress proxy refuses.
    current = url
    for _ in range(3):
        try:
            # HEAD, not GET. A hop that points at the FILE (rather than
            # at another redirect) would otherwise download the whole
            # shard -- 4.9 GB -- just to discover there is no further
            # redirect. That is what made resolution hang: measured, the
            # second hop timed out at 20s while transferring the shard.
            cmd = ["curl", "-s", "-I", "-o", "/dev/null", "-w", "%{redirect_url}", current]
            result = subprocess.run(
                cmd,
                check=True,
                env=_env_with_token(),
                capture_output=True,
                timeout=20,
            )
            redirect = result.stdout.decode("utf-8", errors="ignore").strip()
        except Exception as e:  # noqa: BLE001 - fall back to the plain URL
            print(f"[cdn] could not resolve redirect for {current}: {e}", file=sys.stderr)
            # A refused CONNECT can leave curl hanging. Retry the hop a
            # couple of times quickly before giving up on the whole
            # resolution -- the proxy refuses intermittently, not
            # permanently.
            for _ in range(3):
                try:
                    result = subprocess.run(
                        cmd, check=True, env=_env_with_token(),
                        capture_output=True, timeout=20,
                    )
                    redirect = result.stdout.decode("utf-8", errors="ignore").strip()
                    break
                except Exception:
                    time.sleep(3)
            else:
                return url
        if not redirect.startswith("http"):
            # No further redirect: this is the final URL.
            return current
        current = redirect
    return current


def _expected_size(repo_id: str, filename: str) -> int | None:
    """Learn the real Content-Length for a file.

    Resolve the redirect to the CDN URL first and HEAD that.

    `curl -I -L <resolve-url>` reports the Content-Length of the 302
    redirect BODY (1112 bytes on the HF redirect), not of the file. That
    made every file look wrong: config.json was "expected" to be 264
    bytes but is 227325, and every shard was "expected" to be 1112
    bytes. The size check then rejected complete downloads and looped
    forever.

    The CDN URL answers with the file's own Content-Length.
    """
    url = _resolve_cdn_url(_remote_url(repo_id, filename))
    cmd = ["curl", "-I", "-s", url]
    env = _env_with_token()
    token = env.get("HF_TOKEN")
    if token:
        cmd += ["-H", f"Authorization: Bearer {token}"]
    # Retry the HEAD a few times. A single refusal from the egress proxy
    # must not leave the size unknown -- that is what allowed a truncated
    # shard to be promoted.
    result = None
    for _ in range(5):
        try:
            result = subprocess.run(cmd, check=True, capture_output=True, text=True)
            break
        except Exception:
            time.sleep(5)

    if result is not None:
        for line in result.stdout.splitlines():
            if line.lower().startswith("content-length:"):
                size_str = line.split(":", 1)[1].strip()
                size = int(size_str)
                # GUARD: the redirect body is ~1.1 KB. If the CDN could
                # not be resolved, the HEAD lands on the 302 and reports
                # THAT length -- which would make every file "complete"
                # the moment it exceeded 1108 bytes, and promote a
                # truncated shard.
                #
                # Measured 2026-12-17: a shard was promoted at
                # 1,266,131,778 bytes when the real size is
                # 5,203,052,688, because the size check had been handed
                # the redirect body length.
                #
                # Anything this small is not a model shard, so treat it as
                # "size unknown" rather than as a real size.
                if size < 4096:
                    return None
                return size
    return None


def _is_complete(dest: Path, expected_size: int | None) -> bool:
    """True when the file (or its .part side file) is already complete."""
    part = dest.with_suffix(dest.suffix + ".part")
    for candidate in (dest, part):
        if not candidate.exists() or candidate.stat().st_size == 0:
            continue
        if expected_size is None:
            # Without a known size we assume non-empty files are complete
            # for small metadata files.
            return True
        if candidate.stat().st_size == expected_size:
            return True
    return False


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
    """Download one file, resuming across failures.

    THE RESUME MODEL
    ----------------
    Bytes land in a `.part` side file. A part file is only promoted into
    the real file once it is COMPLETE. Nothing is ever appended to the
    real file, and a failed attempt never deletes the bytes it fetched.

    This is the arrangement that actually works, and each part of it was
    arrived at by fixing a specific failure:

    - The CDN URL is re-resolved on EVERY attempt. The signed URL carries
      an Expires timestamp; reusing a stale one gave "curl (18) transfer
      closed" every time.

    - The range is requested EXPLICITLY (`-r {offset}-`). `--continue-at -`
      does not work here: against a freshly signed CDN url curl sends no
      Range header at all, the CDN answers 200 with the whole file, and
      curl appends it -- producing a 5.2 GB file from a 2.99 GB partial,
      and corrupting the very file it was meant to complete.

    - The range offset is the size of the PART file, not the destination.
      The destination is only written once, atomically, at the end.

    - A failed attempt KEEPS its part file. Deleting it discarded every
      byte of a long transfer the moment the connection dropped.

    - `curl -o` truncates, so the range response goes to the part file and
      is never written over the top of an existing one.

    - Stall detection aborts a transfer that stops moving instead of
      hanging until the connection times out.
    """
    dest = dest_dir / filename
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_suffix(dest.suffix + ".part")
    env = _env_with_token()
    token = env.get("HF_TOKEN")

    for attempt in range(1, MAX_RETRIES + 1):
        # Space out the first few attempts too. Restarting the script
        # immediately after a failure fires a request straight into a
        # proxy that is still refusing, which is how the transfer used to
        # sit at the same byte offset for hours.
        if attempt > 1:
            time.sleep(random.randint(5, 20))

        have = part.stat().st_size if part.exists() else 0

        # Promote only when the size is KNOWN and the file matches it.
        #
        # When expected_size is None the size could not be determined, so
        # there is no way to tell a complete file from a truncated one.
        # Promoting in that case is how a 1.2 GB shard was published as
        # if it were the full 4.9 GB one. Fail closed: keep fetching and
        # let the caller's own check decide.
        if expected_size is not None and have >= expected_size:
            os.replace(part, dest)
            print(f"Done: {dest} ({dest.stat().st_size / 1e9:.2f} GB)")
            return

        if expected_size is None:
            print(
                f"[curl] {filename}: size unknown; cannot verify completion.",
                file=sys.stderr,
            )

        url = _resolve_cdn_url(_remote_url(repo_id, filename))

        cmd = [
            # NO `--retry` here on purpose.
            #
            # curl's internal retry fires IMMEDIATELY with no delay, so a
            # refused CONNECT (407) is retried several times in a row
            # before curl gives up. That keeps the proxy in its
            # rate-limited state for the whole attempt and is why the
            # outer loop saw "no progress" while an identical manual
            # request succeeded immediately.
            #
            # All retrying is done by the outer loop, which waits
            # RETRY_DELAY between attempts and re-resolves the signed URL
            # each time.
            "curl",
            "--max-time", "0",
            "--speed-limit", str(CURL_SPEED_LIMIT),
            "--speed-time", str(CURL_SPEED_TIME),
            "--progress-bar",
        ]
        if token:
            cmd += ["-H", f"Authorization: Bearer {token}"]
        else:
            cmd += ["--limit-rate", CURL_RATE_LIMIT]
        cmd += ["-r", f"{have}-"]

        # Write to a FRESH attempt file each time.
        #
        # `curl -o` truncates, so a retry that writes to the same path
        # wipes the bytes the previous attempt had fetched -- which is
        # exactly the "no progress" loop this file is meant to avoid.
        # Each attempt therefore gets its own file, and on failure the
        # bytes it DID fetch are folded into the part file before the
        # next attempt starts.
        attempt_part = part.with_suffix(part.suffix + f".try{attempt}")
        cmd += ["-o", str(attempt_part), url]

        if have > 0:
            print(
                f"[curl] {filename} attempt {attempt}/{MAX_RETRIES} "
                f"({have / 1e9:.2f} GB already fetched, resuming)",
                file=sys.stderr,
            )

        try:
            subprocess.run(cmd, check=True)
            # The attempt file holds bytes starting at the range offset.
            # Append it to the part file.
            if attempt_part.exists():
                with open(part, "ab") as out, open(attempt_part, "rb") as fh:
                    while True:
                        chunk = fh.read(16 * 1024 * 1024)
                        if not chunk:
                            break
                        out.write(chunk)
                attempt_part.unlink(missing_ok=True)
        except subprocess.CalledProcessError as e:
            # Fold whatever this attempt fetched into the part file, so
            # the bytes survive even though curl aborted mid-transfer.
            fetched = attempt_part.stat().st_size if attempt_part.exists() else 0
            if fetched > 0:
                with open(part, "ab") as out, open(attempt_part, "rb") as fh:
                    while True:
                        chunk = fh.read(16 * 1024 * 1024)
                        if not chunk:
                            break
                        out.write(chunk)
            attempt_part.unlink(missing_ok=True)

            landed = part.stat().st_size if part.exists() else 0
            print(f"WARN: attempt {attempt} failed for {filename}: {e}", file=sys.stderr)

            if attempt == MAX_RETRIES:
                raise

            # ALWAYS pause before the next attempt.
            #
            # The previous version retried IMMEDIATELY when an attempt had
            # made progress, and with no pause at all when it had not. That
            # hammered the egress proxy: the same request that succeeded
            # by hand returned "curl (56) CONNECT tunnel failed, response
            # 407" when fired back to back, and the retry loop sat at the
            # same byte offset making no progress.
            #
            # The proxy recovers on its own -- a manual retry of the exact
            # same offset returned 206 with 4.5 GB at 107 MB/s while the
            # script was failing. So the fix is to space the attempts out
            # and let it recover, not to retry harder.
            if landed > have:
                print(
                    f"[curl] {filename}: {landed / 1e9:.2f} GB fetched so far, kept for resume.",
                    file=sys.stderr,
                )
            else:
                print(
                    f"[curl] {filename}: no progress, retrying with a fresh URL.",
                    file=sys.stderr,
                )

            # Jittered backoff.
            #
            # The proxy refuses large CONNECTs when it has been asked for
            # one too recently. Identical requests succeed by hand while
            # the script fails, so the trigger is HOW OFTEN the script
            # asks, not what it asks for. A fixed backoff still lines the
            # retries up with whatever else is hitting the proxy, so the
            # wait is randomised and grows.
            delay = int(RETRY_DELAY * (2 ** min(attempt - 1, 3)))
            delay += random.randint(0, 15)
            print(f"Retrying in {delay} seconds...", file=sys.stderr)

    # Exhausted the retries.
    if part.exists():
        raise subprocess.CalledProcessError(
            MAX_RETRIES,
            "curl",
            f"{filename} incomplete: {part.stat().st_size / 1e9:.2f} GB of {expected_size / 1e9:.2f} GB",
        )
    raise subprocess.CalledProcessError(MAX_RETRIES, "curl", f"{filename} failed")


def download_file(repo_id: str, filename: str, dest_dir: Path) -> None:
    dest = dest_dir / filename
    expected_size = _expected_size(repo_id, filename)
    part = dest.with_suffix(dest.suffix + ".part")

    if _is_complete(dest, expected_size):
        # A complete .part file from a previous run is promoted here.
        if not dest.exists() and part.exists() and (
            expected_size is None or part.stat().st_size == expected_size
        ):
            os.replace(part, dest)
        print(f"Skipping complete {filename}")
        return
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
        # Keep retrying the SAME shard until it is genuinely complete.
        #
        # The connection through the OpenClaw egress proxy drops partway
        # through a large shard, and curl reports that as exit 18/56. The
        # partial bytes stay in the .part file, so the right response is
        # to try again -- not to move on to the next shard and leave this
        # one short.
        dest = dest_dir / filename
        part = dest.with_suffix(dest.suffix + ".part")
        expected_size = _expected_size(repo_id=REPO_ID, filename=filename)

        rounds = 0
        while rounds < MAX_SHARD_ROUNDS:
            rounds += 1
            try:
                download_file(REPO_ID, filename, dest_dir)
            except subprocess.CalledProcessError as e:
                have = part.stat().st_size if part.exists() else 0
                if dest.exists():
                    have = dest.stat().st_size
                want = expected_size or 0
                print(
                    f"ERROR downloading {filename} (round {rounds}/{MAX_SHARD_ROUNDS}): {e}",
                    file=sys.stderr,
                )
                print(
                    f"       {have / 1e9:.2f} GB of {want / 1e9:.2f} GB fetched; retrying.",
                    file=sys.stderr,
                )
                time.sleep(INITIAL_DELAY * min(rounds, 4))
                continue

            # Verify the file really is the size the provider advertises.
            have = dest.stat().st_size if dest.exists() else 0
            if expected_size is None or have == expected_size:
                break
            print(
                f"WARNING: {filename} finished but is "
                f"{have / 1e9:.2f} GB, expected {expected_size / 1e9:.2f} GB; retrying.",
                file=sys.stderr,
            )
            time.sleep(INITIAL_DELAY)
        else:
            print(f"ERROR: gave up on {filename} after {MAX_SHARD_ROUNDS} rounds.", file=sys.stderr)
            return 1

    print("All base model files downloaded.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
