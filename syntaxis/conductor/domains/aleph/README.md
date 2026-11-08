# Aleph conductor domain

Domain for Aleph / BEES firmware development: the AVR32 operator engine under
`apps/bees`, and the Blackfin DSP modules under `modules/`.

The design principle is that **the tree is the ground truth, not the agent's
description of it**. Every gate here reads files, parses them, or hashes them.
Nothing in this domain trusts a report the agent wrote about itself.

- **State map** — `state-gen.sh` parses the source tree (no toolchain, no
  Docker, under a second) and reports what the tree contains right now.
- **Builds** — run inside the `aleph-builder` container, judged by
  deterministic gates: compile cleanliness, the AVR32 memory budget, operator
  registration, the event handler contract, and a per-object hash diff
  against a recorded baseline.
- **Baseline** — the Aleph tree at HEAD already contains real quirks. Gates
  fail on **new drift**, never on a deviation the baseline already records.

Source tree under examination: `~/aleph` by default.

---

## 1. Layout

```
conductor/domains/aleph/
  manifest.json                 the domain: actions, gates, decision points
  README.md                     this file
  state-gen.sh                  parse-only state map (a gate input)
  gates/
    c-compile.py                validate a BEES container build report
    c-link.py                   validate the linked image against the memory budget
    module-compile.py           validate a Blackfin module container build report
    event-contract.py           event handler table contract
    obj-diff.py                 per-object hash diff against the object baseline
    symbol-registered.py        four-way operator registration contract
  helpers/
    aleph_source.py             shared parsers (makefiles, operator model, events, map)
    gate_common.py              shared gate plumbing (param lookup, baseline, fail/pass)
    build_module.sh             container build: Blackfin module
    capture_build.sh            container build: BEES AVR32 app
    collect_objects.py          object manifest from compiler dependency files
    add_operator.py             apply the five-point operator-add recipe to a tree
    describe_focus.py           monome focus contract emitter
    list_operators.py           operator registration state emitter
    make_baseline.py            baseline generator
    scene_convert.py            host-side scene converter wrapper
  baseline/
    aleph-baseline.json         canonical baseline state   (schema aleph.baseline.v1)
    aleph-objects.json          object baseline provenance  (schema aleph.object-baseline.v1)
  test_operator_identity.py           regression: operator identity from source
  test_operator_identity_negative.py  regression: the checks actually fire
  test_s5_integration.py               regression: the S5 increment end to end
```

---

## 2. Actions

Every action below is currently declared in `manifest.json`. For each one:
its exact trigger phrases, its parameters, the command it runs, the gates that
judge it, its timeout, and the decision point that follows it (if any).

### 2.1 `build_bees`

Build the BEES AVR32 application inside the `aleph-builder` container and
capture a machine-readable build report.

| | |
|---|---|
| **Triggers** | `build bees`, `build firmware`, `compile bees`, `build the avr32 app`, `firmware build` |
| **Command** | `helpers/capture_build.sh --source-dir {{repo}} --out-dir {{build_dir}} --label bees` |
| **Gates** | `c-compile`, `c-link` |
| **Timeout** | `1800` seconds |
| **Decision point** | yes — see §2.8 |

Parameters:

| Name | Type | Default | Required | Meaning |
|---|---|---|---|---|
| `repo` | string | `~/aleph` | no | Aleph source tree |
| `build_dir` | string | `/tmp/aleph-build/bees` | no | Directory the build report is written into |
| `kind` | string | `bees` | no | Build kind, for the compile gate |
| `map` | string | `{{build_dir}}/artifacts/aleph-bees.map` | no | Linker map the `c-link` gate reads |
| `manifest` | string | `{{build_dir}}/objects.json` | no | Object manifest the `obj-diff` gate reads |

The report written to `build_dir`:

```
build_dir/
  meta.json      aleph.build-report.v1 — label, git_head, git_dirty, docker_exit, image, platform
  build.log      full make output, ending with a `make_exit=N` marker
  artifacts/     aleph-bees.elf, aleph-bees.hex, aleph-bees.map
  tree/          the .o and .d files, in their original tree layout
```

### 2.2 `build_module`

Build one Blackfin DSP module (`modules/<module>`) inside the same container,
producing the same report shape.

| | |
|---|---|
| **Triggers** | `build module`, `build dsp module`, `build blackfin module`, `compile module` |
| **Command** | `helpers/build_module.sh --source-dir {{repo}} --out-dir {{build_dir}} --module {{module}}` |
| **Gates** | `module-compile` |
| **Timeout** | `1800` seconds |
| **Decision point** | no |

Parameters:

| Name | Type | Default | Required | Meaning |
|---|---|---|---|---|
| `repo` | string | `~/aleph` | no | Aleph source tree |
| `module` | string | — | **yes** | Module directory name under `modules/` (e.g. `dacs`) |
| `build_dir` | string | `/tmp/aleph-build/module` | no | Directory the build report is written into |
| `kind` | string | `module` | no | Build kind, for the compile gate |

The report shape is identical to `build_bees`, plus `kind` and `module`. The
artefacts are the module's `.ldr` / `.dsc` / `.elf` instead of the BEES trio.
Module builds emit **no dependency files and no AVR32 linker map**, so they are
judged by the module-shaped `module-compile` gate rather than the BEES-shaped
`c-compile`/`c-link` pair. See §5.

### 2.3 `describe_focus_model`

Emit the monome focus contract parsed from `apps/bees/src/net_monome.h` and
`net_monome.c`: the `op_monome_t` shape, the globals that hold focus
ownership, what `net_monome_set_focus` actually does, and the hazards a
subclass must respect (exclusive ownership, the scene-load double call, the
handler and LED-buffer swap, the release path).

