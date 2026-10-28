---
title: Understanding the Monome Aleph Codebase--A Granular Guide
created: 2025-12-01
updated: 2026-01-04
domain: sigils
stage: knowledge
tags:
  - code
  - norns
  - monome
  - reference
  - learning
aliases:
  - Aleph Codebase Guide
  - Monome Aleph
---
## Introduction: What This Guide Is For

This guide is designed for someone who wants to genuinely understand the Aleph codebase rather than just copy-paste their way through development. You're right that LLM assistance is most effective when you have structural understanding in place. Without it, you're essentially asking an LLM to navigate terrain neither of you can see.

The Aleph is a dual-processor system. Understanding this architecture is the first step to understanding everything else.

---

## Part 1: The Hardware Architecture

### The Two-Brain System

The Aleph contains two completely separate processors that communicate over a serial bus:

**AVR32 (Controller)**
- Atmel AVR32 A0512
- Handles: screen, encoders, switches, footswitches, USB, I2C, SD card, CV input
- Boots from internal flash memory
- Runs "applications" like BEES

**Blackfin BF533 (DSP)**
- Analog Devices Blackfin BF533
- Handles: audio I/O, DSP processing, CV output
- Runs at 500MHz with 16-bit/32-bit fixed-point arithmetic
- 64KB SRAM (fast), 64MB SDRAM (slower, for audio buffers)
- Does NOT boot itself—the AVR32 sends it a bootable image

The controller and DSP communicate via SPI (Serial Peripheral Interface), a three-wire serial protocol. When you load a "module" like Lines or Waves, the AVR32 sends the module's binary to the Blackfin. Once running, SPI carries parameter changes from the UI to the DSP.

Think of it like this: the AVR32 is the nervous system (senses, interfaces), and the Blackfin is the auditory cortex (pure signal processing).

---

## Part 2: C Programming Fundamentals You Need

Before diving into code, let's establish the C concepts that appear constantly in the Aleph.

### Data Types and Why They Matter Here

```c
// Standard C types you'll see
int        // Signed integer, usually 32-bit
unsigned   // Unsigned integer
char       // 8 bits, often used for byte data
void       // "Nothing" - functions that don't return values

// Aleph-specific types (defined in the codebase)
u8         // Unsigned 8-bit (0 to 255)
u16        // Unsigned 16-bit (0 to 65535)
u32        // Unsigned 32-bit (0 to ~4 billion)
s32        // Signed 32-bit (-2 billion to +2 billion)
fract32    // 32-bit fixed-point (the main audio type)
```

The `fract32` type is crucial. It's a 32-bit integer that *represents* a fractional number. The processor doesn't know it's fractional—it just does integer math. You, the programmer, interpret the result as a fraction.

### Fixed-Point Arithmetic: The Heart of DSP

The Blackfin is a **fixed-point** processor, not floating-point. This matters enormously.

**Floating-point** (what most computers use): Numbers like 3.14159 are stored with a mantissa and exponent, allowing huge dynamic range but requiring expensive circuitry.

**Fixed-point** (what DSP chips use): Numbers are integers with an implicit decimal point. You decide where the decimal goes.

Example: In Q1.31 format (common for audio), a 32-bit integer represents a number between -1.0 and almost +1.0:
- `0x7FFFFFFF` = +0.999999999... (maximum)
- `0x00000000` = 0.0
- `0x80000000` = -1.0

**The key insight**: When you multiply two Q1.31 numbers, the result has twice as many fractional bits. You need to shift right to get back to Q1.31. This is called "normalization" and it's where overflow bugs come from.

```c
// Pseudo-code for fixed-point multiply
fract32 a = some_value;
fract32 b = other_value;
// Direct multiply gives 64-bit result
s64 temp = (s64)a * (s64)b;
// Shift right 31 bits to normalize back to Q1.31
fract32 result = (fract32)(temp >> 31);
```

The Blackfin has built-in instructions (intrinsics) that handle this, but understanding the principle lets you debug when things go wrong.

### Pointers: Addresses in Memory

Pointers are memory addresses. In embedded systems, you use them constantly because you're directly manipulating hardware registers.

```c
int x = 42;           // x holds the value 42
int *p = &x;          // p holds the ADDRESS of x
int y = *p;           // y now equals 42 (we "dereferenced" p)
*p = 100;             // x is now 100 (we wrote through the pointer)
```

