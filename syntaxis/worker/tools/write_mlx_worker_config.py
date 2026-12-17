#!/usr/bin/env python3
"""Generate a version-specific MLX LoRA config for the Syntaxis Worker model."""

import argparse
import os
import pathlib

import yaml


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--template", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--base-model", required=True)
    parser.add_argument("--adapter-dir", required=True)
    parser.add_argument("--data-dir", required=True)
    parser.add_argument("--iters", type=int, required=True)
    parser.add_argument("--version", required=True)
    parser.add_argument("--max-seq-length", type=int, default=4096)
    parser.add_argument("--rank", type=int, default=16)
    parser.add_argument("--learning-rate", type=float, default=2.0e-4)
    parser.add_argument("--epochs", type=int, default=1,
                        help="Epochs to run; used only to label the project name")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    with open(args.template, "r") as f:
        cfg = yaml.safe_load(f)

    cfg["model"] = args.base_model
    cfg["adapter_path"] = args.adapter_dir
    cfg["data"] = args.data_dir
    cfg["iters"] = args.iters
    cfg["save_every"] = max(1, args.iters // 3)
    cfg["learning_rate"] = args.learning_rate
    cfg["max_seq_length"] = args.max_seq_length
    cfg["lora_parameters"]["rank"] = args.rank
    cfg["project_name"] = f"syntaxis-worker-{args.version}"
    # Ensure batch size 1 for the large 35B model to fit in memory.
    cfg["batch_size"] = 1
    cfg["grad_checkpoint"] = True

    pathlib.Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    with open(args.out, "w") as f:
        yaml.dump(cfg, f, default_flow_style=False, sort_keys=False)

    print(f"Wrote worker config to {args.out}")
    print(f"  base_model={args.base_model}")
    print(f"  adapter_dir={args.adapter_dir}")
    print(f"  data_dir={args.data_dir}")
    print(f"  iters={args.iters}")
    print(f"  max_seq_length={args.max_seq_length}")
    print(f"  rank={args.rank}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