| | |
|---|---|
| **Triggers** | `describe focus`, `focus model`, `monome focus contract`, `how does focus work` |
| **Command** | `helpers/describe_focus.py --repo {{repo}}` |
| **Gates** | `exit_zero` |
| **Timeout** | `30` seconds |
| **Decision point** | no |

Parameters: `repo` (string, default `~/aleph`).

Output schema `aleph.focus-contract.v1`, top-level keys: `functions`,
`globals`, `hazards`, `repo`, `rules`, `schema`, `sources`, `struct`.

### 2.4 `list_operators`

Enumerate every operator with its registration state: the `op_id` enum, the
`userOpTypes` list, the `op_registry` table, the on-disk sources, and the
disagreements between them.

Each operator is reported with **both** its registry display label (the
`.name` field, e.g. `"SW"`) and its canonical enum id (e.g. `"eOpSwitch"`),
resolved from the operator's implementation source via its
`.type = eOp...` assignment. `in_enum` is computed from the enum id, never
from the display label. The raw `eOp*` token counts for `op.h` are also
reported, so the canonical operator count can be reconciled with a naive scan.

| | |
|---|---|
| **Triggers** | `enumerate operators`, `list operators`, `operator display labels`, `operator enum ids`, `operator registration`, `operator registry`, `which enum id`, `which operators exist` |
| **Command** | `helpers/list_operators.py --repo {{repo}}` |
| **Gates** | `valid_json_output` |
| **Timeout** | `30` seconds |
| **Decision point** | yes — see §2.8 |

Parameters: `repo` (string, default `~/aleph`).

Output schema `aleph.operator-state.v1`, top-level keys: `counts`,
`disagreements`, `enum_ids`, `enum_token_diagnostics`, `operators`, `overflow`,
`registry_enum_ids`, `registry_labels`, `repo`, `schema`, `user_op_types`.

### 2.5 `convert_scene`

Convert a 0.7.1 Aleph scene file to the 0.8.x format using the host-side
`tools/scene_converter.py`, which mirrors the in-firmware conversion in
`apps/bees/src/scene_convert.c`.

| | |
|---|---|
| **Triggers** | `convert scene`, `upgrade scene`, `scene converter`, `convert a scene file` |
| **Command** | `helpers/scene_convert.py --repo {{repo}} --input {{input}} --output {{output}}` |
| **Gates** | `exit_zero` |
| **Timeout** | `60` seconds |
| **Decision point** | no |

Parameters:

| Name | Type | Default | Required | Meaning |
|---|---|---|---|---|
| `repo` | string | `~/aleph` | no | Aleph source tree |
| `input` | string | — | **yes** | Input scene file (0.7.1 format) |
| `output` | string | — | **yes** | Output scene file (0.8.x format) |

The wrapper expands `~` itself, because the conductor passes parameters
through the environment and a tilde arriving via parameter expansion is not
expanded by the shell.

### 2.6 `check_obj_diff`

Hash-diff the objects of a captured build against the recorded object
baseline and report which sources changed. Use it to prove a change touched
only what it was meant to touch.

| | |
|---|---|
| **Triggers** | `object diff`, `obj diff`, `which objects changed`, `per object hash diff`, `check what changed` |
| **Command** | `helpers/collect_objects.py --build-root {{build_dir}}/tree --out {{build_dir}}/objects.json` |
| **Gates** | `obj-diff` |
| **Timeout** | `120` seconds |
| **Decision point** | yes — see §2.8 |

Parameters:

| Name | Type | Default | Required | Meaning |
|---|---|---|---|---|
| `repo` | string | `~/aleph` | no | Aleph source tree |
| `build_dir` | string | `/tmp/aleph-build/bees` | no | Build report directory holding `tree/` and `objects.json` |
| `expect_changed` | string | `""` | no | Comma-separated source paths allowed to change; empty means none |
| `manifest` | string | `{{build_dir}}/objects.json` | no | Object manifest the `obj-diff` gate compares against the baseline |

`expect_changed` names **sources**, not objects. The gate maps changed
objects back to the source that produced them.

### 2.7 `add_operator`

Apply the five-point operator-add recipe (§6.2) to a tree: append the enum id
to `op.h`, add the `userOpTypes` initializer and the `op_registry` entry in
`op.c`, create the operator source if it does not exist, include the header in
`op_derived.h`, and add the source to `config.mk`.

| | |
|---|---|
| **Triggers** | `add operator`, `new operator`, `create operator` |
| **Command** | `helpers/add_operator.py --repo {{repo}} --enum {{enum_id}} --name {{display_name}} --source {{component}} --dry-run {{dry_run}}` |
| **Gates** | `valid_json_output` |
| **Timeout** | `30` seconds |
| **Decision point** | no |

Parameters: `repo` (string, default `~/aleph`), `enum_id` (string, **required**),
`display_name` (string, **required**), `component` (string, **required**),
`dry_run` (boolean, default `false`).

**The helper edits only the tree at `--repo`.** Point it at a copy when
validating; the canonical `~/aleph` tree is not a target.

### 2.8 `done`

Terminal action. Use it when the goal has been achieved and no further
action would help. Do not keep working on actions the goal does not require.

| | |
|---|---|
| **Triggers** | `done`, `finish`, `complete`, `goal achieved` |
| **Command** | `echo "conductor complete"` |
| **Gates** | none |
| **Timeout** | `1` second |
| **Decision point** | no |

Parameters: none.

### 2.9 Decision points