In the Aleph, you'll see patterns like:
```c
volatile u32 *register_address = (volatile u32 *)0x12340000;
*register_address = some_value;  // Write to hardware
```

The `volatile` keyword tells the compiler "this memory can change outside my code's control"—essential for hardware registers.

### Structs: Grouping Related Data

```c
typedef struct {
    fract32 amplitude;
    fract32 frequency;
    u32     phase;
} Oscillator;

Oscillator osc;
osc.amplitude = FRACT32_MAX;
osc.frequency = 440 * SCALING_FACTOR;
```

The Aleph uses structs extensively for organizing filter states, parameter descriptors, and audio buffer metadata.

### Function Pointers: Callbacks and Event Handlers

```c
// Declare a function pointer type
typedef void (*EventHandler)(s32 data);

// Use it
EventHandler my_handler = &some_function;
my_handler(42);  // Calls some_function(42)
```

The Aleph's event system uses function pointers. When an encoder turns, the system looks up which function handles encoder events and calls it.

---

## Part 3: The Codebase Directory Structure

```
aleph/
├── apps/                    # AVR32 applications
│   ├── bees/                # Main control environment
│   └── mix/                 # Simple example app
├── avr32/                   # AVR32 framework code
│   ├── src/                 # Hardware abstraction layer
│   └── conf/                # Configuration files
├── bfin_lib/                # Blackfin low-level library
│   └── src/                 # Codec, DMA, audio I/O setup
├── modules/                 # DSP modules (run on Blackfin)
│   ├── lines/               # Delay line module
│   ├── waves/               # Synthesis module
│   └── mix/                 # Simple mixer
├── dsp/                     # Shared DSP primitives
│   ├── filter_1p.c/h        # One-pole filter
│   ├── buffer.c/h           # Audio buffer operations
│   └── osc.c/h              # Oscillator implementations
├── common/                  # Shared between both processors
│   ├── param_common.h       # Parameter types and protocol
│   └── fix.h                # Fixed-point math utilities
└── libavr32/                # Submodule: lower-level AVR32 code
```

### Understanding the Split

**Code that runs on AVR32:**
- `apps/` (your application logic)
- `avr32/` (hardware abstraction)
- `libavr32/` (device drivers)

**Code that runs on Blackfin:**
- `modules/` (your DSP code)
- `bfin_lib/` (codec and DMA setup)
- `dsp/` (reusable audio primitives)

**Shared definitions (both processors need to agree):**
- `common/` (parameter protocol, math utilities)

---

## Part 4: The AVR32 Side (Controller)

### Boot Sequence

1. AVR32 boots from internal flash
2. `main()` in the application (e.g., BEES) is called
3. `app_init()` sets up hardware (screen, encoders, USB)
4. DSP module binary is loaded from SD card or embedded data
5. AVR32 sends binary to Blackfin over SPI
6. `app_launch()` starts the main event loop
7. Event handlers respond to user input

### The Event System

The AVR32 is **event-driven**. It doesn't poll in a tight loop asking "did someone press a button?" Instead:

1. Hardware interrupts fire when something happens
2. Interrupts push events onto a queue
3. Main loop pops events and calls registered handlers

```c
// From apps/mix/src/handler.c (simplified)
void assign_event_handlers(void) {
    // Associate event types with handler functions
    app_event_handlers[kEventEncoder0] = &handler_Encoder0;
    app_event_handlers[kEventSwitch0] = &handler_Switch0;
    // ... etc
}

void handler_Encoder0(s32 delta) {
    // delta is the rotation amount
    // Update a parameter, redraw screen, etc.
}
```

### Communicating with the DSP

Parameters flow from AVR32 to Blackfin through `ctl_param_change()`:

```c
// Send parameter change to DSP
void ctl_param_change(u32 param_idx, ParamValue val) {
    // Constructs an SPI message and sends it
    spi_send_param(param_idx, val);
}
```

The Blackfin receives this in `module_set_param()`.

### Screen and UI

The Aleph has a 128x64 monochrome OLED. Drawing happens through `screen.h`:

```c
screen_clear();
screen_line(x0, y0, x1, y1);
screen_string(x, y, "Text here");
screen_update();  // Actually push to display
```

