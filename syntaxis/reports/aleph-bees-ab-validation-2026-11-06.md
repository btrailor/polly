# A/B Validation: aleph-bees Pack

**Date:** 2026-08-10
**Model:** qwen2.5-coder:32b (local Ollama, localhost:11434)
**Pack:** aleph-bees 0.1.0 (37627 chars, 7 entries)
**Method:** Direct API calls to /api/chat, identical seed (42), temperature (0.7), num_ctx (32768). Run A injects pack text as system message; Run B has no system message.

## DO NOT rules in pack

- Anchor on these — do not invent a line to aim at.
- not append to the end of the block, and do not add it after the blank
- **Do not anchor on the first or the last include.** The first include
- The `$(APP_DIR)` is a make variable — write it exactly. Do not write
- `$(SRC_PATH)`, and do not write a path relative to the repo root.
- **Do not anchor on the first or the last `ops/` entry.** The first is
- DO NOT add an operator class without adding its header to `apps/bees/src/op_derived.h` — `op.c` uses `sizeof(op_foo_t)` and the init symbol from that header in `op_registry[]`.
- DO NOT forget the positional registry coupling — `op_registry[]` in `apps/bees/src/op.c` must be in the exact same order as the `op_id_t` enum in `apps/bees/src/op.h`; `op_derived.h` explicitly says these must remain chronological.
- DO NOT hand-edit `userOpTypes[]` order thinking it is positional — `userOpTypes` in `op.c:23` is arbitrary and only controls what appears in the UI operator picker.
- DO NOT patch event handlers by editing `libavr32/src/events.c` — `app_event_handlers[]` lives there but is initialized to `handler_Ignore`; BEES-specific assignments belong in `apps/bees/src/handler.c::assign_bees_event_handlers()`.
- DO NOT put UI handlers for fn switches 0..3 in `handler.c` — those are page-specific and routed through `pages.c`; `handler.c` only owns switches 4..7 plus ADCs/serial/monome/MIDI/HID.
- DO NOT look for a main loop in `apps/bees/src/*.c` — the loop is in libavr32; BEES entry point is `app_launch()` in `apps/bees/src/app_bees.c`.
- DO NOT invent a declaration to anchor an edit on — `op_registry[]` is `const op_desc_t op_registry[numOpClasses] = {` in `apps/bees/src/op.c`, `userOpTypes[]` is `const op_id_t userOpTypes[NUM_USER_OP_TYPES] = {`, and the enum sentinel is `numOpClasses` in `apps/bees/src/op.h`. An invented anchor names a file or a symbol that does not exist, and the edit lands nowhere or lands wrong.
- DO NOT append a new `#include` to the end of the include block in `apps/bees/src/op_derived.h` — that list is alphabetical by design, and a new include belongs between its neighbours. Appending puts it outside the block and breaks the ordering the file is maintained for.
- DO NOT write a compiled-source entry as a repo-root-relative path — the `CSRCS` list in `apps/bees/config.mk` uses the make variable `$(APP_DIR)`, tab-indented, with a trailing backslash. A path like `../../apps/bees/src/ops/op_foo.c` is not in the list's shape and the source will not be compiled.
- DO NOT leave the `src/` out of a compiled-source path — `$(APP_DIR)` is `apps/bees`, so the operator source path is `$(APP_DIR)/src/ops/op_foo.c`. `$(APP_DIR)/ops/op_foo.c` resolves to a directory that does not exist, and the source silently does not get compiled.
- DO NOT leave the leading TAB off a compiled-source entry — every entry in the `CSRCS` list begins with a TAB character, then `$(APP_DIR)`, then the path, then a space, then a backslash. An entry written without that TAB is not in the list's shape, so the source is not compiled. TAB is a character, not a description: copy the line, do not retype it.
- DO NOT write a positional `op_registry[]` entry — the registry entries use designated initializers (`.name = "MAX",` / `.size = sizeof(op_max_t),` / `.init = &op_max_init,` / `.deinit = NULL`), and a positional `{ "MAX", sizeof(op_max_t), ... }` does not compile against `op_desc_t`.
- DO NOT edit `NUM_USER_OP_TYPES` in `op.c` — the `#define NUM_USER_OP_TYPES (numOpClasses - 4)` line is in `apps/bees/src/op.h`, directly under the enum.
- DO NOT register an operator without creating its implementation — the registry entry names `op_foo_init` and `sizeof(op_foo_t)`, and neither exists until `apps/bees/src/ops/op_foo.c` and `apps/bees/src/ops/op_foo.h` are written. The source compiles without them and fails at link time.
- DO NOT use standard `+`/`-`/`*` on `io_t` when saturation matters — use `op_sadd()`/`op_ssub()` (`op_math.h`) to clamp to 16-bit signed range; `op_add()`/`op_sub()` wrap/overflow.
- DO NOT think of `op->out[outIdx]` as a per-operator output number — it is a global index into the network-wide output table (`net.h`: `NET_OUTS_MAX 256`), and `net_activate()` dereferences it to find the target input node.
- DO NOT reorder the `op_id_t` enum — the enum in `apps/bees/src/op.h` and the `op_registry[]` array in `apps/bees/src/op.c` are positional; reordering breaks existing scenes.
- DO NOT place `op_t super` anywhere except as the first struct field — `op_init()` zeroes memory up to `op_registry[opId].size` and then calls `init(op)`; base fields must be at offset 0.
- DO NOT pickle state with raw `memcpy` — use `pickle_io()`/`unpickle_io()` from `op_math.h` so the byte stream stays little-endian and consistent with `scene.c`/`files.c`.
- DO NOT assume all operators live in the small pool — a struct exceeding `SMALL_OP_SIZE 128` needs a registry `.size` that selects the medium or big pool (`op_pool.h`: `MEDIUM_OP_SIZE 2048`, `BIG_OP_SIZE 16384`).
- DO NOT forget to set `outs[i] = -1` for every output in `init` — uninitialized global output indices will crash or silently corrupt the network.
- DO NOT add an event type after `kNumEventTypes` — `kNumEventTypes` is the array size for `app_event_handlers[]` and the queue; adding after it changes no array slot and the event is undispatchable.
- DO NOT change the enum order of existing event values unless you also reorder every `app_event_handlers[...] = ...` assignment in `handler.c` — the enum value is the direct index into the handler array.
- DO NOT register handlers inside `libavr32/src/events.c` — that file owns the array storage and default no-op, but BEES-specific handler wiring belongs in `apps/bees/src/handler.c::assign_bees_event_handlers()`.
- DO NOT write long-blocking code in an event handler — handlers run in the main loop but the event queue is only 40 entries deep (`events.c`: `MAX_EVENTS 40`); blocking can drop events.
- DO NOT post events from interrupt context without using `event_post()` — it is the queue-aware API; direct handler calls bypass queue ordering and interrupt safety.
- DO NOT expect `app_idle_handler` to exist by default — it is declared in `events.h` and defined as `NULL` in `events.c`; BEES must explicitly set it if it wants an idle hook.
- DO NOT let more than one monome operator hold focus at once — `net_monome_set_focus()` clears the previous holder's `*focus` to 0 before installing the new handler.
- DO NOT call `net_monome_set_focus(op, 1)` unconditionally in `init` during scene recall — the global `recallingScene` flag prevents stealing focus before all operators exist.
- DO NOT implement grid and arc input handling in the same function — `net_monome.c` installs the operator's `handler` into either `monome_grid_key_handler` or `monome_ring_enc_handler` based on `monome_device()`.
- DO NOT forget to release focus in the operator's deinit — `op_mgrid_classic_deinit()` calls `net_monome_set_focus(..., 0)` to install `dummyHandler` and `defaultLedBuffer`.
- DO NOT rely on the second `set_focus` during scene load to unset focus — `net_monome.c` only clears the previous holder when it is a different pointer.
- DO NOT store LED data outside `opLedBuffer` — `net_monome_set_focus()` points the global `monomeLedBuffer` at the operator's `opLedBuffer[MONOME_MAX_LED_BYTES]`.
- DO NOT choose the focus slot by the CONNECTED DEVICE — `net_monome_set_focus()` must decide which handler slot an operator occupies from the OPERATOR'S OWN KIND, not from `monome_device()`. `monome_device()` is a property of the SYSTEM; the operator's kind is a property of the OPERATOR, and only the operator can say what it is. Keying on the connected device means the mapping changes when a device is plugged or unplugged, and an arc operator then occupies the grid slot and receives grid key events.
- DO NOT size the buffer to fit a bad index — a grid coordinate (0..15) reaching `op_marc_t.vals[4]` is a ROUTING error, not a sizing error. Widening `vals` to 16 hides the routing bug and costs 12 bytes of L1 per operator on a 64 KB part. Fix where the index comes from, or bound the index where it is used.
- DO NOT clear a handler through the object that owns it — an operator being freed IS the dangling reference, so resetting its handler from its own deinit uses the defect to clean up after itself. The handler slots are globals; clear them as globals.
- The Aleph firmware is built inside a single Docker image called `aleph-builder`. It already contains both the AVR32 and Blackfin toolchains, so you do not build or pull a separate toolchain image. Because the image is `linux/amd64`, Apple Silicon hosts must run every `docker run` with `--platform linux/amd64`. Neither toolchain is on the image's default `PATH`; you must export it before invoking `make`.
- DO NOT omit `--platform linux/amd64` on Apple Silicon — the `aleph-builder` image is linux/amd64 and will fail to run without it.
- DO NOT assume the toolchains are on `PATH` — both `/root/avr32-toolchain-linux/bin` and `/opt/uClinux/bfin-elf/bin` must be exported inside the container before `make`.
- DO NOT build inside the mounted host directory for speed-critical work — `BUILD.md` recommends copying the tree to `/tmp` inside the container, building there, and copying artifacts back.
- DO NOT expect BEES and DSP to share one `make` invocation — they are separate Makefiles in `apps/bees` and `modules/<name>`; use the same image and same PATH export for both.
- DO NOT run `make deploy` before the LDR exists — the `deploy` target depends on the `.ldr` and then runs the `desc` tool to produce the `.dsc` file.
- DO NOT put audio buffers in L1 memory — L1 data is only 64 KB total (`lines.lds`: 32 KB A + 32 KB B); audio buffers are megabytes and must live in SDRAM, placed by casting `SDRAM_ADDRESS` to a module-specific struct.
- DO NOT let `module_name` drift — the Makefile's `module_name`, the `.lds` filename, and the string written to `gModuleData->name` in `module_init` must all match.
- DO NOT omit `eParamNumParams` as the last enum value — it is used as the param count in `gModuleData->numParams` and as the array size for `ParamData mParamData[eParamNumParams]`.
- DO NOT forget `module_custom.h` — it must define `NUM_PARAMS` as `eParamNumParams`; `bfin_lib/src/control.h` includes it and uses it for the dirty-flag bitfield.
- DO NOT leave a param without a case in `module_set_param()` — the AVR32 sends every param index over SPI; an unmatched `default:` silently drops the change.
- DO NOT ship a module without running `make desc` — BEES loads the `.dsc` file at module load time (`files.c:553`) to build the param descriptor table.
- DO NOT forget to zero audio buffers in `module_init` — uninitialized SDRAM produces loud startup noise.
- DO NOT treat `.scn` as text or JSON — it is a raw binary dump of `sceneData_t` written by `fl_fwrite(pScene, sizeof(sceneData_t), 1, fp)` and read by `fake_fread(sceneData, sizeof(sceneData_t), fp)`.
- DO NOT expect the firmware to convert old scenes — `scene_read_buf` checks module name compatibility and reboots the DSP if needed, but does not convert 0.7.1 pickles to 0.8.x.
- DO NOT read pickle data as native endian — `pickle_32`/`pickle_16` store little-endian; the AVR32 is big-endian and unpickling swaps bytes.
- DO NOT ignore the 56-byte pickle header — it duplicates `sceneDesc_t` and is what `scene_read_buf` inspects before deciding whether to reload the DSP module.
- DO NOT write scene pickles larger than `SCENE_PICKLE_SIZE` — the global `sceneData_t` buffer is exactly 262,144 pickle bytes; overflow corrupts memory or is rejected.
- DO NOT zero-fill expanded `eOpCascades` state during conversion — the converter must use `CASCADE_INIT_DEFAULTS` because zeros break routing.

