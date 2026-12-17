#!/usr/bin/env python3
"""

# Canonical NAS artifact tree:
#   base/   : /Volumes/polly-workspace/models/syntaxis/conductor-router-v1/base
#   adapter/: /Volumes/polly-workspace/models/syntaxis/conductor-router-v1/adapter
#   gguf/   : /Volumes/polly-workspace/models/syntaxis/conductor-router-v1/gguf

Fuse the trained MLX LoRA adapter back into the bfloat16 base model and
export a GGUF file that the Unsloth server can load.
"""
import os
import sys
import json
import time
import logging
from pathlib import Path

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(message)s")

BASE_MODEL = Path("/Volumes/polly-workspace/models/syntaxis/conductor-router-v1/base")
ADAPTER_PATH = Path("/Volumes/polly-workspace/models/syntaxis/conductor-router-v1/adapter")
GGUF_PATH = Path("/Volumes/polly-workspace/models/syntaxis/conductor-router-v1/gguf/conductor-router-v1-q8_0.gguf")


def main():
    logging.info("Fusing adapter into base model and exporting GGUF")
    logging.info("Base model : %s", BASE_MODEL)
    logging.info("Adapter    : %s", ADAPTER_PATH)
    logging.info("GGUF output: %s", GGUF_PATH)

    import subprocess

    cmd = [
        sys.executable,
        "-m",
        "mlx_lm",
        "fuse",
        "--model",
        str(BASE_MODEL),
        "--adapter-path",
        str(ADAPTER_PATH),
        "--export-gguf",
        "--gguf-path",
        str(GGUF_PATH),
        "--trust-remote-code",
    ]
    logging.info("Running: %s", " ".join(cmd))
    result = subprocess.run(cmd, check=True)
    logging.info("Export complete: %s", GGUF_PATH)
    return 0


if __name__ == "__main__":
    sys.exit(main())