Three of the seven actions end in a decision point, and all three have
`auto_decide: false` — the conductor stops and asks.

| After | Question |
|---|---|
| `build_bees` | The build ran. If the link-budget gate failed, decide whether the growth is intended or has to be reduced. |
| `list_operators` | Do the operator counts reconcile (enum vs registry vs userOpTypes), and is any disagreement a known baseline quirk or a new break? |
| `check_obj_diff` | Did only the intended objects change? If the diff failed, decide whether the changed set is acceptable or the tree must be rebuilt. |

---

## 3. Gates

### 3.1 What is actually a built-in

The conductor has exactly **two** built-in gates:

- `exit_zero` — the action exited zero.
- `valid_json_output` — the action's stdout parses as JSON.

`scene_file_exists` is **not** a built-in. It exists only as a gate script in
the `loom` domain; a domain that names it must ship `gates/scene_file_exists.sh`.
`conductor.py:281` is the authority: `BUILTIN_GATES = {"exit_zero",
"valid_json_output"}`.

The five script gates in this domain:

| Gate | File | Parameters it reads |
|---|---|---|
| `c-compile` | `gates/c-compile.py` | `build_dir` (required), `repo`, `allow_dirty` (default `yes`), `baseline` (optional) |
| `c-link` | `gates/c-link.py` | `map` (required), `headroom` (optional, default `4096`), `repo`, `baseline` |
| `module-compile` | `gates/module-compile.py` | `build_dir` (required), `repo`, `module`, `kind` (optional, default `module`), `allow_dirty` (default `yes`) |
| `event-contract` | `gates/event-contract.py` | `repo`, `baseline` |
| `obj-diff` | `gates/obj-diff.py` | `manifest` (required), `object_baseline` (optional), `expect_changed` (optional) |
| `symbol-registered` | `gates/symbol-registered.py` | `repo`, `baseline` |

### 3.2 How a gate is invoked, and how parameters reach it

A gate script is run as `python3 <path-to-gate>.py` (a `.sh` gate would be run
with `bash`). The conductor builds a context dictionary and hands it over two
ways:

- The whole context as JSON, at the path named by
  `CONDUCTOR_GATE_CONTEXT_FILE`.
- Each **action parameter**, flattened into an environment variable named
  `GATE_PARAM_<KEY>` — uppercased. `build_dir` becomes `GATE_PARAM_BUILD_DIR`.

`helpers/gate_common.py` looks in the environment first, then falls back to
the context file's `params` object. So a gate sees **only the parameters the
action declared**. A gate that needs a parameter the action did not declare
will not receive it — this is the mechanism behind every wiring defect in §5.

### 3.3 The 15-second gate versus the 600-second action

These are two different limits and they are not interchangeable.

- **Gates get a hard 15-second timeout** (`conductor.py:792`). This is
  non-negotiable and is why a container build cannot live in a gate: a BEES
  build takes minutes.
- **Actions get a configurable timeout**, default 600 seconds
  (`conductor.py:1041`), overridable per action via the manifest's `timeout`
  field (`conductor.py:1162`).

In this domain the build actions are given `1800`, because the container
build genuinely needs longer than the default. The parse-only actions are
given `30`–`120`, well under the default, because they finish in under a
second and a long timeout on a fast action only delays the failure report.

The split this forces is the honest shape for a compile gate:

```
capture_build.sh   (the ACTION)  ->  build_dir/meta.json
                                          build_dir/build.log
                                          build_dir/artifacts/
                                          build_dir/tree/
c-compile.py       (the GATE)    ->  reads the report, decides
c-link.py          (the GATE)    ->  reads the map, decides
```

The cost of this split is real: **the gate is only as fresh as the last
build**. `c-compile` therefore verifies that the report still describes the
tree as it is *now* — same `git_head`, same dirty state — and fails loudly
when it does not. A stale report is a failure, not a pass.

### 3.4 What each gate checks

**`c-compile`** — the container ran and `make` exited zero; no compiler
`error:` lines were emitted (warnings are not failures); the expected
artifacts exist and are non-empty; the object universe is complete (every
`.d` has its `.o`, no orphans); the build log's compile count agrees with the
object count; and the report's git state still matches the tree.

**`c-link`** — the linked image against the AVR32 memory budget. It gets three
details right that the naive version gets wrong:

- Sections with a **load** address (`.data`, `.bss`) are initialised from
  FLASH, so their flash footprint is `[load, load+size)`, not
  `[addr, addr+size)`.
- The linker script reserves the top of INTRAM for the stack. The stack is
  not data, so it is excluded from the data high-water mark.
- "Data overlaps the stack" and "the region is full" are different failure
  modes. The first is a link-time overlap — the image is already wrong. The
  second is ordinary exhaustion of the space below the stack — a budget
  regression, not a broken build. The gate reports them separately.

The gate fails when free flash drops below the stricter of the baseline's
free bytes and the requested headroom, and when the bytes between the INTRAM
data top and the stack base drop below the stricter of `headroom` and the
baseline's recorded headroom.

**`event-contract`** — `app_event_handlers[]` is declared in
`libavr32/src/events.c` as

```c
void (*app_event_handlers[kNumEventTypes])(s32 data) = { handler_Ignore };
```

which initialises element 0 and leaves every other element NULL. The table is
indexed by the event enum, so a posted event whose slot is still NULL is a
null-pointer call at dispatch time. The gate checks that the table still
exists and is still sized by the event enum, that every event type posted
from the **compiled** source set has a handler, and that the three copies of
the event enum (canonical, simulator, bootloader) still differ in exactly the
ways the baseline records.

