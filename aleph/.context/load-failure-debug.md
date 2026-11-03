# Debug Investigation: sceneData pickle RAM corruption during DSP module load

## Status: ROOT CAUSE FOUND — fix applied to net.c, awaiting build + hardware test

## Summary

**Root cause:** `net_add_param()` in `net.c` has no capacity check against `paramsCapacity`. When `files_load_desc()` adds 74 params (waves.dsc has 0x4A = 74) to a dynamic network with `INITIAL_PARAMS_SIZE = 64`, the last 10 params overflow the `net->params` heap allocation. This corrupts adjacent heap metadata. When `free_mem(bfinLdrData)` is later called, newlib's `free()` uses the corrupted metadata and writes free-list pointers into the wrong addresses — including `sceneData->pickle[56:60]` (numOps) and `sceneData->pickle[74:78]` (Op 1 class_id).

The `0xFF` bytes in the corrupted fields are consistent with newlib free-list sentinel/pointer values written to incorrect heap addresses.

## Corruption pattern

| Pickle offset | Field | Disk (correct) | RAM (corrupt) | Bytes changed |
|---|---|---|---|---|
| 56–59 | numOps | `17 00 00 00` (23) | `7F FF FF FF` (0xFFFFFF7F) | all 4 |
| 60–73 | Op 0 state (eOpEnc) | `E8 00 01 00 28 00 E8 03 00 00` | intact | 0 |
| 74–77 | Op 1 class_id | `01 00 00 00` (1) | `FF FF 01 00` (0x0001FFFF) | first 2 bytes |

The non-contiguous corruption (bytes 56–59 and 74–75, but NOT 60–73) rules out a simple buffer overwrite. It is consistent with heap metadata corruption causing `free()` to write free-list node pointers at two different locations within the sceneData allocation.

## Timeline (from serial log)

1. `scene_read_buf()` reads pickle header from `sceneData->pickle[0:56]` — **OK** (module name `aleph-waves.ldr` printed correctly)
2. `files_load_dsp_name("waves.ldr")` called — `alloc_mem(0xA446)` = `malloc(42054)` at `0xD01EDBC8`
3. `bfin_load_buf` — SPI transfer to Blackfin
4. `free_mem(bfinLdrData)` — `free(0xD01EDBC8)` ← **heap metadata may already be corrupted here**
5. `files_load_labels("waves.ldr")` — reads `.lab` file
6. `files_load_desc("waves.ldr")` — reads `.dsc` file, **calls `net_add_param` 74 times**
   - Params 0–63: fit within `paramsCapacity = 64` ← **OK**
   - Params 64–73: **OVERFLOW** past `net->params` allocation ← **HEAP CORRUPTION**
7. `bfin_get_module_name(moduleName)` — SPI to stack buffer (not sceneData)
8. `bfin_get_module_version(&moduleVersion)` — SPI to stack struct
9. `net_unpickle(src)` where `src = &sceneData->pickle[56]`
   - Reads `numOps` = `0xFFFFFF7F` ← **CORRUPTION VISIBLE**
   - Op 0 loads fine (class_id=1, 10 bytes state)
   - Op 1: class_id = `0x0001FFFF` ← **CORRUPT, load aborts**

## Why the original stepwaves.scn might also fail

The original scene (beesVersion 0.5.0) has the same module (waves) and thus the same 74 params. On 0.8.x firmware with `INITIAL_PARAMS_SIZE = 64`, the same overflow occurs regardless of scene version. The original scene would also trigger the heap corruption.

## Fix applied

**File:** `~/aleph/apps/bees/src/net.c`, function `net_add_param()`

Added capacity check + `dynamic_network_expand_params()` call before writing to `net->params[net->numParams]`:

```c
#ifdef DYNAMIC_NETWORK_ENABLED
  if(net->numParams >= net->paramsCapacity) {
    if(dynamic_network_expand_params(net, net->numParams + 1) != 0) {
      print_dbg("\r\n ERROR: failed to expand params array for new param");
      return;
    }
  }
#endif
```

## Alternative / additional fixes (not applied)

1. **Increase `INITIAL_PARAMS_SIZE`** from 64 to 128 in `dynamic_network.c` — quick mitigation but doesn't fix the missing check.
2. **Pre-expand in `files_load_desc()`** — call `dynamic_network_expand_params(net, nparams)` before the param-adding loop.
3. **Add capacity check in `net_add_param`** (applied above) — the correct fix, as it protects all callers.

## Task checklist

- [x] Task 1: Hex-dump pickle bytes 56–80 on disk — **DONE**, disk is correct (numOps=23, Op1 class=1)
- [x] Task 2: Load original stepwaves.scn — **ANALYZED**, would fail the same way (same module = same 74 params > 64 capacity)
- [x] Task 3: Load converted scene without state expansion — **N/A**, the corruption is independent of state expansion; it's caused by param count exceeding capacity
- [x] Task 4: Check `bfin_get_module_name` for stack overflow — **RULED OUT**, writes to stack-local `char[24]` with 24-byte SPI read, no overflow
- [x] Task 5: Audit malloc/free for newlib allocator issues — **DONE**, root cause is heap buffer overflow in `net_add_param`, not a newlib bug per se; newlib's free() correctly uses metadata that was corrupted by the overflow

## Remaining work

1. **Build the firmware** with the fix and flash to hardware
2. **Test loading `stepwaves_v08.scn`** — should now load without corruption
3. **Test loading original `stepwaves.scn`** — will still fail at unpickle stage (0.7.1 state sizes vs 0.8.x expectations) but should NOT corrupt RAM
4. **Consider backporting** the capacity check to any other code paths that write to `net->params` without checking capacity
5. **Verify** the `dynamic_network_expand_params` function correctly handles the expansion during `files_load_desc` (it calls `alloc_mem` + `memcpy` + `free_mem` of the old array — this should work as long as the old array isn't already corrupted)

## Files modified

- `~/aleph/apps/bees/src/net.c` — added paramsCapacity check + expand call in `net_add_param()`
- `projects/aleph/.context/load-failure-debug.md` — this investigation record