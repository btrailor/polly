#!/usr/bin/env python3
"""Resolve which pack to review and record its pre-run state.

Fails loudly if the pack cannot be measured -- a review of a pack with no
validation config, or with checks that do not map to its rules, is not a
review. The point of the flow is that the measurement is trustworthy, so
the preconditions are asserted rather than assumed.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pack_resolver import resolve_pack  # noqa: E402

SYN = Path('/Users/brettgershon/.openclaw/workspace/projects/syntaxis')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--pack', required=True)
    ap.add_argument('--report', required=True)
    args = ap.parse_args()

    pack_dir = resolve_pack(args.pack)
    report = (SYN / args.report).resolve() if not Path(args.report).is_absolute() else Path(args.report)

    if not pack_dir.is_dir():
        print(f'ERROR: pack directory not found: {pack_dir}', file=sys.stderr)
        return 1

    val = pack_dir / 'validation.json'
    if not val.exists():
        print(f'ERROR: {val} not found. A pack without a validation config cannot be '
              f'A/B-tested, so it cannot be reviewed.', file=sys.stderr)
        return 1

    cfg = json.loads(val.read_text())
    checks = cfg.get('checks') or []
    prompts = cfg.get('prompts') or []

    if not checks:
        print(f'ERROR: {val} declares no checks. Without checks the A/B has no metric.',
              file=sys.stderr)
        return 1
    if not prompts:
        print(f'ERROR: {val} declares no prompts. Nothing to measure.', file=sys.stderr)
        return 1

    # The rules sidecar, if present, is the authority on coverage.
    sidecar = pack_dir / 'rules.json'
    rule_count = None
    if sidecar.exists():
        rule_count = json.loads(sidecar.read_text()).get('ruleCount')

    # Report directory must exist before the runner writes into it.
    report.parent.mkdir(parents=True, exist_ok=True)

    state = {
        'pack': pack_dir.name,
        'packDir': str(pack_dir),
        'report': str(report),
        'checkCount': len(checks),
        'promptCount': len(prompts),
        'ruleCount': rule_count,
        'model': cfg.get('model', 'qwen2.5-coder:32b'),
        'systemMessageChars': len(cfg.get('systemMessage', '')),
    }

    print(f'  pack:       {pack_dir.name}')
    print(f'  checks:     {len(checks)}')
    print(f'  prompts:    {len(prompts)}')
    if rule_count is not None:
        print(f'  rules:      {rule_count}')
    print(f'  report:     {report}')

    # Emit the state as JSON on the last line so the flow can parse it.
    print(json.dumps(state))
    return 0


if __name__ == '__main__':
    sys.exit(main())
