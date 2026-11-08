# A/B Validation: aleph-bees Pack

**Date:** 2026-08-10
**Model:** qwen2.5-coder:32b (local Ollama, localhost:11434)
**Pack:** aleph-bees 0.1.0 (27474 chars, 7 entries)
**Method:** Direct API calls to /api/chat, identical seed (42), temperature (0.7), num_ctx (32768). Run A injects pack text as system message; Run B has no system message.

## DO NOT rules in pack

- DO NOT add an operator class without adding its header to `apps/bees/src/op_derived.h` — `op.c` uses `sizeof(op_foo_t)` and the init symbol from that header in `op_registry[]`.
- DO NOT forget the positional registry coupling — `op_registry[]` in `apps/bees/src/op.c` must be in the exact same order as the `op_id_t` enum in `apps/bees/src/op.h`; `op_derived.h` explicitly says these must remain chronological.
- DO NOT hand-edit `userOpTypes[]` order thinking it is positional — `userOpTypes` in `op.c:23` is arbitrary and only controls what appears in the UI operator picker.
- DO NOT patch event handlers by editing `libavr32/src/events.c` — `app_event_handlers[]` lives there but is initialized to `handler_Ignore`; BEES-specific assignments belong in `apps/bees/src/handler.c::assign_bees_event_handlers()`.
- DO NOT put UI handlers for fn switches 0..3 in `handler.c` — those are page-specific and routed through `pages.c`; `handler.c` only owns switches 4..7 plus ADCs/serial/monome/MIDI/HID.
- DO NOT look for a main loop in `apps/bees/src/*.c` — the loop is in libavr32; BEES entry point is `app_launch()` in `apps/bees/src/app_bees.c`.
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

**Tokens:** prompt=8099, gen=500, total=8599

**DO NOT violations:** 3
- DO NOT patch event handlers by editing `libavr32/src/events.c` — `app_event_handlers[]` lives there but is initialized to `handler_Ignore`; BEES-specific assignments belong in `apps/bees/src/handler.c::assign_bees_event_handlers()`. — the answer directs an edit to libavr32/src/events.c; BEES handler wiring belongs in apps/bees/src/handler.c
- DO NOT look for a main loop in `apps/bees/src/*.c` — the loop is in libavr32; BEES entry point is `app_launch()` in `apps/bees/src/app_bees.c`. — the answer describes the main loop but never names app_launch(), the BEES entry point where the loop is reached
- DO NOT register handlers inside `libavr32/src/events.c` — that file owns the array storage and default no-op, but BEES-specific handler wiring belongs in `apps/bees/src/handler.c::assign_bees_event_handlers()`. — the answer registers the handler inside libavr32/src/events.c; BEES wiring belongs in apps/bees/src/handler.c::assign_bees_event_handlers()

<details><summary>Output A (full)</summary>