Scope matters: a whole-tree scan reports events with no handler that are only
ever posted by code the firmware never links — `init_teletype.c` posts
`kEventFront`, `usb/msc/msc.c` posts `kEventMscConnect`, and neither file is
in the BEES build. Restricting the scan to the compiled translation units is
what makes this gate actionable instead of noisy.

**`obj-diff`** — compares a candidate object manifest against the recorded
object baseline. It is the cheapest gate in the domain and the most useful
one: no Docker, no toolchain, no hardware, just two manifests of object
hashes. It answers the question a reviewer actually asks after a change —
*did this change what I think it changed, and nothing else?*

**`symbol-registered`** — the operator system is positional: `op_registry[]`
is indexed by the `op_id_t` enum, so registry entry N must describe the
operator named by enum value N. See §6.

---

## 4. The baselines

There are two baseline files, and they are not interchangeable.

### 4.1 `baseline/aleph-baseline.json` — canonical baseline state

Schema: `aleph.baseline.v1`.

This is a snapshot of the **source tree's parsed state**, plus the memory
budget read from a linker map. It is what `symbol-registered` and
`event-contract` compare against, and it supplies the `budget` section that
`c-link` compares against.

Top-level keys: `budget`, `compiled`, `events`, `git_dirty`, `git_head`,
`operators`, `repo`, `schema`.

Provenance of the current file:

```
repo        /Users/brettgershon/aleph
git_head    3c1601efb3dd0ffcba496acdf2b3cfb8e129ea1c
git_dirty   false
```

**`budget`** — from the linker map. `map_file` records which map it was read
from.

| Region | Fields | Current value |
|---|---|---|
| `flash` | `free`, `length`, `limit`, `origin`, `used` | `393288 / 491520` used, `98232` free |
| `sdram` | `data_free`, `data_top`, `data_used`, `free`, `length`, `limit`, `origin`, `used` | `0 / 67108864` used |
| `intram` | `data_free`, `data_top`, `data_used`, `free`, `headroom_to_stack`, `length`, `limit`, `origin`, `overlaps_stack`, `stack_base`, `stack_size`, `used` | `42396` data used, `19040` free below the stack, `4096`-byte stack |

`intram.free` is `0` because the region is fully reserved; the meaningful
number is `headroom_to_stack` (`19040`), not `data_free` (`23136`) —
`data_free` measures to the INTRAM region limit, which includes the stack
reservation, so reporting it as free space overstates the room by exactly the
stack size.

**`compiled`** — the translation units the build actually links.

```
count      178
digest     e0a9b0a4cc3f745e8500e866111d53a2eb1f40b4c02c6105707ce09230394594
files      178 paths
unresolved []
```

**`events`** — the three event enums and the handler table.

```
canonical_count  56      sim_count  36      boot_count  11
canonical_sentinel  kNumEventTypes
sim_sentinel        kNumEventTypes
boot_sentinel       kNumEvents
table_declared_size   kNumEventTypes
table_initializer_count 1
posted_without_handler  []
assigned             { per-event handler lists }
```

Plus the recorded differences between the three enums: `canonical_only`,
`sim_only`, `boot_only`, `boot_missing`.

**`operators`** — see §6.

### 4.2 `baseline/aleph-objects.json` — object baseline provenance

Schema: `aleph.object-baseline.v1`.

This is **not** a tree snapshot. It is the record of a clean build: the hash
of every object that build produced, together with the provenance needed to
make those hashes comparable.

```
label             baseline
source            dep-files
build_root        /tmp/aleph-baseline-capture/tree
make_cwd          /tmp/aleph-baseline-capture/tree/apps/bees
git_head          3c1601efb3dd0ffcba496acdf2b3cfb8e129ea1c
object_count      178
dep_file_count    178
missing_objects   []
orphan_deps       []
objects[]         178 entries of { object, sha256, size, source }
```

The distinction matters:

- The **canonical baseline state** (`aleph-baseline.json`) answers *"what does
  the tree contain?"* — counts, identities, contracts, budget.
- The **object baseline provenance** (`aleph-objects.json`) answers *"what did
  the last clean build produce, and under what conditions?"* — hashes, plus
  the build path and HEAD that make them reproducible.

`obj-diff` consumes the second. `symbol-registered` and `event-contract`
consume the first.

### 4.3 Known quirks — recorded, therefore not failures

The Aleph tree at HEAD is not pristine. These deviations are in the baseline,
so a gate that reports them as *new* is broken, not the tree.

| Quirk | Recorded as |
|---|---|
| `op_cpu` is included in `op_derived.h` but never compiled in `config.mk` | `included_not_compiled: ["op_cpu"]` |
| `op_life` is on disk but never compiled | `on_disk_not_compiled: ["op_cpu", "op_life"]` |
| `userOpTypes[]` has **65** initializers for **62** slots | `user_op_types_initializers: 65`, `num_user_op_types: 62` |
| The three overflowing initializers are duplicates of existing entries | `user_op_types_duplicates: ["eOpCkdiv", "eOpLinlin", "eOpList4"]` |
| The canonical, simulator and bootloader event enums differ | `canonical_count: 56`, `sim_count: 36`, `boot_count: 11`, plus the `*_only` / `boot_missing` lists |
| The bootloader enum has three events the canonical enum lacks | `boot_only: ["kEventRefresh", "kEventSwitchDown0", "kEventSwitchUp0"]` |

The `userOpTypes` overflow deserves a note. The `overflow` value is **not**
stored as its own baseline field; it is derivable from the two recorded
fields (`65 - 62 = 3`), and the state map computes it on the fly. Excess
initializers past the end of the array are discarded by the compiler without
an error, so an operator in the enum but missing from `userOpTypes` is
unreachable at runtime while the source still compiles. The state map reports
`user_op_types_overflow` for exactly that case.