BEES has sophisticated rendering; simpler apps can draw directly.

---

## Part 5: The Blackfin Side (DSP)

This is where audio happens. Every module has the same structure.

### Module File Anatomy

A module lives in `modules/<name>/` with these files:

| File | Purpose |
|------|---------|
| `<name>.c` | Main source: init, process frame, set params |
| `params.c` | Parameter descriptors (names, types, ranges) |
| `params.h` | Parameter enumeration and constants |
| `Makefile` | Build configuration |
| `<name>.lds` | Linker script (usually don't touch) |

### The Three Core Functions

Every module implements:

**`module_init(void)`**
Called once at startup. Initialize DSP objects, set default parameter values.

```c
void module_init(void) {
    // Initialize a one-pole lowpass filter
    filter_1p_lo_init(&myFilter);
    
    // Set default parameter values
    param_setup(eParam_cutoff, PARAM_DEFAULT_CUTOFF);
    param_setup(eParam_mix, PARAM_DEFAULT_MIX);
}
```

**`module_process_frame(void)`**
Called 48,000 times per second (at default sample rate). This is your audio callback.

```c
void module_process_frame(void) {
    // Read audio inputs
    fract32 in0 = in[0];
    fract32 in1 = in[1];
    
    // Do some processing
    fract32 filtered = filter_1p_lo_next(&myFilter, in0);
    
    // Write audio outputs
    out[0] = filtered;
    out[1] = in1;  // Pass through
}
```

**CRITICAL**: This function must be fast. 48kHz means you have ~20 microseconds per sample. No allocations, no slow operations, no printf.

**`module_set_param(u32 idx, ParamValue v)`**
Called when the AVR32 sends a parameter change.

```c
void module_set_param(u32 idx, ParamValue v) {
    switch(idx) {
        case eParam_cutoff:
            filter_1p_lo_set_freq(&myFilter, v);
            break;
        case eParam_mix:
            mixLevel = v;
            break;
    }
}
```

### Using DSP Classes

The `dsp/` directory contains reusable audio primitives. Here's how they work:

**One-pole filter (`dsp/filter_1p.h`):**
```c
filter_1p_lo myFilter;              // Declare state
filter_1p_lo_init(&myFilter);       // Initialize
filter_1p_lo_set_freq(&myFilter, freq);  // Set cutoff
out = filter_1p_lo_next(&myFilter, in);  // Process sample
```

**Delay buffer (`dsp/buffer.h`):**
```c
buffer_tap_24_8 myDelay;            // Declare
buffer_tap_24_8_init(&myDelay, delayData, bufferSize);  // Init
buffer_tap_24_8_write(in);          // Write sample
out = buffer_tap_24_8_read(&myDelay);  // Read delayed
```

**Oscillator (`dsp/osc.h`):**
```c
osc mySine;
osc_init(&mySine, OSC_TYPE_SINE);
osc_set_freq(&mySine, freq);
out = osc_next(&mySine);
```

### Memory Regions

The Blackfin has two memory areas:

**L1 SRAM (64KB)**: Fast, precious. Local variables and hot data go here automatically.

**SDRAM (64MB)**: Slow, plentiful. Use for audio buffers.

To put data in SDRAM, declare it in the `_Data` struct:

```c
typedef struct _Data {
    fract32 delayLine[DELAY_SIZE];  // Allocated in SDRAM
} Data;

Data *data;  // Pointer to SDRAM region

// In module_init()
data = (Data *)SDRAM_ADDRESS;
```

### Blackfin Intrinsics

The Blackfin compiler provides built-in functions for DSP operations:

```c
// Multiply with automatic saturation
fract32 mult_fr1x32x32(fract32 a, fract32 b);

// Add with saturation (prevents overflow wrapping)
fract32 add_fr1x32(fract32 a, fract32 b);

// Negate
fract32 negate_fr1x32(fract32 a);

// Absolute value
fract32 abs_fr1x32(fract32 a);
```

Using intrinsics instead of raw operators gives you proper fixed-point semantics and saturation.

---

## Part 6: The Parameter System

Parameters are how the UI controls audio. Both processors need to agree on what parameters exist.

### Parameter Definition (DSP side)

In `params.h`:
```c
typedef enum {
    eParam_freq,
    eParam_resonance,
    eParam_mix,
    eParam_numParams  // Always last
} ParamIndex;
```

In `params.c`:
```c
void fill_param_desc(ParamDesc *desc) {
    // Parameter 0: freq
    strcpy(desc[eParam_freq].label, "freq");
    desc[eParam_freq].type = eParamTypeFreq;
    desc[eParam_freq].min = 0;
    desc[eParam_freq].max = FREQ_MAX;
    desc[eParam_freq].radix = 16;  // Display precision
    
    // Parameter 1: resonance
    strcpy(desc[eParam_resonance].label, "res");
    desc[eParam_resonance].type = eParamTypeAmp;
    // ... etc
}
```

### Parameter Types

| Type | Meaning | Typical Use |
|------|---------|-------------|
| `eParamTypeFix` | Raw fixed-point value | General purpose |
| `eParamTypeAmp` | Amplitude (dB scale) | Volume controls |
| `eParamTypeFreq` | Frequency (pitch scale) | Oscillator freq |
| `eParamTypeNote` | MIDI note number | Pitch inputs |
| `eParamTypeBool` | On/off toggle | Switches |
| `eParamTypeIntegrator` | Slew-limited value | Smooth controls |

The AVR32 uses these types to:
1. Scale encoder movement appropriately
2. Display values meaningfully on screen
3. Store/recall presets correctly

### The SPI Message Flow

1. User turns encoder
2. AVR32 handler calculates new parameter value
3. AVR32 calls `spi_send_param(idx, val)`
4. Blackfin ISR receives bytes
5. Blackfin main loop calls `module_set_param(idx, val)`
6. Your code reacts to the change

This happens between audio frames, not during, so parameter changes are "sample-accurate" within one frame.

---

## Part 7: BEES Deep Dive

BEES is the standard Aleph application. It's a modular control environment that turns the Aleph into a visual programming system.

### Core Concepts

**Operators (Ops)**: Processing blocks with inputs and outputs
**Network**: Connections between ops  
**Scene**: A complete configuration (ops + network + parameters)
**Play Mode**: Performance interface where hardware controls are active

### Operator Structure

Every op inherits from a common structure:

```c
typedef struct {
    OpDescriptor *desc;    // Type info, name, input/output counts
    OpInputDesc *in;       // Input descriptors
    OpOutputDesc *out;     // Output descriptors
    void (*handler)(Op *op, OpInput idx, io_t val);  // Input handler
} Op;
```

When an op receives input:
1. `handler` is called with the input index and value
2. Op processes the data
3. Op sends to outputs via `net_activate()`

### Creating a New Operator

Look at `apps/bees/src/ops/` for examples. An op needs:

1. **Header file** (`op_myop.h`): Type definition, extern declaration
2. **Source file** (`op_myop.c`): Handler, init, serialization
3. **Registration** in `op.c`: Add to op type enum and descriptor array

```c
// op_myop.c (simplified)
static void op_myop_handler(Op *op, OpInput idx, io_t val) {
    op_myop *myop = (op_myop *)op;
    switch(idx) {
        case 0:  // First input
            myop->value = val;
            net_activate(myop->outs[0], myop->value * 2);
            break;
    }
}

void op_myop_init(void *mem) {
    op_myop *myop = (op_myop *)mem;
    myop->super.handler = &op_myop_handler;
    // ... set up inputs, outputs
}
```

### The Network

BEES stores connections as a sparse graph. When output X is activated:
1. Look up what input(s) X connects to
2. For each connected input, call the receiving op's handler
3. This may cascade—one event can trigger many ops

---

## Part 8: Building the Code

### AVR32 Toolchain

Get the 32-bit Atmel AVR32 toolchain (even on 64-bit hosts):
```bash
# Linux
wget <atmel toolchain>
tar xzf avr32-gnu-toolchain...
export PATH=$PATH:/path/to/avr32-gnu-toolchain/bin
```

### Blackfin Toolchain

```bash
# Get bfin-elf-gcc toolchain
tar xjf blackfin-toolchain-elf-gcc-4.3-...
export PATH=$PATH:/opt/uClinux/bfin-elf/bin
```

### Building a Module

```bash
cd aleph/modules/lines
make clean
make deploy  # Creates .ldr (binary) and .dsc (descriptors)
```

### Building BEES

```bash
cd aleph/apps/bees
make clean
make        # Creates .hex file for flashing
```

### Docker Alternative (macOS)

```bash
docker run --rm -ti -v ~/aleph:/projects/aleph pf0camino/cross-bfin-elf /bin/bash
cd /projects/aleph/modules/lines
make
```

---

## Part 9: Debugging Strategies

### Serial Debug Output

The AVR32 has serial output. Connect via USB and use minicom:
```bash
minicom -s  # Configure: /dev/ttyACM0, 115200 baud
```

Debug prints appear from `print_dbg()` calls in the code.

### Incremental Development

1. Start with existing module (e.g., `mix`)
2. Make ONE small change
3. Build, flash, test
4. Repeat

Resist the urge to write large chunks. Embedded debugging is slow—minimize iteration time.

### Common Failure Modes

**No audio output:**
- Check `module_process_frame` actually writes to `out[]`
- Verify module loads (check serial output)
- Check physical connections

**Crashes on boot:**
- Often uninitialized pointer in `module_init`
- Memory access outside bounds
- Division by zero during init

**Distorted audio:**
- Overflow in fixed-point math
- Use saturating intrinsics (`mult_fr1x32x32`)
- Check scaling in parameter handling

**Parameter changes don't work:**
- Verify `eParam_` enum matches order in `params.c`
- Check `module_set_param` switch statement covers the param
- Verify SPI communication (serial debug)

---

## Part 10: A Learning Path

### Phase 1: Read and Annotate (1-2 weeks)
1. Clone the repository
2. Set up your editor with C support
3. Read through `modules/mix/` completely
4. Add comments explaining every line to yourself
5. Map the flow: init → process_frame → set_param

### Phase 2: Modify Existing (1-2 weeks)
1. Add a parameter to `mix` (e.g., pan control)
2. Build, flash, test
3. Debug what breaks
4. Add a simple DSP operation (e.g., soft clip)

### Phase 3: Create New (2-4 weeks)
1. Copy `mix` as starting template
2. Implement one DSP class from scratch (e.g., a biquad filter)
3. Build a module that uses it
4. Debug, iterate, learn

### Phase 4: Contribute (ongoing)
1. Pick an issue from the GitHub tracker
2. Understand the relevant subsystem
3. Implement, test, document
4. Submit PR with clear explanation

---

## Part 11: Essential References

### Aleph-Specific
- [monome.org/docs/aleph](https://monome.org/docs/aleph/) - Official docs
- [GitHub: monome/aleph](https://github.com/monome/aleph) - Source code
- [lines.community](https://llllllll.co) - Community forum, search for "aleph"

### C Programming for Embedded
- "The C Programming Language" (K&R) - The canonical reference
- "Making Embedded Systems" (Elecia White) - Practical embedded patterns

### Fixed-Point DSP
- [Fixed-Point Arithmetic: An Introduction](http://www.digitalsignallabs.com/fp.pdf) - Comprehensive
- DSPGUIDE.com Chapter 28 - Fixed vs. Floating Point comparison

### Blackfin-Specific
- [Blackfin Processor Programming Reference](https://www.analog.com/media/en/dsp-documentation/processor-manuals/Blackfin_pgr_rev2.2.pdf)
- [Blackfin Built-in Functions](http://blackfin.uclinux.org/doku.php?id=toolchain:built-in_functions)

---

## Conclusion: Building Understanding Before Building Code

The Aleph codebase rewards deep understanding. You're not just learning C—you're learning:
- Dual-processor embedded architecture
- Fixed-point DSP fundamentals
- Event-driven real-time systems
- Hardware/software interface design

With this foundation, LLM assistance becomes genuinely useful. You can ask "why does this filter implementation have that shift?" and evaluate the answer. You can describe what you want to build and understand whether the suggested approach makes architectural sense.

The path from beginner to contributor is longer than "ask an LLM to write code," but it leads somewhere more interesting: actual capability.

---

*Guide created for the aleph development community. Pull requests welcome.*

---

## Related

- [[Bees Development]] — the project building on this understanding
- [[Development Knowledge]] — broader norns/monome patterns
- [[Live Performance Rig]] — the Aleph lives here

*Domain: [[00_Sigils Hub]]*
