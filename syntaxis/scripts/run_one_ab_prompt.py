"""Run ONE prompt's A/B and append it to an existing report.

The full 13-prompt run was cut short by the session's command timeout
after 12 of 13 prompts. Rather than re-running 12 completed prompts
(each takes minutes), this runs the one missing prompt and appends it.

The runner appends to a report file, so the cleanest approach is to run
the A/B for a single prompt by pointing the runner at a temporary
pack-relative validation config that contains only that prompt, then
merge the resulting section into the main report.

Simpler and safer: run the runner with a temporary pack directory whose
validation.json holds only the missing prompt, writing to a temp
report, then splice the "## Prompt N:" section into the main report and
re-derive the summary with summarize_ab_report.py.
"""
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SYN = Path('/Users/brettgershon/.openclaw/workspace/projects/syntaxis')
PACK = SYN / 'packs' / 'creative-prose'
RUNNER = SYN / 'scripts' / 'run-ab-validation.js'


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('--report', required=True)
    ap.add_argument('--prompt-label', required=True)
    ap.add_argument('--num-ctx', default='32768')
    ap.add_argument('--timeout-ms', default='900000')
    args = ap.parse_args()

    report = (SYN / args.report).resolve() if not Path(args.report).is_absolute() else Path(args.report)
    cfg = json.loads((PACK / 'validation.json').read_text())

    # Find the missing prompt by label.
    target = None
    for p in cfg['prompts']:
        if p['label'] == args.prompt_label:
            target = p
            break
    if target is None:
        print(f'ERROR: no prompt labelled {args.prompt_label!r}', file=sys.stderr)
        return 1

    # A temporary pack that is the real pack plus a single-prompt config.
    tmp = Path(tempfile.mkdtemp(prefix='ab-one-'))
    try:
        tmp_pack = tmp / 'creative-prose'
        shutil.copytree(PACK, tmp_pack)
        one = dict(cfg)
        one['prompts'] = [target]
        (tmp_pack / 'validation.json').write_text(json.dumps(one, indent=2, ensure_ascii=False))

        tmp_report = tmp / 'one.md'
        cmd = [
            'node', str(RUNNER),
            '--pack', str(tmp_pack),
            '--report', str(tmp_report),
            '--num-ctx', args.num_ctx,
            '--timeout-ms', args.timeout_ms,
        ]
        print('  running:', ' '.join(cmd))
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=7200)
        print(proc.stdout[-3000:])
        if proc.returncode != 0:
            print('  STDERR:', proc.stderr[-2000:], file=sys.stderr)
            return proc.returncode

        text = tmp_report.read_text()

        # Splice the new prompt section into the main report, before the
        # summary (or at the end if there is none).
        m = re.search(r'^## Prompt \d+: ', text, re.M)
        if not m:
            print('ERROR: the single-prompt run produced no prompt section', file=sys.stderr)
            return 1
        section = text[m.start():]
        # Drop the summary/verdict that the runner appended to the temp
        # report -- the summarizer will recompute them.
        cut = re.search(r'^## Summary', section, re.M)
        if cut:
            section = section[:cut.start()]

        main_text = report.read_text()
        summary_at = re.search(r'^## Summary', main_text, re.M)
        if summary_at:
            main_text = main_text[:summary_at.start()] + section + '\n' + main_text[summary_at.start():]
        else:
            main_text = main_text.rstrip() + '\n\n' + section
        report.write_text(main_text)
        print(f'  appended the prompt section to {report}')
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == '__main__':
    sys.exit(main())