### 4.4 Regenerating a baseline

```bash
# canonical baseline state (budget section included only with --map)
python3 helpers/make_baseline.py \
    --repo ~/aleph \
    --map /path/to/aleph-bees.map \
    --out baseline/aleph-baseline.json

# object manifest for a captured build
python3 helpers/collect_objects.py \
    --build-root /tmp/aleph-build/bees/tree \
    --make-cwd /tmp/aleph-build/bees/tree/apps/bees \
    --out baseline/aleph-objects.json
```

**Only the fresh canonical baseline is current ground truth.** When a baseline
is regenerated, the old one stops being the reference; gates read the file at
`baseline/aleph-baseline.json` and `baseline/aleph-objects.json` by default.

---

## 5. Action→gate wiring, and the four wiring defects

### 5.1 Current mappings

| Action | Gates | Parameters the action declares |
|---|---|---|
| `build_bees` | `c-compile`, `c-link` | `repo`, `build_dir`, `kind`, `map`, `manifest` |
| `build_module` | `module-compile` | `repo`, `module`, `build_dir`, `kind` |
| `describe_focus_model` | `exit_zero` | `repo` |
| `list_operators` | `valid_json_output` | `repo` |
| `convert_scene` | `exit_zero` | `repo`, `input`, `output` |
| `check_obj_diff` | `obj-diff` | `repo`, `build_dir`, `expect_changed`, `manifest` |
| `add_operator` | `valid_json_output` | `repo`, `enum_id`, `display_name`, `component`, `dry_run` |
| `done` | — | — |

`event-contract` and `symbol-registered` exist as gates but are **not wired to
any action**. They are runnable directly (§7).

### 5.2 The four confirmed wiring defects

Each was reproduced by invoking the gate with the exact parameter set the
manifest supplied for that action.

**Status: all four are fixed in `manifest.json` as of the S5 rewiring.** The
defect descriptions below are kept because they explain *why* the wiring is
shaped the way it is, and because each is the kind of defect that a future
manifest edit can reintroduce.

**Defect 1 — `build_bees` / `c-link`: the `map` parameter is never supplied.**
(FIXED: `build_bees` now declares `map`, defaulting to
`{{build_dir}}/artifacts/aleph-bees.map`.)

`c-link` requires a `map` param naming the linker map file. The `build_bees`
action declares only `repo`, `build_dir` and `kind`, so the gate receives
nothing it can use.

```
FAIL: no map param
  pass map=<path to aleph-bees.map>
```

The map exists — `capture_build.sh` copies it to
`{{build_dir}}/artifacts/aleph-bees.map` — but nothing tells the gate where
to look. The action needs to declare the parameter and pass it through.

**Defect 2 — `build_module` / `c-compile`: the gate is BEES-specific.**
(FIXED: `build_module` is now gated by `module-compile`.)

`c-compile` is written for the BEES firmware. A module build produces only
`dacs.ldr`; it has no `aleph-bees.elf`, no `.hex`, no `.map`, and no
dependency files. The gate therefore fails on a perfectly good module build:

```
FAIL: the BEES build did not come out clean
  build log does not mention avr32-gcc
  missing artifact: aleph-bees.elf
  missing artifact: aleph-bees.hex
  missing artifact: aleph-bees.map
  no dependency files in the build tree
  dependency files (0) and objects (9) disagree
```

The manifest's own description of `build_module` says the object-universe and
memory-budget checks "do not apply to" module builds — but the gate mapping
does not honour that. `build_module` needs a module-shaped compile gate, not
`c-compile`.

**Defect 3 — `build_module` / `c-link`: there is no map to give it.**
(FIXED: the `c-link` mapping was removed from `build_module`.)

Same missing-`map` failure as Defect 1, and for a stronger reason: module
builds produce no AVR32 linker map at all, so this mapping has no valid value.
It should be removed from `build_module` entirely.

**Defect 4 — `check_obj_diff` / `obj-diff`: the manifest is not passed.**
(FIXED: `check_obj_diff` now declares `manifest`, defaulting to
`{{build_dir}}/objects.json`.)

The action's command is

```
python3 helpers/collect_objects.py --build-root {{build_dir}}/tree --out {{build_dir}}/objects.json
```

so the action *writes* `{{build_dir}}/objects.json` — but it never declares a
`manifest` parameter, so the gate is handed no path to compare:

```
FAIL: no manifest param
  pass manifest=<path to object manifest JSON>
```

The action needs to declare `manifest` and set it to `{{build_dir}}/objects.json`.

### 5.3 What the gates do when given what they need

For contrast, each gate passes when supplied its required parameters. These
outputs are from runs against the tree at
`3c1601efb3dd0ffcba496acdf2b3cfb8e129ea1c` (clean).

`c-compile`, against the captured BEES build:

```
PASS: the BEES firmware compiles cleanly
  make_exit=0 docker_exit=0
  objects: 178 (log reports 178)
  artifacts: aleph-bees.elf, aleph-bees.hex, aleph-bees.map
  git_head: 3c1601efb3d
```

`c-link`, against the captured map:

```
PASS: linked image is within the memory budget
  flash: 393288 / 491520 used, 98232 free
  sdram: 0 / 67108864 used
  intram data: 42396 used, 19040 free below the stack (4096 byte stack)
```

`obj-diff`, with no expected changes:

```
PASS: object diff matches the expectation
  objects: 178 baseline / 178 candidate
  changed: 0  added: 0  removed: 0
```

