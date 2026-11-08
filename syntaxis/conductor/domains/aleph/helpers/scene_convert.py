#!/usr/bin/env python3
"""Run the host-side Aleph scene converter with expanded paths.

The converter lives in the Aleph tree at tools/scene_converter.py and
mirrors the in-firmware conversion in apps/bees/src/scene_convert.c.

This wrapper exists for one reason: the conductor passes parameters
through the environment, and a tilde that arrives through a parameter
expansion is not expanded by the shell. Expanding it here keeps the
manifest free of host-specific absolute paths.

Usage:
    scene_convert.py --repo ~/aleph --input OLD.scn --output NEW.scn
"""
import argparse
import os
import subprocess
import sys

CONVERTER_REL = os.path.join("tools", "scene_converter.py")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default="~/aleph")
    ap.add_argument("--input", required=True)
    ap.add_argument("--output", required=True)
    args = ap.parse_args()

    repo = os.path.abspath(os.path.expanduser(args.repo))
    converter = os.path.join(repo, CONVERTER_REL)
    if not os.path.exists(converter):
        sys.stderr.write(
            "FAIL: scene converter not found\n  expected=%s\n" % converter)
        return 3

    cmd = [
        sys.executable,
        converter,
        os.path.expanduser(args.input),
        os.path.expanduser(args.output),
    ]
    return subprocess.call(cmd)


if __name__ == "__main__":
    sys.exit(main())