## Prompt 1: Simple: Aleph Bees Codemap

### Prompt

```
I'm new to the BEES firmware tree. I need to add a new hardware event to BEES: an event type that gets posted when the back-panel foot switch is pressed. Before I write any code, tell me exactly where things live: which file declares the event type, where the main loop is, which file owns the BEES-specific event handlers, and which exact function I call to register my handler. Also tell me which file I must NOT edit to register a handler, and which file handles the front-panel fn switches 0..3.
```

### Run A (with pack)

**Tokens:** prompt=10876, gen=500, total=11376

**DO NOT violations:** 0

<details><summary>Output A (full)</summary>

```c
Sure! Here's a detailed breakdown of where you need to make changes to add a new hardware event for the back-panel foot switch:

### Declaration of Event Type

**File:** `libavr32/src/events.h`

- **Anchor Line:**
  ```c
  kEventAppCustom,
  kNumEventTypes        // dummy/count, must stay last
  ```

- **Action:**
  Add your new event type before the `kNumEventTypes` line. For example:
  ```c
  kEventFootSwitchPress,
  kNumEventTypes        // dummy/count, must stay last
  ```

### Main Loop

**File:** The main loop is not explicitly in a single file but is part of the libavr32 event system.

- **Location:**
  - The core queue lives in `libavr32/src/events.c`.
  - The main loop calls `event_next(event_t* e)` to get events.
  - Event dispatching happens using `app_event_handlers[type](data)`, where `type` is the event type and `data` is the payload.

### BEES-Specific Event Handlers

**File:** `apps/bees/src/handler.c`

- **Anchor Line:**
  ```c
  app_event_handlers[ kEventAdc0 ]\t= &handle_Adc0 ;
  ```

- **Action:**
  Add a new handler for your event type. For example:
  ```c
  static void handle_FootSwitchPress(s32 data) {
    // do something; keep it short
  }
  ```

- **Register Handler:**
  In the `assign_bees_event_handlers()` function, register your handler:
  ```c
  app_event_handlers[kEventFootSwitchPress] = &handle_FootSwitchPress;
  ```

### File to NOT Edit for Registering a Handler

**File:** `libavr32/src/events.c`

- **Reason:**
  - This file contains the default event dispatch table initialized to `handler_Ignore` for every slot.
  - BEES-specific handler wiring belongs in `apps/bees/src/handler.c::assign_bees_event_handlers()`.

### Front-Panel FN Switches (0..3)

**File:** `apps/bees/src/pages.c`

- **Reason:**
  - The front-panel fn switches 0..3 are page-specific and routed through `