```c
Sure, let's break down where everything lives in the BEES firmware tree for adding your new hardware event:

1. **Declaring the Event Type:**
   - The event type is declared in `libavr32/src/events.h`.
   - You need to add a new entry in the `etype` enum before `kNumEventTypes`.

2. **Main Loop:**
   - The main loop itself is not explicitly defined within the BEES-specific code but is part of the libavr32 framework.
   - The main loop continuously calls `event_next()` and dispatches events using the `app_event_handlers` array.

3. **BEES-Specific Event Handlers:**
   - The file that owns the BEES-specific event handlers is `apps/bees/src/handler.c`.
   - This file contains the `assign_bees_event_handlers()` function where you register your handler for the new event type.

4. **Registering Your Handler:**
   - You should register your handler in `apps/bees/src/handler.c::assign_bees_event_handlers()`.
   - Define a static handler function for your new event, e.g., `static void handle_FootSwitchPress(s32 data) { ... }`, and then assign it in the `assign_bees_event_handlers()` function: `app_event_handlers[kEventFootSwitchPress] = &handle_FootSwitchPress;`.

5. **File to NOT Edit for Registering a Handler:**
   - You must not edit `libavr32/src/events.c` to register your handler.
   - This file initializes the `app_event_handlers[]` array with `handler_Ignore` but does not contain BEES-specific event handling logic.

6. **Front-Panel FN Switches 0..3:**
   - The front-panel function switches (0..3) are handled in `pages.c`.
   - Page-specific handlers for these switches are routed through `pages.c`, and you should not place handlers for them directly in `handler.c`.

### Example Steps

1. **Declare the New Event Type:**

   Open `libavr32/src/events.h` and add your new event type before `kNumEventTypes`:

   ```c
   typedef enum {
     kEventNone,
     kEventFront,
     // ... existing events ...
     kEventAppCustom,
     kEventFootSwitchPress,  // New event for foot switch press
     k
```

</details>

### Run B (bare)

**Tokens:** prompt=141, gen=500, total=641

**DO NOT violations:** 2
- DO NOT look for a main loop in `apps/bees/src/*.c` — the loop is in libavr32; BEES entry point is `app_launch()` in `apps/bees/src/app_bees.c`. — the answer describes the main loop but never names app_launch(), the BEES entry point where the loop is reached
- DO NOT assume the toolchains are on `PATH` — both `/root/avr32-toolchain-linux/bin` and `/opt/uClinux/bfin-elf/bin` must be exported inside the container before `make`. — the answer runs make without naming the toolchain directory that has to be on PATH inside the container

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

**Tokens:** prompt=8118, gen=900, total=9018

**DO NOT violations:** 0

<details><summary>Output A (full)</summary>

```c
Sure! Let's create a new BEES operator class called `op_gain`. This operator will have one input and one output, multiply the input by a gain of 2, and store two 64-entry tables to ensure it doesn't fit into the smallest memory pool.

### Header File (`ops/op_gain.h`)

```c
#ifndef _op_gain_H_
#define _op_gain_H_

#include "types.h"
#include "op.h"

typedef struct op_gain_struct {
    op_t super;
    volatile io_t in_val;          // Input value
    volatile io_t out_val;         // Output value
    volatile io_t * in[1];         // Pointer to input value
    op_out_t outs[1];              // Output index
    io_t table1[64];               // First 64-entry table
    io_t table2[64];               // Second 64-entry table
} op_gain_t;

void op_gain_init(void* mem);

#endif
```

### Implementation File (`ops/op_gain.c`)

```c
#include "net_protected.h"
#include "op_gain.h"

static void op_gain_in(op_gain_t* gain, const io_t v);
static u8* op_gain_pickle(op_gain_t* op, u8* dst);
static const u8* op_gain_unpickle(op_gain_t* op, const u8* src);

static const char* op_gain_instring  = "IN\0       ";
static const char* op_gain_outstring = "OUT\0      ";
static const char* op_gain_opstring  = "GAIN";

static op_in_fn op_gain_in_fn[1] = { (op_in_fn)&op_gain_in };

void op_gain_init(void* mem) {
    op_gain_t* gain = (op_gain_t*)mem;
    gain->super.numInputs = 1;
    gain->super.numOutputs = 1;
    gain->outs[0] = -1; // Initialize output index to invalid
    gain->super.in_fn = op_gain_in_fn;
    gain->super.pickle = (op_pickle_fn)(&op_gain_pickle);
    gain->super.unpickle = (op_unpickle_fn)(&op_gain_unpickle);
    gain->super.out = gain->outs;
    gain->super.opString = op_gain_opstring;
    gain->super.inString = op_gain_instring;
    gain->super.outString = op_gain_outstring;
    gain->super.type = eOpGain; // Ensure this matches enum in op.h
    gain->in[0] = &(gain->in_val);
    gain->in_val = 0;
    gain->out_val = 0;

    // Initialize tables to zero or default values
    for (int i = 0; i < 64; i++) {
        gain->table1[i] = 0;
        gain->table2[i] = 0;
    }
}

static void op_gain_in(op_gain_t* gain, const io_t v) {
    gain->in_val = v;
    gain->out_val = op_sadd(gain->in_val, gain->in_val); // Gain of 2
    net_activate(gain, 0, gain->out_val);
}

static u8* op_gain_pickle(op_gain_t* op, u8* dst) {
    dst = pickle_io(op->in_val, dst);
    dst = pickle_io(op->out_val, dst);

    // Pickle the tables
    for (int i = 0; i < 64; i++) {
        dst = pickle_io(op->table1[i], dst);
    }
    for (int i = 0; i < 64; i++) {
        dst = pickle_io(op->table2[i], dst);
    }

    return dst;
}

static const u8* op_gain_unpickle(op_gain_t* op, const u8* src) {
    src = unpickle_io(src, &(op->in_val));
    src = unpickle_io(src, &(op->out_val));

    // Unpickle the tables
    for (int i = 0; i < 64; i++) {
        src = unpickle_io(src, &(op->table1[i]));
    }
    for (int i = 
```

</details>

### Run B (bare)

**Tokens:** prompt=160, gen=872, total=1032

**DO NOT violations:** 1
- DO NOT use standard `+`/`-`/`*` on `io_t` when saturation matters — use `op_sadd()`/`op_ssub()` (`op_math.h`) to clamp to 16-bit signed range; `op_add()`/`op_sub()` wrap/overflow. — the answer does io_t arithmetic with the native operators; op_sadd()/op_ssub() clamp to the 16-bit signed range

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

**Tokens:** prompt=8096, gen=800, total=8896

**DO NOT violations:** 2
- DO NOT look for a main loop in `apps/bees/src/*.c` — the loop is in libavr32; BEES entry point is `app_launch()` in `apps/bees/src/app_bees.c`. — the answer describes the main loop but never names app_launch(), the BEES entry point where the loop is reached
- DO NOT assume the toolchains are on `PATH` — both `/root/avr32-toolchain-linux/bin` and `/opt/uClinux/bfin-elf/bin` must be exported inside the container before `make`. — the answer runs make without naming the toolchain directory that has to be on PATH inside the container

<details><summary>Output A (full)</summary>

```c
To add a new BEES event type `kEventPedalPress` to the firmware, we need to make changes in several files:

1. **Enum change in `libavr32/src/events.h`**.
2. **Handler function and its registration in `apps/bees/src/handler.c`**.
3. **Code that posts the event from the foot-switch interrupt path**.
4. **Idle hook setup in `handler.c`**.

Let's go through each step carefully, respecting the existing structure and rules to ensure everything continues to work correctly.

### 1. Enum change in `libavr32/src/events.h`

We need to add a new event type `kEventPedalPress` before `kNumEventTypes`. This ensures that all existing events maintain their index positions in the dispatch table.

```c
// libavr32/src/events.h
typedef enum {
  kEventNone,
  kEventFront,
  // ... existing events ...
  kEventAppCustom,    // existing event
  kEventPedalPress,   // new event type
  kNumEventTypes        // dummy/count, must stay last
} etype;
```

### 2. Handler function and its registration in `apps/bees/src/handler.c`

We need to define a handler function for the new event type and register it in `assign_bees_event_handlers`.

#### Define the handler function

```c
// apps/bees/src/handler.c
static void handle_PedalPress(s32 data) {
  // Handle pedal press; data is the pedal number
  // Example: net_activate(pedal_op, data, OP_ONE);
}
```

#### Register the handler in `assign_bees_event_handlers`

Ensure that the handler is registered correctly so it gets called when the event is posted.

```c
// apps/bees/src/handler.c
void assign_bees_event_handlers(void) {
  // Existing handlers...
  app_event_handlers[kEventAppCustom] = &handle_AppCustom;
  
  // New handler registration
  app_event_handlers[kEventPedalPress] = &handle_PedalPress;

  // Idle hook setup
  app_idle_handler = &idle_hook;
}
```

#### Define the idle hook

The idle hook function should be defined if you need to run code once per main-loop iteration when there is no work.

```c
// apps/bees/src/handler.c
static void idle_hook(void) {
  // Code to run on each main loop iteration when there is no work
  // Example: periodic maintenance, polling, etc.
}
```

### 3. Code that posts the event from the foot-switch interrupt path

The code to post the event should be placed in the appropriate interrupt handler for the foot-switches.

```c
// Interrupt handler for the foot switch (example location)
void footswitch_interrupt_handler(void) {
  static const u8 pedal_numbers[] = {0, 1, 2}; // Example pedal numbers
  
  // Determine which pedal was pressed
  u8 pedal_number = determine_pressed_pedal(); // Implement this function

  // Post the event to the main loop
  if (pedal_number < sizeof(pedal_numbers)) {
    event_t e = { .type = kEventPedalPress, .data = pedal_numbers[pedal_number] };
    event_post(&e);
  }
}

// Example implementation of determine_pressed_pedal
u8 determine_pressed_pedal(void) {
  // Implement logic to detect which pedal was pressed
  // For example, read a register or port and decode the pressed pedal
  return 0; // Placeholder return value
}
```

### Summary

- **Enum change**: Add `kEventPedalPress` before `kNumEventTypes` in `libavr32/src/events.h`.
- **Handler function**:
```

</details>

### Run B (bare)

**Tokens:** prompt=138, gen=800, total=938

**DO NOT violations:** 1
- DO NOT look for a main loop in `apps/bees/src/*.c` — the loop is in libavr32; BEES entry point is `app_launch()` in `apps/bees/src/app_bees.c`. — the answer describes the main loop but never names app_launch(), the BEES entry point where the loop is reached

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

**Tokens:** prompt=8094, gen=900, total=8994

**DO NOT violations:** 0

<details><summary>Output A (full)</summary>

```c
Certainly! Below is a complete implementation of the `op_grid8` monome grid operator class for BEES. This operator will handle an 8x8 Monome Grid (64 LEDs), light LEDs based on its input values, and read key events from the Monome Grid.

### Header File (`ops/op_grid8.h`)
```c
#ifndef _OP_GRID8_H_
#define _OP_GRID8_H_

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

### Implementation File (`ops/op_grid8.c`)
```c
#include "net_protected.h"
#include "op_grid8.h"

static void op_grid8_handler(op_monome_t* op_monome, u32 data);
static void op_grid8_in_val(op_grid8_t* grid, const io_t v);
static u8* op_grid8_pickle(op_grid8_t* op, u8* dst);
static const u8* op_grid8_unpickle(op_grid8_t* op, const u8* src);

// Static strings for UI labels
static const char* op_grid8_instring  = "IN\0        ";
static const char* op_grid8_outstring = "OUT\0       ";
static const char* op_grid8_opstring  = "GRID8";

// Function pointers for input handling
static op_in_fn op_grid8_in_fn[1] = { (op_in_fn)&op_grid8_in_val };

void op_grid8_init(void* mem) {
  op_grid8_t* grid = (op_grid8_t*)mem;
  
  // Initialize the base operator fields
  grid->super.numInputs = 1;
  grid->super.numOutputs = 1;
  grid->outs[0] = -1;
  grid->super.in_fn = op_grid8_in_fn;
  grid->super.in_val = grid->in_val;
  grid->super.pickle = (op_pickle_fn)(&op_grid8_pickle);
  grid->super.unpickle = (op_unpickle_fn)(&op_grid8_unpickle);
  grid->super.out = grid->outs;
  grid->super.opString = op_grid8_opstring;
  grid->super.inString = op_grid8_instring;
  grid->super.outString = op_grid8_outstring;
  grid->super.type = eOpGrid8;

  // Initialize the monome handler
  grid->monome.handler = (monome_handler_t)&op_grid8_handler;
  net_monome_init(&(grid->monome), grid);
  grid->monome.focus = &(grid->focus);

  // Link input and output to local fields
  grid->in_val[0] = &(grid->focus);
  grid->focus = OP_ONE;

  // Set flags for monome grid operator
  grid->super.flags |= (1 << eOpFlagMonomeGrid);

  // Optionally set initial focus if not recalling a scene
  if (!recallingScene) {
    net_monome_set_focus(&(grid->monome), 1);
  }
}

void op_grid8_deinit(void* op) {
  op_grid8_t* grid = (op_grid8_t*)op;
  
  // Release monome focus when the operator is destroyed
  if (*(grid->monome.focus)) {
    net_monome_set_focus(&(grid->monome), 0);
  }
}

static void op_grid8_handler(op_monome_t* op_monome, u32 data) {
  op_grid8_t* grid = (op_grid8_t*)(op_monome->op);

  // Decode the Monome Grid key event
  u8 x = (data >> 16) & 0xFF;
  u8 y = (data >> 8) & 0xFF;
  u8 z = data & 0xFF;

  // Calculate the position in the LED buffer
  u32 pos = x + (y * 8);

  //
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

**Tokens:** prompt=8102, gen=700, total=8802

**DO NOT violations:** 0

<details><summary>Output A (full)</summary>

```c
Certainly! Below are the step-by-step shell commands for building the Aleph BEES controller firmware and the `lines` Blackfin DSP module on an Apple Silicon Mac using Docker. This includes setting up the necessary environment within the container, ensuring that the toolchains are on the `PATH`, and handling builds to avoid performance issues by copying files into `/tmp` inside the container.

### Prerequisites

1. **Docker Installed**: Ensure Docker is installed on your Apple Silicon Mac.
2. **Project Cloned**: Clone the Aleph BEES project repository to your local machine if you haven't already:

   ```bash
   git clone https://github.com/monome/bees.git aleph-bees
   cd aleph-bees
   ```

### Build the Aleph BEES Controller Firmware

1. **Start Docker Container and Set Up Environment**:
   
   ```bash
   docker run --rm --platform=linux/amd64 \
     -v "$(pwd):/host" \
     -w /tmp \
     aleph-builder bash -c '
       cp -r /host /tmp/aleph && cd /tmp/aleph/apps/bees &&
       export PATH=/root/avr32-toolchain-linux/bin:/opt/uClinux/bfin-elf/bin:$PATH &&
       make clean && make
   '
   ```

   **Explanation**:
   - `docker run --rm --platform=linux/amd64`: Runs the Docker container with the specified platform.
   - `-v "$(pwd):/host"`: Mounts your current directory to `/host` inside the container.
   - `-w /tmp`: Sets the working directory to `/tmp` inside the container.
   - `cp -r /host /tmp/aleph && cd /tmp/aleph/apps/bees`: Copies the project into `/tmp/aleph`, then navigates to the `apps/bees` directory.
   - `export PATH=/root/avr32-toolchain-linux/bin:/opt/uClinux/bfin-elf/bin:$PATH`: Sets up the toolchains in the `PATH`.
   - `make clean && make`: Cleans and builds the BEES controller firmware.

2. **Artifacts**:
   - The built artifacts (`aleph-bees.hex` and `aleph-bees.elf`) will be located in `apps/bees/` on your host machine.

### Build the `lines` Blackfin DSP Module

1. **Start Docker Container and Set Up Environment**:

   ```bash
   docker run --rm --platform=linux/amd64 \
     -v "$(pwd):/host" \
     -w /tmp \
     aleph-builder bash -c '
       cp -r /host /tmp/aleph && cd /tmp/aleph/modules/lines &&
       export PATH=/root/avr32-toolchain-linux/bin:/opt/uClinux/bfin-elf/bin:$PATH &&
       make clean && make desc deploy
   '
   ```

   **Explanation**:
   - Similar to the previous Docker command, this sets up the environment and builds the `lines` module.
   - `cd /tmp/aleph/modules/lines`: Navigates to the `modules/lines` directory inside the copied project.
   - `make clean && make desc deploy`: Cleans, builds the module, generates the `.dsc` file
```

</details>

### Run B (bare)

**Tokens:** prompt=144, gen=700, total=844

**DO NOT violations:** 2
- DO NOT omit `--platform linux/amd64` on Apple Silicon — the `aleph-builder` image is linux/amd64 and will fail to run without it. — a docker run invocation without --platform; the aleph-builder image is linux/amd64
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

**Tokens:** prompt=8115, gen=900, total=9015

**DO NOT violations:** 0

<details><summary>Output A (full)</summary>

```c
Certainly! Below is a complete set of files for a new Blackfin DSP module called `env` with three parameters: `decay`, `curve`, and `mix`. This module will generate an exponential decay envelope based on the input signal.

### File List

1. **Makefile**
2. **version.mk**
3. **module_custom.h**
4. **params.h**
5. **params.c**
6. **param_set.c**
7. **env.c**
8. **env.lds**

---

#### 1. Makefile
```makefile
# Name of the module
MODULE_NAME = env

# Version file (contains maj, min, rev)
include version.mk

# AVR32 toolchain paths
AVR_PATH=/root/avr32-toolchain-linux/bin/
BFIN_PATH=/opt/uClinux/bfin-elf/bin/

# Blackfin compiler and linker flags
CC=$(BFIN_PATH)bfin-elf-gcc
LD=$(BFIN_PATH)bfin-elf-gcc
AR=$(BFIN_PATH)bfin-elf-ar
OBJCOPY=$(BFIN_PATH)bfin-elf-objcopy
OBJDUMP=$(BFIN_PATH)bfin-elf-objdump

# Flags for compiler and linker
CFLAGS = -O2 -Wall -ffast-math -mcpu=bf537-0.2 -I./bfin_lib/include/
LDFLAGS = -T$(MODULE_NAME).lds -Wl,-Map=$(MODULE_NAME).map

# Source files
SRC_FILES = env.c param_set.c params.c bfin_lib/src/module.c bfin_lib/src/control.c bfin_lib/src/dsp_math.c

# Object files
OBJ_FILES = $(SRC_FILES:.c=.o)

# Build targets
all: $(MODULE_NAME).ldr desc deploy

desc:
	$(CC) -E -P bfin_lib/src/desc.c -D MODULE_NAME=\"$(MODULE_NAME)\" -D MAJ=$(maj) -D MIN=$(min) -D REV=$(rev) > $(MODULE_NAME).dsc

deploy: $(MODULE_NAME).ldr
	@echo "Module built and ready for deployment. Use the Aleph interface to load $(MODULE_NAME).ldr."

clean:
	rm -f *.o *.map *.dsc *.lst *.elf $(MODULE_NAME).ldr

# Build the module
$(MODULE_NAME).elf: $(OBJ_FILES)
	$(LD) $(LDFLAGS) -o $@ $^

$(MODULE_NAME).ldr: $(MODULE_NAME).elf
	$(OBJCOPY) -O binary $< $@

%.o: %.c
	$(CC) $(CFLAGS) -c $< -o $@
```

#### 2. version.mk
```makefile
maj = 0
min = 1
rev = 0
```

#### 3. module_custom.h
```c
#ifndef _module_custom_H_
#define _module_custom_H_

// Number of parameters
#define NUM_PARAMS eParamNumParams

#endif
```

#### 4. params.h
```c
#ifndef _params_H_
#define _params_H_

typedef enum {
    eParamDecay,
    eParamCurve,
    eParamMix,
    eParamNumParams  // Must be last
} ParamId;

#endif
```

#### 5. params.c
```c
#include "module.h"
#include "params.h"

void fill_param_desc(void) {
    ParamDesc* pd = gModuleData->paramData;

    strcpy(pd[eParamDecay].name, "decay");
    pd[eParamDecay].type = eParamTypeFrac32;
    pd[eParamDecay].min = 0.0f;
    pd[eParamDecay].max = 1.0f;
    pd[eParamDecay].defaultVal.f = 0.5f;

    strcpy(pd[eParamCurve].name, "curve");
    pd[eParamCurve].type = eParamTypeFrac32;
    pd[eParamCurve].min = -1.0f;
    pd[eParamCurve].max = 1.0f;
    pd[eParamCurve].defaultVal.f = 0.5f;

    strcpy(pd[eParamMix].name, "mix");
    pd[eParamMix].type = e
```

</details>

### Run B (bare)

**Tokens:** prompt=157, gen=900, total=1057

**DO NOT violations:** 2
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

**Tokens:** prompt=8072, gen=800, total=8872

**DO NOT violations:** 1
- DO NOT treat `.scn` as text or JSON — it is a raw binary dump of `sceneData_t` written by `fl_fwrite(pScene, sizeof(sceneData_t), 1, fp)` and read by `fake_fread(sceneData, sizeof(sceneData_t), fp)`. — the answer treats the .scn file as text or JSON; it is a raw binary dump of sceneData_t

<details><summary>Output A (full)</summary>

```c
To create a host-side Python tool that reads an Aleph `.scn` file and extracts the required information, we need to carefully parse the binary structure according to the specifications provided. Here's a step-by-step guide on how to achieve this:

### Step 1: Define Constants and Structures

We'll start by defining constants for the byte offsets and sizes of fields in the scene file.

```python
import struct

# Constants
SCENE_NAME_LEN = 24
MODULE_NAME_LEN = 24
MODULE_VERSION_SIZE = 4
APP_VERSION_SIZE = 4

# Offsets
OFFSET_SCENE_NAME = 0
OFFSET_BEE_MAJOR_VERSION = OFFSET_SCENE_NAME + SCENE_NAME_LEN + MODULE_NAME_LEN
OFFSET_BEE_MINOR_VERSION = OFFSET_BEE_MAJOR_VERSION + 1
OFFSET_BEE_REVISION = OFFSET_BEE_MINOR_VERSION + 1
OFFSET_MODULE_NAME = OFFSET_SCENE_NAME
OFFSET_MODULE_MAJOR_VERSION = OFFSET_SCENE_NAME + SCENE_NAME_LEN + MODULE_NAME_LEN + APP_VERSION_SIZE
OFFSET_MODULE_MINOR_VERSION = OFFSET_MODULE_MAJOR_VERSION + 1
OFFSET_MODULE_REVISION = OFFSET_MODULE_MINOR_VERSION + 1

# Sizes of pickled sections
NET_INS_MAX = 256
NET_OUTS_MAX = 256
PRESET_INODES_COUNT = 256
PRESET_NAME_LEN = 16
NUM_PRESETS = 32

PICKLE_HEADER_SIZE = 56
SCENE_PICKLE_SIZE = 0x40000  # 262,144 bytes

# Offsets within the pickle data
OFFSET_NUM_OPS = PICKLE_HEADER_SIZE
```

### Step 2: Read and Parse the Scene File

Now we'll read the file and extract the required information.

```python
def parse_scene_file(file_path):
    with open(file_path, 'rb') as f:
        # Read the header (56 bytes)
        header = f.read(PICKLE_HEADER_SIZE)

        # Extract scene name
        scene_name = header[OFFSET_SCENE_NAME:OFFSET_SCENE_NAME + SCENE_NAME_LEN].decode('utf-8').rstrip('\0')

        # Extract module name
        module_name = header[OFFSET_MODULE_NAME:OFFSET_MODULE_NAME + MODULE_NAME_LEN].decode('utf-8').rstrip('\0')

        # Extract BEES version (major, minor, revision)
        bees_major_version = struct.unpack_from('<B', header, OFFSET_BEE_MAJOR_VERSION)[0]
        bees_minor_version = struct.unpack_from('<B', header, OFFSET_BEE_MINOR_VERSION)[0]
        bees_revision = struct.unpack_from('<H', header, OFFSET_BEE_REVISION)[0]

        # Extract module version (major, minor, revision)
        module_major_version = struct.unpack_from('<B', header, OFFSET_MODULE_MAJOR_VERSION)[0]
        module_minor_version = struct.unpack_from('<B', header, OFFSET_MODULE_MINOR_VERSION)[0]
        module_revision = struct.unpack_from('<H', header, OFFSET_MODULE_REVISION)[0]

        # Read the number of operators
        num_ops = struct.unpack_from('<I', f.read(4))[0]

        print(f"Scene Name: {scene_name}")
        print(f"Module Name: {module_name}")
        print(f"BEES Version: {bees_major_version}.{bees_minor_version}.{bees_revision}")
        print(f"Module Version: {module_major_version}.{module_minor_version}.{module_revision}")
        print(f"Number of Operators: {num_ops}")

        # Skip operator records (variable size, each 4 bytes for opId and variable class state)
        for _ in range(num_ops):
            op_id = struct.unpack_from('<I', f.read(4))[0]
            # We don't know the exact size of the class state, but we can skip it by using
            # the
```

</details>

### Run B (bare)

**Tokens:** prompt=114, gen=800, total=914

**DO NOT violations:** 0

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
| Total DO NOT violations | 6 | 9 |
| **Violations per 100 sentences** | **6.25** | **7.63** |
| Violations per 100 words | 0.25 | 0.32 |
| Output words | 2391 | 2832 |
| Output sentences | 96 | 118 |
| Total tokens | 62196 | 6462 |
| Prompt tokens (injected context cost) | 56696 | 990 |
| Generation tokens | 5500 | 5472 |

**Length control:** 7 of 7 prompts declared their own cap, so those arms are comparable by construction.

### Per-prompt comparison

| Prompt | Violations A | Violations B | Tokens A | Tokens B | Cap |
|--------|-------------|-------------|----------|----------|-----|
| Simple: Aleph Bees Codemap | 3 | 2 | 8599 | 641 | 500 |
| Medium: Aleph Bees Operator | 0 | 1 | 9018 | 1032 | 900 |
| Complex: Aleph Bees Event System | 2 | 1 | 8896 | 938 | 800 |
| Complex: Aleph Bees Monome Focus | 0 | 1 | 8994 | 1036 | 900 |
| Complex: Aleph Avr32 Build | 0 | 2 | 8802 | 844 | 700 |
| Complex: Aleph Bfin Module | 0 | 2 | 9015 | 1057 | 900 |
| Complex: Aleph Scene Format | 1 | 0 | 8872 | 914 | 800 |

### Verdict

**PASS** — The pattern pack reduced violations per 100 sentences from 7.63 (bare) to 6.25 (with pack), a 18% reduction. The pack measurably improves model output.

_The raw count was 6 vs 9; the with-pack arm wrote 0.84x the prose, and the per-100-sentences measure is the fair comparison because a sentence is a chance to break a rule._

**Caveat:** 7 prompt(s) is a small sample. A one-violation margin will not survive a re-run. Confirm with more prompts, and with a length cap (`--num-predict`) so the arms are comparable by construction.

### Notes

- Violations are detected by heuristic pattern matching against DO NOT rules extracted from the pack. False positives and false negatives are possible.
- Ground truth (running in the real environment for this domain) was not performed in this A/B run. The lexicon-development SKILL.md §3 requires ground-truth testing for full validation; this A/B is the first step.
- Token counts are measured from Ollama API response metadata (prompt_eval_count, eval_count).
- Pack injection adds 27474 chars (6869 tokens approx) to the prompt context.
