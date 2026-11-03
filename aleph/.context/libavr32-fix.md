# libavr32 Submodule Pin Fix

- **Repo:** `~/aleph-repo`
- **Branch:** `cdc-grid-on-0.8.1`
- **Date:** 2026-08-02
- **Build host:** Brett-Mac-Studio / Docker `aleph-builder` (linux/amd64)

## Mismatch

`avr32/src/main.c` on `cdc-grid-on-0.8.1` registers handlers using:

- `kEventSerialConnect`
- `kEventSerialDisconnect`

The libavr32 submodule was pinned at `f46438086e63a132b9ca9307718950dac109b64e`, whose `src/events.h` defined:

- `kEventCdcConnect`
- `kEventCdcDisconnect`

This caused the build to fail because the event enum names did not match.

## Resolution

Re-pinned libavr32 to `162b653c1462ec50e7132ad59f18d39c40bfa2a2`.

That commit renames the CDC connect/disconnect events to the `kEventSerial*` variants that `main.c` expects:

```text
- kEventCdcConnect,
- kEventCdcDisconnect,
+ kEventSerialConnect,
+ kEventSerialDisconnect,
```

The `cdc-grid-on-0.8.1` branch itself (`f2a3eea2 Port CDC grid support to 0.8.1`) was already using the `kEventSerial*` names in `avr32/src/main.c`, so the right fix was to align the submodule rather than edit `main.c`.

## Committed change

```text
commit da6b2542
Author: brettgershon
Date:   Sun Aug 2 21:18 EDT 2026

    Re-pin libavr32 to match event names in main.c

    The aleph avr32/src/main.c on cdc-grid-on-0.8.1 expects
    kEventSerialConnect / kEventSerialDisconnect. The previous pin
    (f464380) still used kEventCdcConnect / kEventCdcDisconnect.
    Re-pin to 162b653 which renames those events to the serial variants.
```

## Build result

Docker build succeeded with exit code 0.

- **Firmware:** `apps/bees/aleph-bees.hex`
- **Size:** 485,347 bytes
- **SHA-256:** `c357f9faafa0a626bf0b2e82876846beb7b40e6bd9bb3af714fb3e56b9e0ee58`

Only warnings remain (unused variables/functions); no errors.
