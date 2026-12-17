#!/usr/bin/env python3
"""

# Canonical NAS artifact tree:
#   base/ : /Users/brettgershon/mnt/polly-workspace/models/syntaxis/conductor-router-v1/base

Convert the local cached unsloth/Qwen3-8B-GGUF Q4_K_M checkpoint into
bfloat16 safetensors on external storage so mlx_lm.lora can train it
natively on Apple Silicon.
"""
import os
import sys
import time
import logging
from pathlib import Path

os.environ.setdefault("UNSLOTH_FORCE_GPU_PATH", "1")
os.environ.setdefault("UNSLOTH_FORCE_CPU", "1")

import torch
import unsloth
from unsloth import FastLanguageModel

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(message)s")

BASE_GGUF_DIR = Path(
    "~/.cache/huggingface/hub/models--unsloth--Qwen3-8B-GGUF/"
    "snapshots/a6adef130ffb23ddaf1a62fec9dced968c9bc482"
).expanduser()
GGUF_FILE = "Qwen3-8B-Q4_K_M.gguf"
OUTPUT_DIR = Path("/Users/brettgershon/mnt/polly-workspace/models/syntaxis/conductor-router-v1/base")
MAX_SEQ_LENGTH = 4096


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    logging.info("Loading GGUF from %s/%s", BASE_GGUF_DIR, GGUF_FILE)
    model, tokenizer = FastLanguageModel.from_pretrained(
        model_name=str(BASE_GGUF_DIR),
        gguf_file=GGUF_FILE,
        max_seq_length=MAX_SEQ_LENGTH,
        dtype=None,
        load_in_4bit=False,
    )
    logging.info("Loaded model: %s", model.__class__.__name__)
    logging.info("Current dtype: %s", next(model.parameters()).dtype)

    logging.info("Casting model to bfloat16")
    model = model.to(torch.bfloat16)

    logging.info("Saving bfloat16 base model to %s", OUTPUT_DIR)
    model.save_pretrained(str(OUTPUT_DIR), safe_serialization=True)
    tokenizer.save_pretrained(str(OUTPUT_DIR))
    logging.info("Conversion complete: %s", OUTPUT_DIR)


if __name__ == "__main__":
    main()
