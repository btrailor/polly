#!/usr/bin/env python3
"""Generate a version-specific Ollama Modelfile for the Syntaxis Worker model."""

import argparse
import pathlib
import re


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--template", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--gguf", required=True)
    parser.add_argument("--version", required=True)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    with open(args.template, "r") as f:
        text = f.read()

    text = re.sub(r"^FROM .*$", f"FROM {args.gguf}", text, flags=re.MULTILINE)
    text = text.replace("syntaxis-worker-v1", f"syntaxis-worker-{args.version}")

    pathlib.Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    with open(args.out, "w") as f:
        f.write(text)

    print(f"Wrote Modelfile to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
