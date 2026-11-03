#!/usr/bin/env python3
"""Robust download helper for EdgeLLM models.

Motivation: the Mac Studio Python environment occasionally fails TLS
verification with the default urllib/macOS cert bundle while requests/certifi
works fine. This helper uses huggingface_hub with the certifi CA bundle and
optional hf_transfer acceleration.

Usage:
    python3 harness/download_helper.py --repo mlx-community/Qwen3-8B-Instruct-4bit --local-dir experiments/exp-001/models/mlx/Qwen3-8B-Instruct-4bit
    python3 harness/download_helper.py --repo unsloth/Qwen3-8B-Instruct-GGUF --include '*Q4_K_M.gguf' --local-dir experiments/exp-001/models/llama.cpp/qwen3-8b-q4_k_m
"""

import argparse
import os
import sys
from pathlib import Path

try:
    import certifi
    from huggingface_hub import snapshot_download, hf_hub_download
except ImportError as e:
    print(
        "Missing dependency. Install with:\n"
        "  pip3 install huggingface_hub certifi hf-transfer\n"
        f"Original error: {e}",
        file=sys.stderr,
    )
    sys.exit(1)


ROOT = Path("/Users/brettgershon/.openclaw/workspace/projects/edgelldesk")


def main():
    parser = argparse.ArgumentParser(description="Download models for EdgeLLM.")
    parser.add_argument("--repo", required=True, help="HuggingFace repo id")
    parser.add_argument("--local-dir", required=True, type=Path, help="Destination directory (relative paths resolved from project root)")
    parser.add_argument("--include", nargs="*", default=None, help="Glob patterns to include")
    parser.add_argument("--exclude", nargs="*", default=None, help="Glob patterns to exclude")
    parser.add_argument("--filename", help="Single file to download via hf_hub_download instead of snapshot_download")
    parser.add_argument("--resume", action="store_true", default=True, help="Resume incomplete downloads")
    args = parser.parse_args()

    # Force certifi bundle for all Python TLS operations in this process.
    os.environ.setdefault("SSL_CERT_FILE", certifi.where())
    os.environ.setdefault("REQUESTS_CA_BUNDLE", certifi.where())
    os.environ.setdefault("CURL_CA_BUNDLE", certifi.where())

    dest = args.local_dir
    if not dest.is_absolute():
        dest = ROOT / dest
    dest.mkdir(parents=True, exist_ok=True)

    kwargs = {
        "repo_id": args.repo,
        "local_dir": str(dest),
        "resume_download": args.resume,
    }
    if args.filename:
        path = hf_hub_download(filename=args.filename, **kwargs)
        print(f"Downloaded: {path}")
    else:
        if args.include:
            kwargs["allow_patterns"] = args.include
        if args.exclude:
            kwargs["ignore_patterns"] = args.exclude
        path = snapshot_download(**kwargs)
        print(f"Downloaded snapshot to: {path}")


if __name__ == "__main__":
    main()