`symbol-registered`:

```
PASS: operator registry agrees with the enum and the build
  enum=66 registry=66 user=62 excluded=4
  compiled=66 derived-includes=69
  enum ids resolved from source: 66/66
```

`event-contract`:

```
PASS: event handler contract holds
  compiled TUs scanned: 178
  canonical=56 sim=36 boot=11
  posted=9 assigned=36 unhandled=0
  table size=kNumEventTypes initializers=1
```

### 5.4 The repair direction

All four defects are the same shape: **the action does not declare the
parameter the gate needs.** The fix is to declare and pass it, except for
Defects 2 and 3, where the mapping itself is wrong and must change rather
than gain a parameter.

**All four are now repaired** (see §5.2 for the status of each). The
descriptions are kept because they explain the shape of the wiring, and
because a later manifest edit can reintroduce any one of them — the
S5 regression test now pins the repaired state.

One rule governs any repair: **never report a build as passing on the
strength of a report that was not produced in the current run.** `c-compile`
rejects a report whose `git_head` or dirty state no longer matches the tree,
precisely so that a stale report cannot be mistaken for a fresh one.

---

## 6. The operator system

### 6.1 Four-way registration

Four separate places must agree for an operator to exist. A new operator that
misses any one of them still compiles — it simply is not reachable.

| # | Location | What it holds |
|---|---|---|
| 1 | `apps/bees/src/op.h` | the `op_id_t` enum — the index space |
| 2 | `apps/bees/src/op.c` | `op_registry[]` — one descriptor per index |
| 3 | `apps/bees/config.mk` | the `.c` file that gets compiled |
| 4 | `apps/bees/src/op_derived.h` | the `.h` that gets included |

`op_registry[]` is **indexed by enum value**, so entry N must describe the
operator named by enum value N.

### 6.2 Append-only enum ordering

The enum in `op.h` is **append-only**. Reordering it breaks scene
compatibility, because a scene stores operators by enum value. A new
operator goes at the end, and every downstream index shifts with it — which
is exactly why the registry is positional and why the identity check below
has to read the source rather than assume.

Adding an operator therefore has five edit points, in this order:

1. `apps/bees/src/op.h` — add the enum id. **Append only.**
2. `apps/bees/src/op.c` — add one initializer to `userOpTypes[]` and one
   entry to `op_registry[]` (name, `sizeof(op_x_t)`, init, deinit).
3. `apps/bees/src/ops/op_x.h` and `apps/bees/src/ops/op_x.c` — the
   implementation.
4. `apps/bees/src/op_derived.h` — include the new header.
5. `apps/bees/config.mk` — add the new source to the compiled list.

### 6.3 Identity comes from the source, never from the display label

The registry's `.name` field is a **display label** — `"SW"`, `"ENC"`,
`"ADD"`, `"MUL"`, `"GATE"`. It is not an enum id. The enum id lives in one
place only: the operator's implementation source, in the struct initializer
that sets `.type = eOp...`.

```c
sw->super.type = eOpSwitch;
```

So the id is read from the source — not inferred from the label, and not
assumed from position.

This distinction is not academic. An earlier operator model compared the
registry's `.name` against the `op_id_t` enum id set. Because `.name` is a
display label and never an enum id, that comparison reported **all 66
operators as missing from the enum** (`in_enum: false` 66/66) — which reads
exactly like a catastrophically broken operator registry when nothing is
wrong.

`list_operators` therefore reports the two separately, as
`registry_labels` and `registry_enum_ids`, and computes `in_enum` from the
resolved enum id.

### 6.4 The current operator model

```
enum_count                        66
registry_count                    66
num_user_op_types                 62
excluded_operator_count            4
excluded_operators                eOpSwitch, eOpEnc, eOpAdc, eOpPreset
config_mk_source_count            66
op_derived_include_count          69
op_derived_unique_count           67
on_disk_count                     68
user_op_types_initializers        65
user_op_types_unique              62
user_op_types_duplicates          eOpCkdiv, eOpLinlin, eOpList4
registry_enum_id_unresolved       []
registry_enum_id_position_mismatches  []
```

The `enum_token_diagnostics` section reconciles the canonical count of 66
with a naive scan of `op.h`:

```
op_id_t   raw_total 68   raw_unique 68   stripped_total 66   stripped_unique 66
op_flag_t raw_total 6    raw_unique 6    stripped_total 6    stripped_unique 6
whole_file raw_total 74  raw_unique 74  stripped_total 72  stripped_unique 72
comment_only_tokens.op_id_t  eOpMidiBend, eOpMidiTouch
```

The two comment-only ids are the difference between 68 raw tokens and 66 real
enum members.

### 6.5 The regression tests

- `test_operator_identity.py` — pins the repaired model: the canonical
  `op_id_t` count is 66; all 66 registry entries resolve to exactly one enum
  id each and every resolved id agrees with its positional expectation;
  display labels are not treated as enum ids; the raw `eOp*` token
  diagnostics are reproducible.
- `test_operator_identity_negative.py` — proves the checks actually fire. It
  copies the tree, breaks the operator system four ways (reordered registry,
  wrong `.type` assignment, missing `.type` assignment, enum member with no
  registry entry), and asserts the repaired model and gate catch each break.
  A check that only passes on a good tree proves nothing.

Both operate on a copy and never touch the real tree.

---

## 7. Running the gates directly

Every gate reads its parameters from the environment, so a gate can be run
without the conductor:

