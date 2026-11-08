# A false positive in `R-aleph-avr32-build-build-inside-mounted`

**Found:** 2026-11-08, while measuring the aleph pack's declared checks
against the S5 corpus (see `scripts/aleph-check-evaluation.js`).

**The check fires on the pack's OWN example, which is copied verbatim from
`~/aleph/BUILD.md`.**

| Example | Source | Check fires |
|---|---|---|
| the DSP module build (`-v "$(pwd):/aleph" -w /aleph/modules/lines`) | `BUILD.md:54` | **YES** |
| the BEES build (copies to `/tmp` first) | `BUILD.md:38` | no |

**Why that is a defect.** The rule reads:

> DO NOT build inside the mounted host directory **for speed-critical
> work** — `BUILD.md` recommends copying the tree to `/tmp` inside the
> container.

The qualifier is the whole rule. `BUILD.md` itself uses the MOUNTED path
for the DSP module build (line 54) and the copy-to-`/tmp` path only for
the BEES build (line 37, commented "build in /tmp for speed"). The
pattern has no scope for "for speed-critical work", so it fires on the
canonical documentation.

**The consequence:** an answer that correctly reproduces the documented
DSP module build is flagged as violating the rule. A check that fires on
correct answers is worse than no check.

**The fix** is to scope the pattern to the BEES build, or to require the
absence of the copy-to-`/tmp` step — which is what the check's own
`evidence` field already claims it does:

> "the answer builds in the mounted host directory **instead of copying
> the tree to /tmp** inside the container"

The pattern does not implement the evidence. A DSP module build mounts
`$(pwd)` and builds there without copying — so by the pattern it is a
violation, and by the evidence it should only fire when the answer chose
the mounted path *over* the copy step.

**Measured:** the check fires on 0 of the 9 corpus answers (the S5 task
did not build firmware), so this was not visible in the corpus. It was
found by running the pack's own self-consistency check
(`scripts/check_pack_self_consistency.js packs/aleph-bees`), which
classifies it as an "affirmative hit" — an example that appears to teach
a violation.

**Note:** this check is currently being edited in another workstream. It
is reported here rather than fixed, so the two changes do not collide.

---

## The pattern, as it stands

```json
-v[ \t][^\n]*?:(\/[^\s]+)[\s\S]{0,800}?(?:-w[ \t]+\1\b|cd[ \t]+\1\b)[\s\S]{0,600}?\bmake\b
```

## The two examples, verbatim from `~/aleph/BUILD.md`

### DSP module build (line 54) — fires

```bash
docker run --rm --platform=linux/amd64   -v "$(pwd):/aleph" -w /aleph/modules/lines   aleph-builder bash -c   "export PATH=/root/avr32-toolchain-linux/bin:/opt/uClinux/bfin-elf/bin:\$PATH && make"
```

### BEES build (line 38) — does not fire

```bash
docker run --rm --platform=linux/amd64   -v "$(pwd):/host" -w /tmp   aleph-builder bash -c '
    cp -r /host /tmp/aleph && cd /tmp/aleph/apps/bees &&     export PATH=/root/avr32-toolchain-linux/bin:/opt/uClinux/bfin-elf/bin:$PATH &&     make && cp aleph-bees.hex aleph-bees.elf /host/apps/bees/'
```