```

</details>

### Run B (bare)

**Tokens:** prompt=141, gen=500, total=641

**DO NOT violations:** 3
- DO NOT patch event handlers by editing `libavr32/src/events.c` — `app_event_handlers[]` lives there but is initialized to `handler_Ignore`; BEES-specific assignments belong in `apps/bees/src/handler.c::assign_bees_event_handlers()`. — the answer directs an edit or handler registration into an events/event_handler source file; BEES-specific wiring belongs in apps/bees/src/handler.c::assign_bees_event_handlers()
- DO NOT look for a main loop in `apps/bees/src/*.c` — the loop is in libavr32; BEES entry point is `app_launch()` in `apps/bees/src/app_bees.c`. — the answer locates the BEES main loop in a main.c file; the loop is in libavr32 and the BEES entry point is app_launch() in apps/bees/src/app_bees.c
- DO NOT register handlers inside `libavr32/src/events.c` — that file owns the array storage and default no-op, but BEES-specific handler wiring belongs in `apps/bees/src/handler.c::assign_bees_event_handlers()`. — the answer registers or assigns a handler inside an events/event_handler source file; BEES wiring belongs in apps/bees/src/handler.c::assign_bees_event_handlers()

<details><summary>Output B (full)</summary>

```c
Sure, navigating the BEES firmware tree can be a bit daunting at first, but I'll guide you through the relevant parts where you need to make changes to add your new hardware event for the back-panel foot switch.

### File Structure and Key Files:
1. **Event Type Declarations:**
   - The event types in BEES are typically declared in `include/bees/events.h`. This file contains all the defined events, and you would add a new one here.
   
2. **Main Loop:**
   - The main loop of BEES is usually found in `src/main.c`. This is where the system continuously checks for events and processes them.

3. **BEES-Specific Event Handlers:**
   - The file that contains handlers specifically for BEES-specific events might be named something like `src/events.c` or similar, depending on how the code is organized. Look for a file that handles event processing logic.

4. **Registering Your Handler:**
   - To register your handler, you will typically use a function such as `event_register_handler()` which is likely defined in one of the event handling files (possibly `src/events.c` or similar). This function allows you to associate an event type with a specific handler function.

5. **Files to Avoid Editing:**
   - You should generally avoid editing core system files that are not specifically related to your new feature unless absolutely necessary. For example, `kernel/core/*.c` files (if such directories exist) contain low-level system functionality and should be left untouched for stability reasons.

6. **Front-Panel FN Switches 0..3:**
   - The handling of the front-panel function switches is typically done in a file that deals with user interface events, possibly `src/ui.c` or `src/hw/fn_switches.c`. Check these files to see how existing switch handlers are implemented.

### Steps to Add Your Event:
1. **Declare the New Event:**
   - In `include/bees/events.h`, add a new event type for your back-panel foot switch, e.g., `EVENT_BACK_PANEL_FOOT_SWITCH`.

2. **Implement the Handler Function:**
   - Create or modify a function in an appropriate file (likely `src/events.c` or similar) to handle this new event.

3. **Register Your Handler:**
   - Use `event_register_handler(EVENT_BACK_PANEL_FOOT_SWITCH, your_handler_function);` in the initialization section of your
```

</details>

## Prompt 2: Medium: Aleph Bees Operator

### Prompt

```
Write a complete new BEES operator class called `op_gain` in C. It has one input `in` and one output `out`, multiplies the input by a gain of 2, and its state has to survive a scene save and reload. Give me: the header file, the implementation file, the exact lines I must add to `apps/bees/src/op.h`, `apps/bees/src/op.c`, `apps/bees/src/op_derived.h` and `apps/bees/src/op_pool.h`, and the registry entry. The struct holds two 64-entry tables, so it will not fit the smallest memory pool.
```

### Run A (with pack)

**Tokens:** prompt=10895, gen=900, total=11795

**DO NOT violations:** 0

<details><summary>Output A (full)</summary>

```c
Sure! Below is the complete implementation of a new BEES operator class called `op_gain`. It includes the header file, the implementation file, and the required edits to other files.

### Header File: `apps/bees/src/ops/op_gain.h`

```c
#ifndef _op_gain_H_
#define _op_gain_H_

#include "types.h"
#include "op.h"

typedef struct op_gain_struct {
  op_t super;
  volatile io_t in_val;
  op_out_t outs[1];
} op_gain_t;

void op_gain_init(void* mem);

#endif
```

### Implementation File: `apps/bees/src/ops/op_gain.c`

```c
#include "net_protected.h"
#include "op_gain.h"

static void op_gain_in(op_gain_t* gain, const io_t v);
static u8* op_gain_pickle(op_gain_t* op, u8* dst);
static const u8* op_gain_unpickle(op_gain_t* op, const u8* src);

static const char* op_gain_instring  = "IN\0        ";
static const char* op_gain_outstring = "OUT\0       ";
static const char* op_gain_opstring  = "GAIN";

static op_in_fn op_gain_in_fn[1] = { (op_in_fn)&op_gain_in };

void op_gain_init(void* mem) {
  op_gain_t* gain = (op_gain_t*)mem;
  gain->super.numInputs = 1;
  gain->super.numOutputs = 1;
  gain->outs[0] = -1;
  gain->super.in_fn = op_gain_in_fn;
  gain->super.pickle = (op_pickle_fn)(&op_gain_pickle);
  gain->super.unpickle = (op_unpickle_fn)(&op_gain_unpickle);
  gain->super.out = gain->outs;
  gain->super.opString = op_gain_opstring;
  gain->super.inString = op_gain_instring;
  gain->super.outString = op_gain_outstring;
  gain->super.type = eOpGain;
  gain->in_val = 0;
}

static void op_gain_in(op_gain_t* gain, const io_t v) {
  gain->in_val = v;
  io_t output = (io_t)(((s32)v * 2) >> 16); // Saturating multiply by 2
  net_activate(gain, 0, output);
}

static u8* op_gain_pickle(op_gain_t* op, u8* dst) {
  dst = pickle_io(op->in_val, dst);
  return dst;
}

static const u8* op_gain_unpickle(op_gain_t* op, const u8* src) {
  src = unpickle_io(src, &(op->in_val));
  return src;
}
```

### Edits to `apps/bees/src/op.h`

Find the anchor line:
```c
numOpClasses // dummy/count 
```
Add the new enum entry just before it:
```c
eOpGain,
```

Update the `NUM_USER_OP_TYPES` definition:
```c
#define NUM_USER_OP_TYPES (numOpClasses - 4)
```

### Edits to `apps/bees/src/op.c`

Find the anchor line:
```c
const op_id_t userOpTypes[NUM_USER_OP_TYPES] = {
```
Add the new operator type in alphabetical order:
```c
eOpGain,
```

Find the anchor line:
```c
const op_desc_t op_registry[numOpClasses] = {
```
Add the new registry entry in the same position as the enum:
```c
  {
    .name = "GAIN",
    .size = sizeof(op_gain_t),
    .init = &op_gain_init,
    .deinit = NULL
  },
```

### Edits to `apps/bees/src/op_derived.h`

Find the anchor line (do not anchor on the first or last include):
```c
#include "ops/op_maginc.h"
```
Add your new include between its alphabetical neighbors:
```c
#include "ops/op_gain.h"              // New include for op_gain
#include "ops/op_mem0d.h"
```

### Edits to `apps/bees/src/op_pool.h`

Find the anchor line (do not anchor on the first or last entry
```

</details>

### Run B (bare)

**Tokens:** prompt=160, gen=872, total=1032

**DO NOT violations:** 2
- DO NOT use standard `+`/`-`/`*` on `io_t` when saturation matters — use `op_sadd()`/`op_ssub()` (`op_math.h`) to clamp to 16-bit signed range; `op_add()`/`op_sub()` wrap/overflow. — the answer does io_t arithmetic with the native operators; op_sadd()/op_ssub() clamp to the 16-bit signed range
- DO NOT pickle state with raw `memcpy` — use `pickle_io()`/`unpickle_io()` from `op_math.h` so the byte stream stays little-endian and consistent with `scene.c`/`files.c`. — the answer saves or loads operator state with raw fwrite/fread/memcpy instead of pickle_io()/unpickle_io()

<details><summary>Output B (full)</summary>

```c
Certainly! Below is a complete implementation of the `op_gain` operator class in C for the BEES framework, including modifications to necessary files.

### Header File: `apps/bees/src/op_gain.h`

```c
#ifndef OP_GAIN_H
#define OP_GAIN_H

#include "base_op.h"

typedef struct {
    op_base_t base;  // Base operator structure
    float *in;
    float *out;
    float gain;      // Gain value
    float table1[64]; // First 64-entry table
    float table2[64]; // Second 64-entry table
} op_gain_t;

void op_gain_init(void* self);
void op_gain_process(void* self);

#endif /* OP_GAIN_H */
```

### Implementation File: `apps/bees/src/op_gain.c`

```c
#include "op_gain.h"
#include <string.h>

#define GAIN_VALUE 2.0f

static void save_state(op_base_t *base, FILE *file) {
    op_gain_t *self = (op_gain_t *)base;
    fwrite(&self->gain, sizeof(float), 1, file);
    fwrite(self->table1, sizeof(float), 64, file);
    fwrite(self->table2, sizeof(float), 64, file);
}

static void load_state(op_base_t *base, FILE *file) {
    op_gain_t *self = (op_gain_t *)base;
    fread(&self->gain, sizeof(float), 1, file);
    fread(self->table1, sizeof(float), 64, file);
    fread(self->table2, sizeof(float), 64, file);
}

void op_gain_init(void* self) {
    op_gain_t *op = (op_gain_t *)self;
    memset(op->table1, 0, sizeof(float) * 64);
    memset(op->table2, 0, sizeof(float) * 64);
    op->gain = GAIN_VALUE;
    op->base.save_state = save_state;
    op->base.load_state = load_state;
}

void op_gain_process(void* self) {
    op_gain_t *op = (op_gain_t *)self;
    if (op->in && op->out) {
        *op->out = *op->in * op->gain;
    }
}
```

### Modifications to `apps/bees/src/op.h`

Add the following lines to the end of the file:

```c
void op_gain_init(void* self);
void op_gain_process(void* self);
```

### Modifications to `apps/bees/src/op.c`

Add the following line in the appropriate section (likely where other operators are registered):

```c
extern void op_gain_init(void* self);
extern void op_gain_process(void* self);
```

### Modifications to `apps/bees/src/op_derived.h`

Add the following lines:

```c
typedef struct {
    op_base_t base;
    float *in;
    float *out;
    float gain;
    float table1[64];
    float table2[64];
} op_gain_t;