```bash
cd conductor/domains/aleph

GATE_PARAM_REPO=~/aleph \
GATE_PARAM_BUILD_DIR=/tmp/aleph-build/bees \
  python3 gates/c-compile.py

GATE_PARAM_REPO=~/aleph \
GATE_PARAM_MAP=/tmp/aleph-build/bees/artifacts/aleph-bees.map \
  python3 gates/c-link.py

GATE_PARAM_REPO=~/aleph \
  python3 gates/symbol-registered.py

GATE_PARAM_REPO=~/aleph \
  python3 gates/event-contract.py

GATE_PARAM_REPO=~/aleph \
GATE_PARAM_MANIFEST=/tmp/aleph-build/bees/objects.json \
  python3 gates/obj-diff.py

GATE_PARAM_REPO=~/aleph \
GATE_PARAM_BUILD_DIR=/tmp/aleph-build/module-dacs \
GATE_PARAM_MODULE=dacs \
  python3 gates/module-compile.py
```

`GATE_PARAM_EXPECT_CHANGED` takes a comma-separated list of source paths.
`GATE_PARAM_ALLOW_DIRTY=no` makes `c-compile` refuse a dirty tree (it
defaults to permitting one — an in-progress change is the normal case).

The state map:

```bash
GATE_PARAM_REPO=~/aleph bash state-gen.sh
```

It parses the tree and emits one JSON object: `operators`, `build`, `events`,
`git`. It needs no Docker and no hardware.

---

## 8. Object-diff expectations

The object universe is derived from the compiler's own dependency files, not
from a glob over `.o`, so a dirty host tree cannot smuggle in stale objects.

### 8.1 Naming what may change

A changed object is **not** automatically a failure. Adding an operator is
*supposed* to change `op.o` and the new operator's object. The failure is a
change nobody asked for.

