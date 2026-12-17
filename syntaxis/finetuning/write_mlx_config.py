#!/usr/bin/env python3
"""Generate a version-specific MLX LoRA config from the v1 template."""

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
    cfg["project_name"] = f"syntaxis-conductor-router-{args.version}"

    pathlib.Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    with open(args.out, "w") as f:
        yaml.dump(cfg, f, default_flow_style=False, sort_keys=False)

    print(f"Wrote config to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