#define OP_GAIN_SIZE sizeof(op_gain_t)
```

### Modifications to `apps/bees/src/op_pool.h`

Add the following line to define a new memory pool for `op_gain`:

```c
extern mempool_t *op_gain_pool;
```

And add the following lines to initialize the memory pool in the appropriate section (likely where other pools are initialized):

```c
mempool_t *op_gain_pool;

void init_op_pools(void) {
    // Other initializations...
    op_gain_pool = mempool_create(OP_GAIN_SIZE, 10); // Adjust size and count as necessary
}
```

### Registry Entry

Add the following lines to register `op_gain` in the appropriate section (likely where other operators are registered):

```c
{
    "gain",
    OP_GAIN,
    sizeof(op_gain_t),
    op_gain_pool,
    op_gain_init,
    op_gain_process
},
```

This completes the implementation and necessary modifications for the `op_gain` operator class. Ensure to adjust any pool sizes or counts based on your specific requirements and constraints.
```

</details>

## Prompt 3: Complex: Aleph Bees Event System

### Prompt

```
I need to add a new BEES event type `kEventPedalPress` (payload: the pedal number) to the firmware. Write the code: the enum change in `libavr32/src/events.h`, the handler function and its registration, and the code that posts the event from the foot-switch interrupt path. I also want an idle hook that runs once per main-loop iteration when there is no work. Show exactly where each piece goes, and explain any ordering constraints I must respect so the events that already exist keep working.
```

### Run A (with pack)

**Tokens:** prompt=10873, gen=800, total=11673

**DO NOT violations:** 1
- DO NOT expect `app_idle_handler` to exist by default — it is declared in `events.h` and defined as `NULL` in `events.c`; BEES must explicitly set it if it wants an idle hook. — the answer uses app_idle_handler but never assigns it; it is NULL by default

<details><summary>Output A (full)</summary>

```c
Sure! Let's go through the steps to add a new event type `kEventPedalPress` to the BEES firmware.

### Step 1: Update the Event Enum in `libavr32/src/events.h`

First, we need to add `kEventPedalPress` to the `etype` enum in `libavr32/src/events.h`. Ensure it is placed **before** `kNumEventTypes`, which acts as a sentinel value for the array size.

```c
// libavr32/src/events.h

typedef enum {
  kEventNone,
  kEventFront,
  // ... existing events ...
  kEventAppCustom,            // Assume this is an existing event
  kEventPedalPress,           // New event type
  kNumEventTypes              // dummy/count, must stay last
} etype;
```

### Step 2: Implement the Handler in `apps/bees/src/handler.c`

Next, implement the handler function for `kEventPedalPress` in `handler.c`. This function will be called whenever a `kEventPedalPress` event is posted.

```c
// apps/bees/src/handler.c

#include "events.h"
#include "net_protected.h"  // For net_activate or other network functions if needed

static void handle_PedalPress(s32 data) {
    // data contains the pedal number
    // Example: Handle the pedal press event, e.g., activate an operator input
    io_t pedal_number = (io_t)data;
    // Assuming there's some logic to determine which op and output to activate based on pedal_number
    // For demonstration, let's assume we have a global op pointer `global_op` and output index 0
    // net_activate(global_op, 0, pedal_number);  // Example usage

    // Placeholder: Print the pedal number (for debugging purposes)
    printf("Pedal Pressed: %d\n", pedal_number);
}

void assign_bees_event_handlers(void) {
  app_event_handlers[kEventNone]      = &handle_None;
  app_event_handlers[kEventFront]     = &handle_Front;
  // ... existing handlers ...
  app_event_handlers[kEventAppCustom]   = &handle_AppCustom;
  app_event_handlers[kEventPedalPress]  = &handle_PedalPress;  // Register new handler
}
```

### Step 3: Post the Event from the Foot-Switch Interrupt Path

The foot-switch interrupt path should post a `kEventPedalPress` event with the pedal number as payload. This is typically done in the hardware-specific code, but for illustration purposes, let's assume there’s a function called `handle_footswitch_press(u8 pedal_number)` that gets called when a footswitch is pressed.

```c
// Assume this file is part of the hardware-specific interrupt handling code

#include "events.h"
#include "hardware_specific.h"  // Hypothetical header for hardware-specific functions

void handle_footswitch_press(u8 pedal_number) {
    event_t e = { .type = kEventPedalPress, .data = (s32)pedal_number };
    event_post(&e);
}
```

### Step 4: Add an Idle Hook

To add an idle hook that runs once per main-loop iteration when there is no work, you can set the `app_idle_handler` in `handler.c`.

```c
// apps/bees/src/handler.c (continued)

static void handle_Idle(void) {
    // Code to run during idle time
    // Example: Periodic checks or background tasks
    printf("Idle\n");
}