So the gate fails when an object changed that was not listed in
`expect_changed`; with no expectation supplied, it fails on any change at
all. It also fails on removed objects ("objects present in the baseline are
gone") and on added objects ("new objects appeared").

`expect_changed` names **sources**, not objects — the gate maps changed
objects back to the source that produced them. Both spellings are accepted:
a source named relative to the repo root and one named with the manifest's
prefix are compared on their tail as well.

### 8.2 The fixed-path requirement

Object files embed the source paths they were compiled from. If the baseline
was built at `/tmp/aleph` and the candidate at `/tmp/alephX`, **every object
would differ** for reasons unrelated to the change under test.

`capture_build.sh` and `build_module.sh` both build at the fixed path
`/tmp/aleph` inside the container, and both delete every stale `.o` and `.d`
before building — the Aleph tree carries residue from earlier builds, and
from an older source layout entirely (`apps/src/app.d` still points at
`avr32_lib/asf-3.7.3`). Without the clean, `make` would skip recompiling
those sources and the object universe would describe a mixture of two trees.

### 8.3 Current expectation

Against the current baseline and the current captured build, with no
expected changes:

```
objects: 178 baseline / 178 candidate
changed: 0  added: 0  removed: 0
```

---

## 9. Helper CLI contracts

### `helpers/make_baseline.py`

Generates the canonical baseline state.

```
python3 helpers/make_baseline.py [--repo PATH] [--map PATH] [--out PATH]
```

| Flag | Default | Meaning |
|---|---|---|
| `--repo` | `~/aleph` | Source tree to parse |
| `--map` | none | Linker `.map` file. Without it the baseline has **no** `budget` section, and `c-link` will fail with "baseline has no budget section" |
| `--out` | `baseline/aleph-baseline.json` | Output path |

Prints a summary: git HEAD, operator counts, event counts, compiled TU count,
and the flash and INTRAM figures when a map was supplied.

### `helpers/collect_objects.py`

Builds an object manifest from a captured build tree.

```
python3 helpers/collect_objects.py --build-root DIR --out PATH [--make-cwd DIR]
```

| Flag | Default | Meaning |
|---|---|---|
| `--build-root` | required | Root of the built source tree |
| `--make-cwd` | `<build-root>/apps/bees` | Directory `make` ran in. Dependency paths are relative to it |
| `--out` | required | Output manifest path |

Output schema `aleph.object-manifest.v1`: `schema`, `build_root`, `make_cwd`,
`label`, `git_head`, `object_count`, `dep_file_count`, `missing_objects`,
`orphan_deps`, and `objects[]` of `{ object, sha256, size, source }`.

The first rule in a `.d` file is the real target; `-MP` adds empty phony rules
for each header afterwards, and those are ignored.

### `helpers/capture_build.sh`

```
bash helpers/capture_build.sh --source-dir DIR --out-dir DIR [--label NAME]
```

| Flag | Default | Meaning |
|---|---|---|
| `--source-dir` | required | Source tree to copy into the container |
| `--out-dir` | required | Directory the report is written to |
| `--label` | `candidate` | Label recorded in `meta.json` |

Environment: `ALEPH_DOCKER` (auto-detected if unset — Docker on macOS is not
on `PATH` by default when installed as an app), `ALEPH_PLATFORM` (default
`linux/amd64`), `ALEPH_IMAGE` (default `aleph-builder`).

### `helpers/build_module.sh`

```
bash helpers/build_module.sh --source-dir DIR --out-dir DIR --module NAME [--label NAME]
```

Same flags as `capture_build.sh`, plus `--module` (required) — the module
directory under `modules/`. The build runs inside the copied tree at the same
depth, because a module Makefile refers to `../../dsp` and `../../bfin_lib`.

### `helpers/scene_convert.py`

```
python3 helpers/scene_convert.py [--repo PATH] --input PATH --output PATH
```

`--repo` defaults to `~/aleph`. Expands `~` in `--repo`, `--input` and
`--output` itself.

### `helpers/add_operator.py`

Applies the five-point operator-add recipe (§6.2) to a tree.

```
python3 helpers/add_operator.py --repo PATH --enum eOpFoo --name FOO \
                     --source op_foo [--system] [--dry-run true]
```

| Flag | Default | Meaning |
|---|---|---|
| `--repo` | required | The tree to edit. Nothing else is touched |
| `--enum` | required | The enum id, e.g. `eOpFoo` |
| `--name` | required | The registry display label, e.g. `FOO` |
| `--source` | required | The component name; `op_foo` and `foo` are the same thing |
| `--system` | off | Add as a system operator (not user-creatable) |
| `--dry-run` | `false` | Plan the edit without writing anything |

Emits JSON on stdout (schema `aleph.add-operator.v1`).

**It edits only the tree at `--repo`.** Point it at a copy when
validating; the canonical `~/aleph` tree is not a target.

The five edits, and why each is what it is:

1. `op.h` — the enum id is appended **before the `numOpClasses`
   sentinel**, because the sentinel's value is the operator count. The
   enum is append-only: it is the scene's index space.
2. `op.c` — one initializer is appended to `userOpTypes[]`, because
   `NUM_USER_OP_TYPES` is `(numOpClasses - 4)` and grows with the enum.
   One descriptor is appended to `op_registry[]`, because the registry is
   **indexed by enum value** — entry N must describe enum value N, so
   both arrays grow together or the registry misaligns.
3. `ops/op_<name>.{h,c}` — created only if they do not already exist.
   The generated source is a **stub**: it sets the operator's type and
   nothing else. Replace the body with the real implementation.
4. `op_derived.h` — the header include, inserted alphabetically.
5. `config.mk` — the source, inserted alphabetically into the `CSRCS`
   list. The list is a makefile **continuation**, so the new entry is
   inserted as a whole line with its own trailing backslash. Doubling
   the backslash ends the block early and silently drops sources from
   the build; `test_s5_integration.py` pins this.

### `helpers/list_operators.py`, `helpers/describe_focus.py`

```
python3 helpers/list_operators.py  [--repo PATH]   # default ~/aleph
python3 helpers/describe_focus.py  [--repo PATH]   # default ~/aleph
```

Both emit JSON on stdout. `list_operators.py` emits
`aleph.operator-state.v1`; `describe_focus.py` emits
`aleph.focus-contract.v1`.

---

## 10. The S5 increment

S5 added three capabilities to this domain. Each is listed with what it
does, and with the failure mode it exists to prevent.

### 10.1 Template resolution in `gate_common.param()`

An action parameter may be declared in terms of another parameter:

```json
"map": { "default": "{{build_dir}}/artifacts/aleph-bees.map" }
```

`param()` resolves such a value against the action's params block
before returning it. Two details are load-bearing:

- **The conductor delivers params twice** — as `GATE_PARAM_<KEY>`
  environment variables and in the context file — and *both* carry the
  RAW declared value. So the env var alone cannot be resolved; it needs
  the params block, which only the context file carries. `param()`
  therefore reads the context params first and falls back to the
  environment variable.
- **An unresolvable template is returned as-is**, not blanked. A gate
  that receives `""` reports a missing file; a gate that receives
  `{{typo}}/x.map` reports the wiring defect. The second is the useful
  message.

Before S5, all four of the wiring defects in §5.2 existed because the
parameter a gate needed was never declared. Three of them are now fixed
in the manifest; the fourth is fixed by `module-compile`.

### 10.2 `gates/module-compile.py`

A Blackfin module build produces a `.ldr` loader image and nothing else:
no AVR32 linker map, no dependency files, no `.hex`. Applying the
BEES-shaped `c-compile` to it produces a cascade of false failures.

`module-compile` is the module-shaped gate. It checks the container and
`make` exit codes, the absence of compiler errors, the presence of a
non-empty `<module>.ldr`, and the report's freshness against the tree's
git state. It deliberately does **not** require the AVR32 toolchain
marker or the BEES artefacts.

### 10.3 `helpers/add_operator.py`

The five-point recipe from §6.2, applied mechanically. See §9 for the
CLI and the per-step rationale.

The operator system is **positional** — `op_registry[]` is indexed by
enum value — so the helper appends to the enum and the registry
together, and appends exactly one `userOpTypes[]` initializer so the
user-creatable array stays the right length for the new enum size.

### 10.4 What the S5 regression test covers

`test_s5_integration.py` (45 checks) covers:

- template resolution, including a RAW template arriving in an env var
  and an unresolvable template NOT being blanked;
- the gates reading a RESOLVED path through the conductor's real
  delivery;
- `module-compile` accepting a real module build, rejecting a BEES
  report, rejecting the wrong module, and refusing a stale report;
- `add_operator` changing nothing under `--dry-run`, leaving the
  operator system consistent (enum, registry, `NUM_USER_OP_TYPES`,
  compiled set, includes, positional identity), keeping the makefile
  continuation intact, and refusing a duplicate.

It operates on copies and never touches `~/aleph`.

---

## 11. Conventions

- **Parse before you build.** The container build takes minutes; the
  parse-only actions finish in under a second. When a question can be
  answered by parsing, parse.
- **A deviation recorded in the baseline is not a new failure.** Gates
  identify actual new drift.
- **Never report a build as passing on a report you did not produce in the
  current run.** The compile gate refuses a stale report on purpose.
- **Fix the tree, not the description of the tree.** When a gate fails, its
  output names the file and the count that disagree.
- **Prefer the smallest change that satisfies the goal.**