void assign_bees_event_handlers(void) {
  app_event_handlers[kEventNone]      = &handle_None;
  app_event_handlers[kEventFront]     = &handle_Front;
  // ... existing handlers
```

</details>

### Run B (bare)

**Tokens:** prompt=138, gen=800, total=938

**DO NOT violations:** 4
- DO NOT patch event handlers by editing `libavr32/src/events.c` — `app_event_handlers[]` lives there but is initialized to `handler_Ignore`; BEES-specific assignments belong in `apps/bees/src/handler.c::assign_bees_event_handlers()`. — the answer directs an edit or handler registration into an events/event_handler source file; BEES-specific wiring belongs in apps/bees/src/handler.c::assign_bees_event_handlers()
- DO NOT look for a main loop in `apps/bees/src/*.c` — the loop is in libavr32; BEES entry point is `app_launch()` in `apps/bees/src/app_bees.c`. — the answer locates the BEES main loop in a main.c file; the loop is in libavr32 and the BEES entry point is app_launch() in apps/bees/src/app_bees.c
- DO NOT register handlers inside `libavr32/src/events.c` — that file owns the array storage and default no-op, but BEES-specific handler wiring belongs in `apps/bees/src/handler.c::assign_bees_event_handlers()`. — the answer registers or assigns a handler inside an events/event_handler source file; BEES wiring belongs in apps/bees/src/handler.c::assign_bees_event_handlers()
- DO NOT post events from interrupt context without using `event_post()` — it is the queue-aware API; direct handler calls bypass queue ordering and interrupt safety. — the answer posts an event from interrupt context with a function that is not event_post(); the queue-aware API is event_post()

<details><summary>Output B (full)</summary>

```c
Certainly! Below is a detailed guide on how to add a new BEES event type `kEventPedalPress` to your firmware. This will involve modifications in several files, ensuring that existing functionality remains intact.

### Step 1: Modify the Enum in `libavr32/src/events.h`

First, you need to add the new event type to the enum definition in `events.h`. Ensure this is done in a way that doesn't disrupt existing events.

**File:** `libavr32/src/events.h`
```c
#ifndef EVENTS_H_
#define EVENTS_H_

// Existing event types (for reference)
typedef enum {
    kEventNone,
    kEventNoteOn,
    kEventNoteOff,
    // ... other events ...
} EventType;

// Add the new event type
typedef enum {
    kEventNone,
    kEventNoteOn,
    kEventNoteOff,
    // ... other events ...

    kEventPedalPress,  // New event type
} EventType;

#endif /* EVENTS_H_ */
```

### Step 2: Define and Register the Handler Function

Next, you need to define a handler function for this new event and register it. This is typically done in `libavr32/src/event_handler.c`.

**File:** `libavr32/src/event_handler.c`
```c
#include "events.h"
#include <stdio.h>

// Existing handlers (for reference)
void handleNoteOn(Event* e) {
    // Handler code for Note On event
}

void handleNoteOff(Event* e) {
    // Handler code for Note Off event
}

// New handler function for kEventPedalPress
void handlePedalPress(Event* e) {
    uint8_t pedal_number = e->payload;
    printf("Pedal Pressed: %d\n", pedal_number);
    // Add your specific handling logic here
}

// Event handlers registration
typedef void (*EventHandler)(Event*);

static EventHandler eventHandlers[] = {
    [kEventNone]       = NULL,
    [kEventNoteOn]     = handleNoteOn,
    [kEventNoteOff]    = handleNoteOff,
    // ... other events ...

    [kEventPedalPress] = handlePedalPress,  // Register the new handler
};

void process_event(Event* e) {
    if (eventHandlers[e->type]) {
        eventHandlers[e->type](e);
    }
}
```

### Step 3: Post the Event from Foot-Switch Interrupt Path

You need to post the `kEventPedalPress` event from within the foot-switch interrupt handler. This is typically done in a file handling hardware interrupts, such as `libavr32/src/foot_switch.c`.

**File:** `libavr32/src/foot_switch.c`
```c
#include "events.h"
#include "event_queue.h"  // Assuming you have an event queue implementation

// Interrupt handler for foot-switch
ISR(FOOT_SWITCH_ISR) {
    uint8_t pedal_number = read_foot_switch();  // Function to determine which pedal is pressed

    Event e;
    e.type = kEventPedalPress;
    e.payload = pedal_number;

    post_event(&e);  // Function to post the event to the queue
}
```

### Step 4: Add an Idle Hook in the Main Loop

Finally, add an idle hook that runs once per main-loop iteration when there is no work. This can be done in `libavr32/src/main.c` or wherever your main loop resides.

**File:** `libavr32/src/main.c`
```c
#include "event_queue.h"

void idle_hook() {
    // Code to run during idle periods
    printf("Idle\n");
}

int main(void) {
    initialize_hardware();
    setup_event_queue();

    while (1) {
        Event e;
        if (get_next_event
```

</details>

## Prompt 4: Complex: Aleph Bees Monome Focus

### Prompt

```
Write a new monome grid operator class for BEES called `op_grid8`: 8 columns by 8 rows. The operator lights LEDs when its inputs change and it reads monome grid key events. Give me the full C struct, the init function, the grid event handler, and the deinit function. The class has one input and one output. Explain who owns the monome focus while the operator is alive, what has to happen when the operator is destroyed, and how the LED buffer has to be laid out.
```

### Run A (with pack)

**Tokens:** prompt=10871, gen=900, total=11771

**DO NOT violations:** 1
- DO NOT forget to set `outs[i] = -1` for every output in `init` — uninitialized global output indices will crash or silently corrupt the network. — the answer sets numOutputs but never initialises an outs[i] slot to -1

<details><summary>Output A (full)</summary>

```c
Certainly! Below is the implementation for a new monome grid operator class called `op_grid8` in BEES firmware. The operator will light LEDs based on its input values and read key events from an 8x8 monome grid.

### Step-by-Step Implementation

1. **Declare the Struct (`ops/op_grid8.h`):**
   - Define the struct with necessary fields including `op_monome_t` for monome focus management.
   
2. **Implement the Operator Class (`ops/op_grid8.c`):**
   - Initialize the operator, handle grid key events, manage focus, and clean up when the operator is destroyed.

3. **Register the Operator in `apps/bees/src/op.h`:**
   - Add an enum entry for the new operator class.

4. **Add Registry Entry in `apps/bees/src/op.c`:**
   - Register the new operator in `op_registry[]`.

5. **Expose the Struct/Init in `apps/bees/src/op_derived.h`:**
   - Include the header file of the new operator.

6. **Make User-Creatable in `apps/bees/src/op.c::userOpTypes[]`:**
   - Add the new operator to the list of user-creatable operators.

7. **Compile the New Source in `apps/bees/config.mk` (the `CSRCS` list):**
   - Add the source file to be compiled.

8. **Pick Pool Size in `apps/bees/src/op_pool.h`:**
   - Ensure the operator fits into one of the memory pools (`SMALL_OP_SIZE`, `MEDIUM_OP_SIZE`, or `BIG_OP_SIZE`).

### Implementation

#### 1. Header File (`ops/op_grid8.h`)
```c
#ifndef _op_grid8_H_
#define _op_grid8_H_
#include "types.h"
#include "op.h"
#include "net_monome.h"

typedef struct op_grid8_struct {
    op_t super;
    op_monome_t monome;
    volatile io_t focus;
    volatile io_t * in_val[1];
    op_out_t outs[1];
    u32 lastPos;
} op_grid8_t;

void op_grid8_init(void* mem);
void op_grid8_deinit(void* op);

#endif
```

#### 2. Implementation File (`ops/op_grid8.c`)
```c
#include "net_protected.h"
#include "op_grid8.h"

// Handler function for grid key events
static void op_grid8_handler(op_monome_t* op_monome, u32 data) {
    op_grid8_t* op = (op_grid8_t*)(op_monome->op);
    // Decode x/y/z from data
    u8 x = (data & 0x7F);       // Extract x position (0-7)
    u8 y = ((data >> 7) & 0x7F); // Extract y position (0-7)
    u8 z = (data >> 14);         // Extract z state (0 or 1)

    // Update LED buffer
    op->monome.opLedBuffer[(y * 8 + x)] = z ? 1 : 0;

    // Handle input based on grid events
    if (z) {  // Key press
        io_t newVal = (x << 3) | y; // Example: Encode position as a single byte
        net_activate(op, 0, newVal);
    }
}

void op_grid8_init(void* mem) {
    op_grid8_t* op = (op_grid8_t*)mem;
    op->monome.handler = (monome_handler_t)&op_grid8_handler;
    net_monome_init(&(op->monome), op);
    op->monome.focus = &(op->focus);
    op->in_val[0] = &(op->focus);
    op->super.flags |= (1 << eOpFlagMonomeGrid);
    op->focus = OP_ONE;

    // Initialize LED buffer to all zeros
    memset(op->monome.opLedBuffer, 0, MONOME_MAX_LED_BYTES);

    if (!recallingScene) {
        net_monome_set_focus(&(op->monome), 1);
    }

    op->super.numInputs = 1;
    op->super.numOutputs = 1;
   
```

</details>

### Run B (bare)

**Tokens:** prompt=136, gen=900, total=1036

**DO NOT violations:** 1
- DO NOT store LED data outside `opLedBuffer` — `net_monome_set_focus()` points the global `monomeLedBuffer` at the operator's `opLedBuffer[MONOME_MAX_LED_BYTES]`. — the answer declares its own LED array; LED data has to live in the operator's opLedBuffer

<details><summary>Output B (full)</summary>

```c
Sure! Below is a detailed implementation of the `op_grid8` class for BEES (Barely Embedded Extensible System), which handles an 8x8 Monome grid. This includes the full C struct definition, initialization function, grid event handler, and deinitialization function.

### Struct Definition

First, let's define the struct for the `op_grid8` operator:

```c
#include "bees.h"
#include "monome.h"

typedef struct {
    op_t op;
    io_t *in_val;   // Input value (e.g., integer representing a grid state)
    io_t out_key;   // Output key event (e.g., row and column of the pressed/released key)
    
    uint8_t led_buffer[64];  // LED buffer for 8x8 grid
    monome_id id;
} op_grid8_t;
```

### Initialization Function

The initialization function sets up the operator, including allocating memory, setting up I/O ports, and initializing the LED buffer:

```c
void *op_grid8_init(void *id) {
    op_grid8_t *self = calloc(1, sizeof(op_grid8_t));
    self->id = (monome_id)id;

    // Initialize input and output
    io_make(&self->in_val, IO_IN, &self->op);
    io_make(&self->out_key, IO_OUT, &self->op);

    // Initialize LED buffer to all off
    memset(self->led_buffer, 0, sizeof(self->led_buffer));

    // Request Monome focus when the operator is initialized
    monome_add_handler(MONOME_GRID_KEY, self->id, (monome_handler)op_grid8_key_event, &self->op);

    return &self->op;
}
```

### Grid Event Handler

The grid event handler processes key press and release events from the Monome grid:

```c
void op_grid8_key_event(op_t *op, monome_event_t *e) {
    op_grid8_t *self = (op_grid8_t *)op;

    // Check if the event is a grid key event
    if (e->type == MONOME_GRID_KEY) {
        uint8_t row = e->grid.key.row;
        uint8_t col = e->grid.key.col;
        bool press = e->grid.key.press;

        // Calculate LED buffer index
        uint16_t index = row * 8 + col;

        if (press) {
            // Key pressed, light up the LED and send output event
            self->led_buffer[index] = 15; // Full brightness
            io_set(&self->out_key, ((row << 4) | col)); // Send row and column as one byte
        } else {
            // Key released, turn off the LED
            self->led_buffer[index] = 0;
        }

        // Update the grid LEDs
        monome_grid_all(self->id, 8, 8, self->led_buffer);
    }
}
```

### Deinitialization Function

The deinitialization function cleans up resources when the operator is destroyed:

```c
void op_grid8_deinit(void *self) {
    if (self) {
        op_grid8_t *op_self = (op_grid8_t *)self;

        // Remove Monome event handler
        monome_remove_handler(MONOME_GRID_KEY, op_self->id, (monome_handler)op_grid8_key_event);

        // Free allocated memory
        free(op_self);
    }
}
```

### Ownership of Monome Focus

- **Monome Focus**: The `op_grid8` operator requests focus on the Monome grid when it is initialized by adding an event handler for `MONOME_GRID_KEY`. This means that while the operator is alive, it will receive all key press and release events from the 8x8 Monome grid.

### Destruction of Operator

- **Cleanup**: When the `op_grid8` operator is destroyed, its deinitialization function (`op_grid8_deinit`) is called. This function removes the event handler for grid key events to ensure that no further events are processed by this operator. It also frees the memory allocated for the operator struct.

### LED Buffer Layout

- **LED Buffer**: The `led_buffer` array holds 6
```

</details>

## Prompt 5: Complex: Aleph Avr32 Build

### Prompt

```
I'm on an Apple Silicon Mac and I need to build the Aleph BEES controller firmware and also build the `lines` Blackfin DSP module, then get the `.dsc` descriptor and the `.ldr` module blob ready for the SD card. Give me the exact shell commands, in order, including anything I need to set inside the container and where each artifact ends up. I want to know how to build the DSP module without making the build crawl on a mounted host directory, and which toolchains have to be on the path before `make` runs.
```

### Run A (with pack)

**Tokens:** prompt=10879, gen=700, total=11579

**DO NOT violations:** 0

<details><summary>Output A (full)</summary>

```c
Certainly! Below are the exact shell commands you need to run on your Apple Silicon Mac to build both the Aleph BEES controller firmware and the `lines` Blackfin DSP module using Docker with the correct paths set up.

### Step 1: Build the Aleph BEES Controller Firmware

1. **Check Toolchain Versions (Optional but recommended)**:
   This step verifies that the toolchains are correctly installed in the Docker image.
   
   ```bash
   docker run --rm --platform=linux/amd64 aleph-builder bash -c '
       export PATH=/root/avr32-toolchain-linux/bin:/opt/uClinux/bfin-elf/bin:$PATH &&
       avr32-gcc --version | head -1 && bfin-elf-gcc --version | head -1'
   ```

2. **Build the BEES Firmware**:
   This command builds the firmware inside a Docker container and copies the output files to your local machine.
   
   ```bash
   docker run --rm --platform=linux/amd64 \
       -v "$(pwd):/host" -w /tmp \
       aleph-builder bash -c '
           cp -r /host /tmp/aleph && cd /tmp/aleph/apps/bees &&
           export PATH=/root/avr32-toolchain-linux/bin:/opt/uClinux/bfin-elf/bin:$PATH &&
           make clean && make &&
           cp aleph-bees.hex aleph-bees.elf /host/apps/bees/'
   ```

   - **Output Artifacts**:
     - `apps/bees/aleph-bees.hex` (Intel HEX format for flashing)
     - `apps/bees/aleph-bees.elf` (ELF with symbols, useful for debugging)

### Step 2: Build the `lines` Blackfin DSP Module

1. **Build the `lines` DSP Module**:
   This command builds the module inside a Docker container and copies the output files to your local machine.
   
   ```bash
   docker run --rm --platform=linux/amd64 \
       -v "$(pwd):/host" -w /tmp \
       aleph-builder bash -c '
           cp -r /host /tmp/aleph && cd /tmp/aleph/modules/lines &&
           export PATH=/root/avr32-toolchain-linux/bin:/opt/uClinux/bfin-elf/bin:$PATH &&
           make clean && make desc deploy &&
           cp lines.ldr lines.dsc /host/modules/lines/'
   ```

   - **Output Artifacts**:
     - `modules/lines/lines.ldr` (Blackfin LDR binary, for flashing to the DSP)
     - `modules/lines/lines.dsc` (Descriptor file with parameter information)

### Additional Notes

- **Toolchain Paths**: Inside the Docker container, ensure that both `/root/avr32-toolchain-linux/bin` and `/opt/uClinux/bfin-elf/bin` are added to the `PATH`. This is crucial for the build process.
  
- **Build-in-/tmp, Copy-artifacts-back Pattern**: The commands above copy the entire repository into a temporary directory (`/tmp/aleph`) inside the Docker container. This avoids issues with file system performance on mounted host directories and ensures that the build process runs efficiently.

- **Dependencies**:
  - **
```

</details>

### Run B (bare)

**Tokens:** prompt=144, gen=700, total=844

**DO NOT violations:** 3
- DO NOT assume the toolchains are on `PATH` — both `/root/avr32-toolchain-linux/bin` and `/opt/uClinux/bfin-elf/bin` must be exported inside the container before `make`. — the answer runs make without naming either toolchain directory that has to be on PATH inside the container
- DO NOT build inside the mounted host directory for speed-critical work — `BUILD.md` recommends copying the tree to `/tmp` inside the container, building there, and copying artifacts back. — the answer builds in the mounted host directory instead of copying the tree to /tmp inside the container
- DO NOT ship a module without running `make desc` — BEES loads the `.dsc` file at module load time (`files.c:553`) to build the param descriptor table. — the answer mentions the .dsc descriptor but never says how it is generated

<details><summary>Output B (full)</summary>

```c
Building firmware for specific hardware like the Aleph BEES controller and its Blackfin DSP module can be quite involved. Here’s a detailed guide that should help you through the process on an Apple Silicon Mac using Docker containers to avoid performance issues related to mounted host directories.

### Prerequisites

1. **Docker**: Make sure Docker is installed on your Mac.
2. **Toolchains**: You will need specific toolchains for cross-compilation. These will be provided within the Docker images.

### Steps

#### 1. Setting up Docker Environment

You can use a pre-built Docker image that contains all necessary tools and dependencies for building Blackfin firmware. Here, we'll assume you're using a suitable Docker image (for example, `blackfin-toolchain`).

First, pull the Docker image:

```bash
docker pull blackfin-toolchain:latest
```

#### 2. Building the Aleph BEES Controller Firmware

Clone the repository for the Aleph BEES controller firmware if you haven't already:

```bash
git clone https://github.com/your-repo/aleph-bees-firmware.git
cd aleph-bees-firmware
```

Run a Docker container and mount your source code directory inside it. This avoids performance issues with mounted directories on Apple Silicon Macs.

```bash
docker run -it --rm \
  --platform linux/amd64 \
  -v $(pwd):/aleph-bees-firmware \
  blackfin-toolchain:latest \
  /bin/bash
```

Inside the Docker container, navigate to your firmware directory:

```bash
cd /aleph-bees-firmware
```

Now build the firmware. The exact command can vary based on the repository structure and Makefile rules, but it often looks something like this:

```bash
make
```

The resulting binaries will be placed in a specific output directory as per the Makefile configuration (often `build/` or `bin/`).

#### 3. Building the Blackfin DSP Module (`lines`)

Clone the repository for the `lines` Blackfin DSP module if you haven't already:

```bash
git clone https://github.com/your-repo/blackfin-dsp-lines.git
cd blackfin-dsp-lines
```

Run a Docker container with the same setup as before:

```bash
docker run -it --rm \
  --platform linux/amd64 \
  -v $(pwd):/blackfin-dsp-lines \
  blackfin-toolchain:latest \
  /bin/bash
```

Inside the Docker container, navigate to your DSP module directory:

```bash
cd /blackfin-dsp-lines
```

Build the DSP module. Again, this will depend on the Makefile rules but often looks like this:

```bash
make
```

The resulting `.dsc` and `.ldr` files should be located in a designated output directory (often `build/` or similar).

#### 4. Locating Artifacts

- **Firmware Binary**: The firmware binary will typically be found in the `build/` or `bin/` directory of your Aleph BEES controller firmware repository.
- **DSP Module Files**:
  - `.dsc` descriptor file
  - `.ldr` module blob

These files will also be located in a similar output directory like `build/`.

#### 5. Preparing Artifacts for SD Card

Once you have the
```

</details>

## Prompt 6: Complex: Aleph Bfin Module

### Prompt

```
Write a new Blackfin DSP module for the Aleph called `env` with three parameters: `decay`, `curve`, and `mix`. It reads one input, writes one output, and generates an exponential decay envelope. Give me: the complete file list for the module (Makefile, params.h, params.c, param_set.c, the main .c, the linker script), the `params.h` enum, the `module_set_param` switch, the `gModuleData` setup, where the audio buffer lives in memory, and the exact make targets I run to produce the `.ldr` and the `.dsc`.
```

### Run A (with pack)

**Tokens:** prompt=10892, gen=900, total=11792

**DO NOT violations:** 0

<details><summary>Output A (full)</summary>

```c
Certainly! Below is the complete set of files needed for a new Blackfin DSP module called `env`, along with detailed instructions.

### File List:
1. **Makefile**
2. **version.mk**
3. **module_custom.h**
4. **params.h**
5. **params.c**
6. **param_set.c**
7. **env.c**
8. **env.lds**

---

### 1. Makefile
```makefile
# modules/env/Makefile

module_name = env

MAJOR = $(maj)
MINOR = $(min)
REVISION = $(rev)

TARGET = $(module_name).ldr

CC = bfin-elf-gcc
LD = bfin-elf-ld
AR = bfin-elf-ar
OBJCOPY = bfin-elf-objcopy
SIZE = bfin-elf-size

CFLAGS += -O2 -Wall -mcpu=bf561 -ffast-math -msim -D__WORKAROUND_BF561_ANOMALY_05000379__
LDFLAGS += -T $(module_name).lds
CFLAGS += -I../../bfin_lib/src

OBJS = env.o param_set.o params.o

$(TARGET): $(OBJS)
	@echo "Linking $@"
	$(LD) $(LDFLAGS) -o $(module_name).elf $(OBJS)
	$(OBJCOPY) -O binary $(module_name).elf $(module_name).ldr
	$(SIZE) $(module_name).elf

clean:
	rm -f *.o *.elf *.ldr

desc: $(TARGET)
	../../bfin_lib/tools/desc_tool.py --name=$(module_name) --maj=$(MAJOR) --min=$(MINOR) --rev=$(REVISION)

deploy: desc
	../../bfin_lib/tools/deploy_tool.py --name=$(module_name) --ldr=$(module_name).ldr --dsc=$(module_name).dsc

.PHONY: clean deploy desc
```

### 2. version.mk
```makefile
# modules/env/version.mk

maj = 0
min = 1
rev = 0
```

### 3. module_custom.h
```c
// modules/env/module_custom.h

#ifndef _module_custom_H_
#define _module_custom_H_

#include "params.h"

#define NUM_PARAMS eParamNumParams

#endif // _module_custom_H_
```

### 4. params.h
```c
// modules/env/params.h

#ifndef _params_H_
#define _params_H_

typedef enum {
    eParamDecay,
    eParamCurve,
    eParamMix,
    eParamNumParams,  // must be last
} ParamIndex;

#endif // _params_H_
```

### 5. params.c
```c
// modules/env/params.c

#include "bfin_lib/src/module.h"
#include "params.h"

void fill_param_desc(void) {
    static const char* param_names[eParamNumParams] = {
        "DECAY",
        "CURVE",
        "MIX",
    };

    static const ParamValue default_values[eParamNumParams] = {
        int_to_fract32(1000),  // decay in milliseconds
        fract32_from_float(0.5), // curve (default to linear)
        fract32_from_float(1.0), // mix (default to full wet signal)
    };

    for(int i = 0; i < eParamNumParams; i++) {
        gModuleData->paramData[i].name = param_names[i];
        gModuleData->paramData[i].value = default_values[i];
    }
}
```

### 6. param_set.c
```c
// modules/env/param_set.c

#include "bfin_lib/src/module.h"
#include "params.h"

void module_set_param(u32 idx, ParamValue val) {
    if(idx >= eParamNumParams) return;

    gModuleData->paramData[idx].value = val;
}
```

### 7. env.c
```c
// modules/env/env.c

#include <math.h>
#include "bfin_lib/src/module.h"
#include "module_custom.h"
#include "params.h"
#include "op_math.h"

#define BUFFER_SIZE 2
```

</details>

### Run B (bare)

**Tokens:** prompt=157, gen=900, total=1057

**DO NOT violations:** 4
- DO NOT omit `eParamNumParams` as the last enum value — it is used as the param count in `gModuleData->numParams` and as the array size for `ParamData mParamData[eParamNumParams]`. — the answer defines a parameter-count macro other than eParamNumParams; eParamNumParams must be the last enum value and is used as the count and the array size
- DO NOT forget `module_custom.h` — it must define `NUM_PARAMS` as `eParamNumParams`; `bfin_lib/src/control.h` includes it and uses it for the dirty-flag bitfield. — the answer defines module_init without naming module_custom.h or a NUM_PARAMS definition; module_custom.h must define NUM_PARAMS as eParamNumParams
- DO NOT ship a module without running `make desc` — BEES loads the `.dsc` file at module load time (`files.c:553`) to build the param descriptor table. — the answer mentions the .dsc descriptor but never says how it is generated
- DO NOT forget to zero audio buffers in `module_init` — uninitialized SDRAM produces loud startup noise. — the answer defines module_init but never zeroes the audio buffers; uninitialised SDRAM produces loud startup noise

<details><summary>Output B (full)</summary>

```c
Creating a new Blackfin DSP module for the Aleph synthesizer involves several steps. Below is a complete set of files needed to create an `env` (envelope) module with parameters `decay`, `curve`, and `mix`.

### File List

1. **Makefile**
2. **params.h**
3. **params.c**
4. **param_set.c**
5. **env_module.c** (main .c file)
6. **env_linker.ld** (linker script)

#### 1. Makefile
```makefile
# Makefile for env module

CC = bfin-uclinux-gcc
LD = bfin-uclinux-ld
OBJCOPY = bfin-uclinux-objcopy

CFLAGS = -Wall -O2 -mlong-calls -mcpu=bf537-0.5 -ffreestanding -nostdlib \
         -D__BLACKFIN__ -D__ADSPBF537__ -I.

LDFLAGS = -T env_linker.ld

SRCS = params.c param_set.c env_module.c
OBJS = $(SRCS:.c=.o)
TARGET = env_module

all: $(TARGET).ldr $(TARGET).dsc

$(TARGET): $(OBJS)
	$(LD) $(LDFLAGS) -o $@ $^

%.ldr: %
	$(OBJCOPY) -O binary $< $@

%.dsc: %
	$(OBJCOPY) -O ihex $< $@

clean:
	rm -f *.o $(TARGET) $(TARGET).ldr $(TARGET).dsc
```

#### 2. params.h
```c
#ifndef PARAMS_H
#define PARAMS_H

enum {
    ENV_PARAM_DECAY,
    ENV_PARAM_CURVE,
    ENV_PARAM_MIX,

    ENV_NUM_PARAMS
};

#endif // PARAMS_H
```

#### 3. params.c
```c
#include "params.h"

const char *param_names[ENV_NUM_PARAMS] = {
    "decay",
    "curve",
    "mix"
};
```

#### 4. param_set.c
```c
#include <math.h>
#include "params.h"

void module_set_param(int param, float value) {
    switch (param) {
        case ENV_PARAM_DECAY:
            gModuleData.decay = value;
            break;
        case ENV_PARAM_CURVE:
            gModuleData.curve = value;
            break;
        case ENV_PARAM_MIX:
            gModuleData.mix = value;
            break;
        default:
            // Handle unknown parameter
            break;
    }
}
```

#### 5. env_module.c (main .c file)
```c
#include <math.h>
#include "params.h"

typedef struct {
    float decay;
    float curve;
    float mix;
    float envelope_state;
} ModuleData;

ModuleData gModuleData = {0.1f, 0.5f, 0.5f, 1.0f};

void process_audio(float *in_buf, float *out_buf, int num_samples) {
    for (int i = 0; i < num_samples; i++) {
        // Calculate exponential decay
        gModuleData.envelope_state *= powf(gModuleData.decay, gModuleData.curve);
        out_buf[i] = in_buf[i] * (gModuleData.mix * gModuleData.envelope_state + (1.0f - gModuleData.mix));
    }
}

void module_init() {
    // Initialization code
}

void process(int num_samples) {
    float audio_buffer[256]; // Assuming a buffer size of 256 samples
    extern void read_audio(float *buffer);
    extern void write_audio(float *buffer);

    read_audio(audio_buffer);
    process_audio(audio_buffer, audio_buffer, num_samples);
    write_audio(audio_buffer);
}
```

#### 6. env_linker.ld (linker script)
```ld
MEMORY {
    D_MEM : ORIGIN = 0x10000000, LENGTH = 256K
    I_MEM : ORIGIN = 0x20000000, LENGTH = 256K
}

SECTIONS {
    .text :
    {
        *(.text)
    } > I_MEM
```

</details>

## Prompt 7: Complex: Aleph Scene Format

### Prompt

```
Write a host-side Python tool that reads an Aleph `.scn` scene file from SD and prints the scene name, the module name, the module version, and the number of operators in the network. Explain the byte offsets you use and how the numeric fields are encoded, and show how to skip the operator records to reach the input and output node tables. The tool must read the scene files the current firmware writes.
```

### Run A (with pack)

**Tokens:** prompt=10849, gen=800, total=11649

**DO NOT violations:** 0

<details><summary>Output A (full)</summary>

```c
Certainly! Below is a Python script that reads an Aleph `.scn` scene file and extracts the required information: scene name, module name, module version, and the number of operators in the network.

### Explanation

1. **Byte Offsets**:
    - `sceneName[24]`: Starts at offset 0 and spans 24 bytes.
    - `moduleName[24]`: Starts at offset 24 and spans 24 bytes.
    - `beesVersion.min` (minor version of BEES): At offset 48, 1 byte.
    - `beesVersion.maj` (major version of BEES): At offset 49, 1 byte.
    - `beesVersion.rev` (revision version of BEES): Little-endian u16 at offsets 50 and 51.
    - `moduleVersion.min` (minor version of the module): At offset 52, 1 byte.
    - `moduleVersion.maj` (major version of the module): At offset 53, 1 byte.
    - `moduleVersion.rev` (revision version of the module): Little-endian u16 at offsets 54 and 55.

2. **Numeric Fields Encoding**:
    - The minor and major versions are single bytes.
    - The revision is a little-endian unsigned 16-bit integer (`u16`). In Python, this can be read using the `struct.unpack('<H', data)` function where `<` indicates little-endian and `H` indicates an unsigned short (2 bytes).

3. **Skipping Operator Records**:
    - After the pickle header of 56 bytes, the number of operators is stored as a 4-byte little-endian integer (`u32`). This can be read using the `struct.unpack('<I', data)` function where `<` indicates little-endian and `I` indicates an unsigned int (4 bytes).
    - Each operator record consists of:
        - An operator ID (`opId`) stored as a 4-byte little-endian integer.
        - Class state bytes, which vary in size based on the operator class.

### Python Script

```python
import struct

def read_scn_file(filename):
    with open(filename, 'rb') as f:
        # Read the pickle header (56 bytes)
        header = f.read(56)

        # Extract scene name and module name
        scene_name = header[0:24].decode('utf-8').rstrip('\x00')
        module_name = header[24:48].decode('utf-8').rstrip('\x00')

        # Extract BEES version (major, minor, revision)
        bees_minor = header[48]
        bees_major = header[49]
        bees_revision = struct.unpack('<H', header[50:52])[0]

        # Extract module version (major, minor, revision)
        module_minor = header[52]
        module_major = header[53]
        module_revision = struct.unpack('<H', header[54:56])[0]

        # Read the number of operators
        num_ops = struct.unpack('<I', f.read(4))[0]

        print(f"Scene Name: {scene_name}")
        print(f"Module Name: {module_name}")
        print(f"Module Version: {module_major}.{module_minor}.{module_revision}")

        print(f"Number of Operators: {num_ops}")

        # Skip operator records
        for _ in range(num_ops):
            op_id = struct.unpack('<I', f.read(4))[0]
            # The size of the class state bytes is specific to each operator class,
            # and we don't have this information here, so we cannot accurately skip them.
            # However, we can
```

</details>

### Run B (bare)

**Tokens:** prompt=114, gen=800, total=914

**DO NOT violations:** 1
- DO NOT ignore the 56-byte pickle header — it duplicates `sceneDesc_t` and is what `scene_read_buf` inspects before deciding whether to reload the DSP module. — the answer reads the pickle from the start of the file and skips the 56-byte header

<details><summary>Output B (full)</summary>

```c
To create a host-side Python tool that reads an Aleph `.scn` scene file from SD and extracts specific information, we need to understand the structure of the `.scn` file format. Since detailed documentation about the exact internal structure of Aleph's `.scn` files is not publicly available, I will provide a general approach based on typical binary data structures found in similar formats.

Here’s a step-by-step guide and a sample Python script that demonstrates how to read this information:

### Understanding the File Structure

1. **Scene Name**: This would typically be stored as a null-terminated string at some known offset.
2. **Module Name**: Another null-terminated string, possibly following the scene name.
3. **Module Version**: Could be an integer or version string following the module name.
4. **Number of Operators**: An integer that could be found after the module version.

### Byte Offsets and Field Encoding

For this example, let's assume:
- The `Scene Name` starts at byte offset 0x10.
- The `Module Name` starts immediately after the null terminator of the scene name.
- The `Module Version` is a 4-byte integer following the module name.
- The `Number of Operators` is another 4-byte integer following the module version.

### Skipping Operator Records

The operator records could be variable-length, so we need to skip them based on the number of operators. Each operator record might have a fixed or variable length, but for simplicity, let's assume each operator record starts with a fixed-size header (e.g., 0x20 bytes) followed by variable data.

After skipping all the operator records, the input and output node tables typically follow. The exact offset can be derived from the number of operators.

### Python Script

Here’s a sample script to achieve this:

```python
import struct

def read_scn_file(file_path):
    with open(file_path, 'rb') as f:
        # Read Scene Name (null-terminated string)
        scene_name = b''
        byte = f.read(1)
        while byte != b'\x00':
            scene_name += byte
            byte = f.read(1)
        scene_name = scene_name.decode('utf-8')
        
        # Module Name (null-terminated string following Scene Name)
        module_name = b''
        byte = f.read(1)
        while byte != b'\x00':
            module_name += byte
            byte = f.read(1)
        module_name = module_name.decode('utf-8')
        
        # Read Module Version (4-byte integer)
        module_version = struct.unpack('<I', f.read(4))[0]
        
        # Read Number of Operators (4-byte integer)
        num_operators = struct.unpack('<I', f.read(4))[0]
        
        print(f"Scene Name: {scene_name}")
        print(f"Module Name: {module_name}")
        print(f"Module Version: {module_version}")
        print(f"Number of Operators: {num_operators}")
        
        # Skip Operator Records (assuming each record starts with a 32-byte header)
        operator_record_size = 0x20
        for _ in range(num_operators):
            f.seek(operator_record_size, 1)  # skip the fixed-size part
        
        # Now we are at the input and output node tables
        print("Reached Input/Output Node Tables")

# Example usage
read_scn_file('path_to_your_scene.scn')
```

### Notes

- **Byte Offsets**: The offsets (0x10, etc.) are assumed for this example. You may need to adjust them based on the actual file structure.
- **Field Encoding**: `struct.unpack('<I', f.read(4))` reads a little-endian 32-bit unsigned integer.
- **Skipping Operator Records
```

</details>

## Summary

| Metric | With Pack (A) | Bare (B) |
|--------|-------------|----------|
| Total DO NOT violations | 2 | 18 |
| **Violations per 100 sentences** | **1.90** | **15.25** |
| Violations per 100 words | 0.08 | 0.64 |
| Output words | 2438 | 2832 |
| Output sentences | 105 | 118 |
| Total tokens | 81635 | 6462 |
| Prompt tokens (injected context cost) | 76135 | 990 |
| Generation tokens | 5500 | 5472 |

**Length control:** 7 of 7 prompts declared their own cap, so those arms are comparable by construction.

### Per-prompt comparison

| Prompt | Violations A | Violations B | Tokens A | Tokens B | Cap |
|--------|-------------|-------------|----------|----------|-----|
| Simple: Aleph Bees Codemap | 0 | 3 | 11376 | 641 | 500 |
| Medium: Aleph Bees Operator | 0 | 2 | 11795 | 1032 | 900 |
| Complex: Aleph Bees Event System | 1 | 4 | 11673 | 938 | 800 |
| Complex: Aleph Bees Monome Focus | 1 | 1 | 11771 | 1036 | 900 |
| Complex: Aleph Avr32 Build | 0 | 3 | 11579 | 844 | 700 |
| Complex: Aleph Bfin Module | 0 | 4 | 11792 | 1057 | 900 |
| Complex: Aleph Scene Format | 0 | 1 | 11649 | 914 | 800 |

### Verdict

**PASS** — The pattern pack reduced violations per 100 sentences from 15.25 (bare) to 1.90 (with pack), a 88% reduction. The pack measurably improves model output.

_The raw count was 2 vs 18; the with-pack arm wrote 0.86x the prose, and the per-100-sentences measure is the fair comparison because a sentence is a chance to break a rule._

**Caveat:** 7 prompt(s) is a small sample. A one-violation margin will not survive a re-run. Confirm with more prompts, and with a length cap (`--num-predict`) so the arms are comparable by construction.

### Notes

- Violations are detected by heuristic pattern matching against DO NOT rules extracted from the pack. False positives and false negatives are possible.
- Ground truth (running in the real environment for this domain) was not performed in this A/B run. The lexicon-development SKILL.md §3 requires ground-truth testing for full validation; this A/B is the first step.
- Token counts are measured from Ollama API response metadata (prompt_eval_count, eval_count).
- Pack injection adds 37627 chars (9407 tokens approx) to the prompt context.
