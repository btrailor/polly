# Pickle Extraction Process Log

This document records every step used to determine the 0.7.1 operator pickle state sizes and to compare them with the current `develop` branch.

## 1. Locating the 0.7.1 source

Repository path: `/Users/brettgershon/aleph`

Commands executed:

```bash
git branch -a | grep -i "0.7\|bees-0.7"
git tag | grep -i "0.7"
git log --all --oneline | grep -i "0.7.1" | head -10
git rev-parse bees-0.7.1^{}
```

Results:

- Branches matching `0.7`/`bees-0.7`: none (grep exited 1).
- Tags: `bees-0.7.0`, `bees-0.7.1`.
- Tag `bees-0.7.1` resolves to commit `656636c788a99ce41d18dd7a4a7c06c5a52cb071` with message `Merge branch 'dev'`.
- `develop` HEAD at time of analysis: `e914a0c8f70553bc69d86ced312c127738ad04ed`.

The 0.7.1 operator sources were read with `git show bees-0.7.1:apps/bees/src/ops/<file>.c`. The develop versions were read from the checked-out working tree at `/Users/brettgershon/aleph/apps/bees/src/ops/<file>.c`.

## 2. Pickle helper definitions

In `apps/bees/src/pickle.c` (identical in 0.7.1 and develop):

```c
u8* pickle_32(const u32 src, u8* dst) {
  *dst = src & 0xff;
  *(++dst) = (src & 0xff00) >> 8;
  *(++dst) = (src & 0xff0000) >> 16;
  *(++dst) = (src & 0xff000000) >> 24;
  return (++dst);
}

u8* pickle_16(const u16 src, u8* dst) {
  *dst = src & 0xff;
  *(++dst) = (src & 0xff00) >> 8;
  return (++dst);
}
```

In `apps/bees/src/op_math.h`:

```c
typedef s16 io_t;
#define pickle_io(src, dst) pickle_16((u16)src, dst);
#define unpickle_io(src, dst) unpickle_16(src, (u16*)dst);
```

**Conclusion:** every `pickle_io()` call writes exactly **2 bytes**; every `pickle_32()` call writes exactly **4 bytes**.

## 3. Operator-by-operator analysis

For each operator the `pickle()` function body was extracted and every serialization call was counted. The table below shows the calls found and the resulting byte count. Where a function body is empty or the operator has no `.pickle` assignment, the size is **0**.

### ID 0 — eOpSwitch (`op_sw.c`)

**0.7.1 size:** 6 bytes

**0.7.1 how:** pickle_io×3 (2 bytes each)

```c
// store state variables
  dst = pickle_io(sw->state, dst);
  dst = pickle_io(sw->mul, dst);
  dst = pickle_io(sw->tog, dst);
  return dst;
```

**develop size:** 6 bytes

**develop how:** pickle_io×3 (2 bytes each)

```c
// store state variables
  dst = pickle_io(sw->state, dst);
  dst = pickle_io(sw->mul, dst);
  dst = pickle_io(sw->tog, dst);
  return dst;
```

### ID 1 — eOpEnc (`op_enc.c`)

**0.7.1 size:** 10 bytes

**0.7.1 how:** pickle_io×5 (2 bytes each)

```c
/// if we want to maintain 0.5.x scene compatibility...
  io_t dummy = 0;
  dst = pickle_io(enc->val, dst);
  dst = pickle_io(enc->step, dst);
  dst = pickle_io(enc->min, dst);
  dst = pickle_io(enc->max, dst);
  dst = pickle_io(dummy, dst);
  return dst;
```

**develop size:** 10 bytes

**develop how:** pickle_io×5 (2 bytes each)

```c
/// if we want to maintain 0.5.x scene compatibility...
  io_t dummy = 0;
  dst = pickle_io(enc->val, dst);
  dst = pickle_io(enc->step, dst);
  dst = pickle_io(enc->min, dst);
  dst = pickle_io(enc->max, dst);
  dst = pickle_io(dummy, dst);
  return dst;
```

### ID 2 — eOpAdd (`op_add.c`)

**0.7.1 size:** 6 bytes

**0.7.1 how:** pickle_io×3 (2 bytes each)

```c
dst = pickle_io(op->a, dst);
  dst = pickle_io(op->b, dst);
  dst = pickle_io(op->btrig, dst);
  return dst;
```

**develop size:** 6 bytes

**develop how:** pickle_io×3 (2 bytes each)

```c
dst = pickle_io(op->a, dst);
  dst = pickle_io(op->b, dst);
  dst = pickle_io(op->btrig, dst);
  return dst;
```

### ID 3 — eOpMul (`op_mul.c`)

**0.7.1 size:** 6 bytes

**0.7.1 how:** pickle_io×3 (2 bytes each)

```c
dst = pickle_io(op->a, dst);
  dst = pickle_io(op->b, dst);
  dst = pickle_io(op->btrig, dst);
  return dst;
```

**develop size:** 6 bytes

**develop how:** pickle_io×3 (2 bytes each)

```c
dst = pickle_io(op->a, dst);
  dst = pickle_io(op->b, dst);
  dst = pickle_io(op->btrig, dst);
  return dst;
```

### ID 4 — eOpGate (`op_gate.c`)

**0.7.1 size:** 0 bytes

**0.7.1 how:** no state written (empty pickle)

_No `pickle()` function exists in 0.7.1; `op->super.pickle` is never set, so the operator is skipped during serialization._

**develop size:** 6 bytes

**develop how:** pickle_io×3 (2 bytes each)

```c
dst = pickle_io(op->val, dst);
  dst = pickle_io(op->gate, dst);
  dst = pickle_io(op->store, dst);
  return dst;
```

### ID 5 — eOpMonomeGridRaw (`op_monome_grid_raw.c`)

**0.7.1 size:** 6 bytes

**0.7.1 how:** pickle_io×3 (2 bytes each)

```c
dst = pickle_io(mgrid->focus, dst);
  dst = pickle_io(mgrid->tog, dst);
  dst = pickle_io(mgrid->mono, dst);
  return dst;
```

**develop size:** variable bytes

**develop how:** pickle_io×3 (2 bytes each) + for loop×1 (variable)

```c
dst = pickle_io(mgrid->focus, dst);
  dst = pickle_io(mgrid->x, dst);
  dst = pickle_io(mgrid->y, dst);
  int i;
  for (i=0; i < MONOME_MAX_LED_BYTES; i++) {
    *dst = mgrid->monome.opLedBuffer[i];
    dst++;
  }
  return dst;
```

**Variable-size detail:** develop: 3 pickle_io (focus/x/y) + 256 LED bytes = 6 + 256 = 262 bytes (MONOME_MAX_LED_BYTES=256)

### ID 6 — eOpMidiNote (`op_midi_note.c`)

**0.7.1 size:** 2 bytes

**0.7.1 how:** pickle_io×1 (2 bytes each)

```c
dst = pickle_io(mnote->chanIo, dst);
  return dst;
```

**develop size:** 2 bytes

**develop how:** pickle_io×1 (2 bytes each)

```c
dst = pickle_io(mnote->chanIo, dst);
  return dst;
```

### ID 7 — eOpAdc (`op_adc.c`)

**0.7.1 size:** 6 bytes

**0.7.1 how:** pickle_io×3 (2 bytes each)

```c
dst = pickle_io(adc->enable, dst);
  dst = pickle_io(adc->period, dst);
  dst = pickle_io(adc->mode, dst);
  return dst;
```

**develop size:** 6 bytes

**develop how:** pickle_io×3 (2 bytes each)

```c
dst = pickle_io(adc->enable, dst);
  dst = pickle_io(adc->period, dst);
  dst = pickle_io(adc->mode, dst);
  return dst;
```

### ID 8 — eOpMetro (`op_metro.c`)

**0.7.1 size:** 6 bytes

**0.7.1 how:** pickle_io×3 (2 bytes each)

```c
dst = pickle_io(metro->enable, dst);
  dst = pickle_io(metro->period, dst);
  dst = pickle_io(metro->value, dst);
  return dst;
```

**develop size:** 6 bytes

**develop how:** pickle_io×3 (2 bytes each)

```c
dst = pickle_io(metro->enable, dst);
  dst = pickle_io(metro->period, dst);
  dst = pickle_io(metro->value, dst);
  return dst;
```

### ID 9 — eOpPreset (`op_preset.c`)

**0.7.1 size:** 0 bytes

**0.7.1 how:** no state written (empty pickle)

```c
//... nothing to do
  return dst;
```

**develop size:** 0 bytes

**develop how:** no state written (empty pickle)

```c
//... nothing to do
  return dst;
```

### ID 10 — eOpTog (`op_tog.c`)

**0.7.1 size:** 4 bytes

**0.7.1 how:** pickle_io×2 (2 bytes each)

```c
// store state variables
  dst = pickle_io(tog->state, dst);
  dst = pickle_io(tog->mul, dst);
  return dst;
```

**develop size:** 4 bytes

**develop how:** pickle_io×2 (2 bytes each)

```c
// store state variables
  dst = pickle_io(tog->state, dst);
  dst = pickle_io(tog->mul, dst);
  return dst;
```

### ID 11 — eOpAccum (`op_accum.c`)

**0.7.1 size:** 8 bytes

**0.7.1 how:** pickle_io×4 (2 bytes each)

```c
// store state variables
  dst = pickle_io(accum->val, dst);
  dst = pickle_io(accum->min, dst);
  dst = pickle_io(accum->max, dst);
  dst = pickle_io(accum->wrap, dst);
  return dst;
```

**develop size:** 8 bytes

**develop how:** pickle_io×4 (2 bytes each)

```c
// store state variables
  dst = pickle_io(accum->val, dst);
  dst = pickle_io(accum->min, dst);
  dst = pickle_io(accum->max, dst);
  dst = pickle_io(accum->wrap, dst);
  return dst;
```

### ID 12 — eOpSplit (`op_split.c`)

**0.7.1 size:** 0 bytes

**0.7.1 how:** no state written (empty pickle)

```c
// no state
  return dst;
```

**develop size:** 0 bytes

**develop how:** no state written (empty pickle)

```c
// no state
  return dst;
```

### ID 13 — eOpDiv (`op_div.c`)

**0.7.1 size:** 6 bytes

**0.7.1 how:** pickle_io×3 (2 bytes each)

```c
dst = pickle_io(op->a, dst);
  dst = pickle_io(op->b, dst);
  dst = pickle_io(op->btrig, dst);
  return dst;
```

**develop size:** 6 bytes

**develop how:** pickle_io×3 (2 bytes each)

```c
dst = pickle_io(op->a, dst);
  dst = pickle_io(op->b, dst);
  dst = pickle_io(op->btrig, dst);
  return dst;
```

### ID 14 — eOpSub (`op_sub.c`)

**0.7.1 size:** 6 bytes

**0.7.1 how:** pickle_io×3 (2 bytes each)

```c
dst = pickle_io(op->a, dst);
  dst = pickle_io(op->b, dst);
  dst = pickle_io(op->btrig, dst);
  return dst;
```

**develop size:** 6 bytes

**develop how:** pickle_io×3 (2 bytes each)

```c
dst = pickle_io(op->a, dst);
  dst = pickle_io(op->b, dst);
  dst = pickle_io(op->btrig, dst);
  return dst;
```

### ID 15 — eOpTimer (`op_timer.c`)

**0.7.1 size:** 0 bytes

**0.7.1 how:** no state written (empty pickle)

```c
// no state
  return dst;
```

**develop size:** 0 bytes

**develop how:** no state written (empty pickle)

```c
// no state
  return dst;
```

### ID 16 — eOpRandom (`op_random.c`)

**0.7.1 size:** 6 bytes

**0.7.1 how:** pickle_io×3 (2 bytes each)

```c
dst = pickle_io(op->min, dst);
  dst = pickle_io(op->max, dst);
  dst = pickle_io(op->trig, dst);
  return dst;
```

**develop size:** 8 bytes

**develop how:** pickle_io×4 (2 bytes each)

```c
dst = pickle_io(op->min, dst);
  dst = pickle_io(op->max, dst);
  dst = pickle_io(op->trig, dst);
  dst = pickle_io(op->seed, dst);
  return dst;
```

### ID 17 — eOpList8 (`op_list8.c`)

**0.7.1 size:** 18 bytes

**0.7.1 how:** pickle_io×9 (2 bytes each)

```c
dst = pickle_io(op->index, dst);
  dst = pickle_io(op->i0, dst);
  dst = pickle_io(op->i1, dst);
  dst = pickle_io(op->i2, dst);
  dst = pickle_io(op->i3, dst);
  dst = pickle_io(op->i4, dst);
  dst = pickle_io(op->i5, dst);
  dst = pickle_io(op->i6, dst);
  dst = pickle_io(op->i7, dst);

  return dst;
```

**develop size:** 18 bytes

**develop how:** pickle_io×9 (2 bytes each)

```c
dst = pickle_io(op->index, dst);
  dst = pickle_io(op->i0, dst);
  dst = pickle_io(op->i1, dst);
  dst = pickle_io(op->i2, dst);
  dst = pickle_io(op->i3, dst);
  dst = pickle_io(op->i4, dst);
  dst = pickle_io(op->i5, dst);
  dst = pickle_io(op->i6, dst);
  dst = pickle_io(op->i7, dst);

  return dst;
```

### ID 18 — eOpThresh (`op_thresh.c`)

**0.7.1 size:** 4 bytes

**0.7.1 how:** pickle_io×2 (2 bytes each)

```c
// store state variables
  dst = pickle_io(thresh->state, dst);
  dst = pickle_io(thresh->lim, dst);
  return dst;
```

**develop size:** 4 bytes

**develop how:** pickle_io×2 (2 bytes each)

```c
// store state variables
  dst = pickle_io(thresh->state, dst);
  dst = pickle_io(thresh->lim, dst);
  return dst;
```

### ID 19 — eOpMod (`op_mod.c`)

**0.7.1 size:** 6 bytes

**0.7.1 how:** pickle_io×3 (2 bytes each)

```c
dst = pickle_io(op->a, dst);
  dst = pickle_io(op->b, dst);
  dst = pickle_io(op->btrig, dst);
  return dst;
```

**develop size:** 6 bytes

**develop how:** pickle_io×3 (2 bytes each)

```c
dst = pickle_io(op->a, dst);
  dst = pickle_io(op->b, dst);
  dst = pickle_io(op->btrig, dst);
  return dst;
```

### ID 20 — eOpBits (`op_bits.c`)

**0.7.1 size:** 18 bytes

**0.7.1 how:** pickle_io×9 (2 bytes each)

```c
dst = pickle_io(op->index, dst);
  dst = pickle_io(op->i0, dst);
  dst = pickle_io(op->i1, dst);
  dst = pickle_io(op->i2, dst);
  dst = pickle_io(op->i3, dst);
  dst = pickle_io(op->i4, dst);
  dst = pickle_io(op->i5, dst);
  dst = pickle_io(op->i6, dst);
  dst = pickle_io(op->i7, dst);

  return dst;
```

**develop size:** 18 bytes

**develop how:** pickle_io×9 (2 bytes each)

```c
dst = pickle_io(op->index, dst);
  dst = pickle_io(op->i0, dst);
  dst = pickle_io(op->i1, dst);
  dst = pickle_io(op->i2, dst);
  dst = pickle_io(op->i3, dst);
  dst = pickle_io(op->i4, dst);
  dst = pickle_io(op->i5, dst);
  dst = pickle_io(op->i6, dst);
  dst = pickle_io(op->i7, dst);

  return dst;
```

### ID 21 — eOpIs (`op_is.c`)

**0.7.1 size:** 8 bytes

**0.7.1 how:** pickle_io×4 (2 bytes each)

```c
dst = pickle_io(op->a, dst);
  dst = pickle_io(op->b, dst);
  dst = pickle_io(op->btrig, dst);
  dst = pickle_io(op->edge, dst);
  return dst;
```

**develop size:** 8 bytes

**develop how:** pickle_io×4 (2 bytes each)

```c
dst = pickle_io(op->a, dst);
  dst = pickle_io(op->b, dst);
  dst = pickle_io(op->btrig, dst);
  dst = pickle_io(op->edge, dst);
  return dst;
```

### ID 22 — eOpLogic (`op_logic.c`)

**0.7.1 size:** 10 bytes

**0.7.1 how:** pickle_io×5 (2 bytes each)

```c
dst = pickle_io(op->a, dst);
  dst = pickle_io(op->b, dst);
  dst = pickle_io(op->btrig, dst);
  dst = pickle_io(op->edge, dst);
  dst = pickle_io(op->invert, dst);
  return dst;
```

**develop size:** 10 bytes

**develop how:** pickle_io×5 (2 bytes each)

```c
dst = pickle_io(op->a, dst);
  dst = pickle_io(op->b, dst);
  dst = pickle_io(op->btrig, dst);
  dst = pickle_io(op->edge, dst);
  dst = pickle_io(op->invert, dst);
  return dst;
```

### ID 23 — eOpList2 (`op_list2.c`)

**0.7.1 size:** 6 bytes

**0.7.1 how:** pickle_io×3 (2 bytes each)

```c
dst = pickle_io(op->index, dst);
  dst = pickle_io(op->i0, dst);
  dst = pickle_io(op->i1, dst);

  return dst;
```

**develop size:** 6 bytes

**develop how:** pickle_io×3 (2 bytes each)

```c
dst = pickle_io(op->index, dst);
  dst = pickle_io(op->i0, dst);
  dst = pickle_io(op->i1, dst);

  return dst;
```

### ID 24 — eOpLife (`op_life.c`)

**0.7.1 size:** 12 bytes

**0.7.1 how:** pickle_io×6 (2 bytes each)

```c
dst = pickle_io(op->xsize, dst);
  dst = pickle_io(op->ysize, dst);
  dst = pickle_io(op->x, dst);
  dst = pickle_io(op->y, dst);
  dst = pickle_io(op->rules, dst);
  dst = pickle_io(op->focus, dst);
  return dst;
```

**develop size:** 12 bytes

**develop how:** pickle_io×6 (2 bytes each)

```c
dst = pickle_io(op->xsize, dst);
  dst = pickle_io(op->ysize, dst);
  dst = pickle_io(op->x, dst);
  dst = pickle_io(op->y, dst);
  dst = pickle_io(op->rules, dst);
  dst = pickle_io(op->focus, dst);
  return dst;
```

### ID 25 — eOpHistory (`op_history.c`)

**0.7.1 size:** 2 bytes

**0.7.1 how:** pickle_io×1 (2 bytes each)

```c
dst = pickle_io(op->in, dst);
  return dst;
```

**develop size:** 2 bytes

**develop how:** pickle_io×1 (2 bytes each)

```c
dst = pickle_io(op->in, dst);
  return dst;
```

### ID 26 — eOpBignum (`op_bignum.c`)

**0.7.1 size:** 10 bytes

**0.7.1 how:** pickle_io×5 (2 bytes each)

```c
// store val variables
  dst = pickle_io(bignum->enable, dst);
  dst = pickle_io(bignum->period, dst);
  dst = pickle_io(bignum->val, dst);
  dst = pickle_io(bignum->x, dst);
  dst = pickle_io(bignum->y, dst);
  return dst;
```

**develop size:** 10 bytes

**develop how:** pickle_io×5 (2 bytes each)

```c
// store val variables
  dst = pickle_io(bignum->enable, dst);
  dst = pickle_io(bignum->period, dst);
  dst = pickle_io(bignum->val, dst);
  dst = pickle_io(bignum->x, dst);
  dst = pickle_io(bignum->y, dst);
  return dst;
```

### ID 27 — eOpScreen (`op_screen.c`)

**0.7.1 size:** 12 bytes

**0.7.1 how:** pickle_io×6 (2 bytes each)

```c
// store val variables
  dst = pickle_io(screen->enable, dst);
  dst = pickle_io(screen->period, dst);
  dst = pickle_io(screen->val, dst);
  dst = pickle_io(screen->fill, dst);
  dst = pickle_io(screen->x, dst);
  dst = pickle_io(screen->y, dst);
  return dst;
```

**develop size:** 12 bytes

**develop how:** pickle_io×6 (2 bytes each)

```c
// store val variables
  dst = pickle_io(screen->enable, dst);
  dst = pickle_io(screen->period, dst);
  dst = pickle_io(screen->val, dst);
  dst = pickle_io(screen->fill, dst);
  dst = pickle_io(screen->x, dst);
  dst = pickle_io(screen->y, dst);
  return dst;
```

### ID 28 — eOpSplit4 (`op_split4.c`)

**0.7.1 size:** 0 bytes

**0.7.1 how:** no state written (empty pickle)

```c
// no state
  return dst;
```

**develop size:** 0 bytes

**develop how:** no state written (empty pickle)

```c
// no state
  return dst;
```

### ID 29 — eOpDelay (`op_delay.c`)

**0.7.1 size:** 2 bytes

**0.7.1 how:** pickle_io×1 (2 bytes each)

```c
dst = pickle_io(delay->ms, dst);
  return dst;
```

**develop size:** 2 bytes

**develop how:** pickle_io×1 (2 bytes each)

```c
dst = pickle_io(delay->ms, dst);
  return dst;
```

### ID 30 — eOpRoute (`op_route.c`)

**0.7.1 size:** 2 bytes

**0.7.1 how:** pickle_io×1 (2 bytes each)

```c
dst = pickle_io(route->to, dst);
  return dst;
```

**develop size:** 2 bytes

**develop how:** pickle_io×1 (2 bytes each)

```c
dst = pickle_io(route->to, dst);
  return dst;
```

### ID 31 — eOpMidiCC (`op_midi_cc.c`)

**0.7.1 size:** 4 bytes

**0.7.1 how:** pickle_io×2 (2 bytes each)

```c
dst = pickle_io(mcc->chan, dst);
  dst = pickle_io(mcc->num, dst);
  return dst;
```

**develop size:** 4 bytes

**develop how:** pickle_io×2 (2 bytes each)

```c
dst = pickle_io(mcc->chan, dst);
  dst = pickle_io(mcc->num, dst);
  return dst;
```

### ID 32 — eOpMidiOutNote (`op_midi_out_note.c`)

**0.7.1 size:** 2 bytes

**0.7.1 how:** pickle_io×1 (2 bytes each)

```c
dst = pickle_io(mout->chan, dst);
  return dst;
```

**develop size:** 6 bytes

**develop how:** pickle_io×3 (2 bytes each)

```c
dst = pickle_io(mout->cable, dst);
  dst = pickle_io(mout->chan, dst);
  dst = pickle_io(mout->num, dst);
  return dst;
```

### ID 33 — eOpList16 (`op_list16.c`)

**0.7.1 size:** 34 bytes

**0.7.1 how:** pickle_io×17 (2 bytes each)

```c
dst = pickle_io(op->index, dst);
  dst = pickle_io(op->i0, dst);
  dst = pickle_io(op->i1, dst);
  dst = pickle_io(op->i2, dst);
  dst = pickle_io(op->i3, dst);
  dst = pickle_io(op->i4, dst);
  dst = pickle_io(op->i5, dst);
  dst = pickle_io(op->i6, dst);
  dst = pickle_io(op->i7, dst);
  dst = pickle_io(op->i8, dst);
  dst = pickle_io(op->i9, dst);
  dst = pickle_io(op->i10, dst);
  dst = pickle_io(op->i11, dst);
  dst = pickle_io(op->i12, dst);
  dst = pickle_io(op->i13, dst);
  dst = pickle_io(op->i14, dst);
  dst = pickle_io(op->i15, dst);  

  return dst;
```

**develop size:** 34 bytes

**develop how:** pickle_io×17 (2 bytes each)

```c
dst = pickle_io(op->index, dst);
  dst = pickle_io(op->i0, dst);
  dst = pickle_io(op->i1, dst);
  dst = pickle_io(op->i2, dst);
  dst = pickle_io(op->i3, dst);
  dst = pickle_io(op->i4, dst);
  dst = pickle_io(op->i5, dst);
  dst = pickle_io(op->i6, dst);
  dst = pickle_io(op->i7, dst);
  dst = pickle_io(op->i8, dst);
  dst = pickle_io(op->i9, dst);
  dst = pickle_io(op->i10, dst);
  dst = pickle_io(op->i11, dst);
  dst = pickle_io(op->i12, dst);
  dst = pickle_io(op->i13, dst);
  dst = pickle_io(op->i14, dst);
  dst = pickle_io(op->i15, dst);  

  return dst;
```

### ID 34 — eOpStep (`op_step.c`)

**0.7.1 size:** 4 bytes

**0.7.1 how:** pickle_io×2 (2 bytes each)

```c
dst = pickle_io(mgrid->focus, dst);
  dst = pickle_io(mgrid->size, dst);
  /// no state...???
  return dst;
```

**develop size:** variable bytes

**develop how:** pickle_io×2 (2 bytes each) + pickle_32×1 (4 bytes each) + for loop×1 (variable) + while loop×1 (variable)

```c
dst = pickle_io(mgrid->focus, dst);
  dst = pickle_io(mgrid->size, dst);
  u32 *step_state = (u32*)&mgrid->s_start;
  while ((u8*)step_state <= (u8*) &(mgrid->steps[3][15])) {
    dst = pickle_32(*step_state, dst);
    step_state +=1;
  }
  int i;
  for (i=0; i < 256; i++) {
    *dst = mgrid->monome.opLedBuffer[i];
    dst++;
  }

  /// no state...???
  return dst;
```

**Variable-size detail:** develop: 2 pickle_io + 19×u32 struct dump + 256 LED bytes = 4 + 76 + 256 = 336 bytes

### ID 35 — eOpRoute8 (`op_route8.c`)

**0.7.1 size:** 2 bytes

**0.7.1 how:** pickle_io×1 (2 bytes each)

```c
dst = pickle_io(route->to, dst);
  return dst;
```

**develop size:** 2 bytes

**develop how:** pickle_io×1 (2 bytes each)

```c
dst = pickle_io(route->to, dst);
  return dst;
```

### ID 36 — eOpCascades (`op_cascades.c`)

**0.7.1 size:** 4 bytes

**0.7.1 how:** pickle_io×2 (2 bytes each)

```c
dst = pickle_io(mgrid->focus, dst);
  dst = pickle_io(mgrid->size, dst);
  /// no state...???
  return dst;
```

**develop size:** variable bytes

**develop how:** pickle_io×2 (2 bytes each) + pickle_32×1 (4 bytes each) + while loop×1 (variable)

```c
dst = pickle_io(mgrid->focus, dst);
  dst = pickle_io(mgrid->size, dst);
  u32 *mp_state = (u32*)mgrid->positions;
  while ((u8*)mp_state < (u8*) &(mgrid->edit_row)) {
    dst = pickle_32(*mp_state, dst);
    mp_state +=1;
  }
  /// no state...???
  return dst;
```

**Variable-size detail:** develop: 2 pickle_io + 14×u32 struct dump = 4 + 56 = 60 bytes

### ID 37 — eOpBars (`op_bars.c`)

**0.7.1 size:** 14 bytes

**0.7.1 how:** pickle_io×7 (2 bytes each)

```c
// store val variables
  dst = pickle_io(bars->enable, dst);
  dst = pickle_io(bars->period, dst);
  dst = pickle_io(bars->mode, dst);
  dst = pickle_io(bars->a, dst);
  dst = pickle_io(bars->b, dst);
  dst = pickle_io(bars->c, dst);
  dst = pickle_io(bars->d, dst);
  return dst;
```

**develop size:** 14 bytes

**develop how:** pickle_io×7 (2 bytes each)

```c
// store val variables
  dst = pickle_io(bars->enable, dst);
  dst = pickle_io(bars->period, dst);
  dst = pickle_io(bars->mode, dst);
  dst = pickle_io(bars->a, dst);
  dst = pickle_io(bars->b, dst);
  dst = pickle_io(bars->c, dst);
  dst = pickle_io(bars->d, dst);
  return dst;
```

### ID 38 — eOpSerial (`op_serial.c`)

**0.7.1 size:** 4 bytes

**0.7.1 how:** pickle_io×2 (2 bytes each)

```c
dst = pickle_io(op->a, dst);
  dst = pickle_io(op->b, dst);
  return dst;
```

**develop size:** 4 bytes

**develop how:** pickle_io×2 (2 bytes each)

```c
dst = pickle_io(op->a, dst);
  dst = pickle_io(op->b, dst);
  return dst;
```

### ID 39 — eOpHid (`op_hid_word.c`)

**0.7.1 size:** 4 bytes

**0.7.1 how:** pickle_io×2 (2 bytes each)

```c
dst = pickle_io(h8->byte, dst);
  dst = pickle_io(h8->size, dst);
  return dst;
```

**develop size:** 4 bytes

**develop how:** pickle_io×2 (2 bytes each)

```c
dst = pickle_io(h8->byte, dst);
  dst = pickle_io(h8->size, dst);
  return dst;
```

### ID 40 — eOpWW (`op_ww.c`)

**0.7.1 size:** 4 bytes

**0.7.1 how:** pickle_io×2 (2 bytes each)

```c
dst = pickle_io(mgrid->focus, dst);
  dst = pickle_io(mgrid->param, dst);
  /// no state...???
  return dst;
```

**develop size:** variable bytes

**develop how:** pickle_io×2 (2 bytes each) + pickle_32×1 (4 bytes each) + while loop×1 (variable)

```c
dst = pickle_io(mgrid->focus, dst);
  dst = pickle_io(mgrid->param, dst);

  u32 *ww_state = (u32*)&(mgrid->w);
  while ((u8*)ww_state < (u8*) &(mgrid->x)) {
    dst = pickle_32(*ww_state, dst);
    ww_state +=1;
  }

  return dst;
```

**Variable-size detail:** develop: 2 pickle_io + 994×u32 (whale_set 3976 bytes) = 4 + 3976 = 3980 bytes

### ID 41 — eOpMonomeArc (`op_monome_arc.c`)

**0.7.1 size:** 4 bytes

**0.7.1 how:** pickle_io×2 (2 bytes each)

```c
dst = pickle_io(marc->focus, dst);
  dst = pickle_io(marc->loop, dst);
  return dst;
```

**develop size:** 4 bytes

**develop how:** pickle_io×2 (2 bytes each)

```c
dst = pickle_io(marc->focus, dst);
  dst = pickle_io(marc->loop, dst);
  return dst;
```

### ID 42 — eOpFade (`op_fade.c`)

**0.7.1 size:** 6 bytes

**0.7.1 how:** pickle_io×3 (2 bytes each)

```c
dst = pickle_io(op->a, dst);
  dst = pickle_io(op->b, dst);
  dst = pickle_io(op->x, dst);
  return dst;
```

**develop size:** 6 bytes

**develop how:** pickle_io×3 (2 bytes each)

```c
dst = pickle_io(op->a, dst);
  dst = pickle_io(op->b, dst);
  dst = pickle_io(op->x, dst);
  return dst;
```

### ID 43 — eOpDivr (`op_divr.c`)

**0.7.1 size:** 6 bytes

**0.7.1 how:** pickle_io×3 (2 bytes each)

```c
dst = pickle_io(op->a, dst);
  dst = pickle_io(op->b, dst);
  dst = pickle_io(op->btrig, dst);
  return dst;
```

**develop size:** 6 bytes

**develop how:** pickle_io×3 (2 bytes each)

```c
dst = pickle_io(op->a, dst);
  dst = pickle_io(op->b, dst);
  dst = pickle_io(op->btrig, dst);
  return dst;
```

### ID 44 — eOpShl (`op_shl.c`)

**0.7.1 size:** 6 bytes

**0.7.1 how:** pickle_io×3 (2 bytes each)

```c
dst = pickle_io(op->a, dst);
  dst = pickle_io(op->b, dst);
  dst = pickle_io(op->btrig, dst);
  return dst;
```

**develop size:** 6 bytes

**develop how:** pickle_io×3 (2 bytes each)

```c
dst = pickle_io(op->a, dst);
  dst = pickle_io(op->b, dst);
  dst = pickle_io(op->btrig, dst);
  return dst;
```

### ID 45 — eOpShr (`op_shr.c`)

**0.7.1 size:** 6 bytes

**0.7.1 how:** pickle_io×3 (2 bytes each)

```c
dst = pickle_io(op->a, dst);
  dst = pickle_io(op->b, dst);
  dst = pickle_io(op->btrig, dst);
  return dst;
```

**develop size:** 6 bytes

**develop how:** pickle_io×3 (2 bytes each)

```c
dst = pickle_io(op->a, dst);
  dst = pickle_io(op->b, dst);
  dst = pickle_io(op->btrig, dst);
  return dst;
```

### ID 46 — eOpChange (`op_change.c`)

**0.7.1 size:** 4 bytes

**0.7.1 how:** pickle_io×2 (2 bytes each)

```c
dst = pickle_io(op->last, dst);
  dst = pickle_io(op->val, dst);
  return dst;
```

**develop size:** 4 bytes

**develop how:** pickle_io×2 (2 bytes each)

```c
dst = pickle_io(op->last, dst);
  dst = pickle_io(op->val, dst);
  return dst;
```

### ID 47 — eOpRoute16 (`op_route16.c`)

**0.7.1 size:** 2 bytes

**0.7.1 how:** pickle_io×1 (2 bytes each)

```c
dst = pickle_io(route->to, dst);
  return dst;
```

**develop size:** 2 bytes

**develop how:** pickle_io×1 (2 bytes each)

```c
dst = pickle_io(route->to, dst);
  return dst;
```

### ID 48 — eOpBars8 (`op_bars8.c`)

**0.7.1 size:** 22 bytes

**0.7.1 how:** pickle_io×11 (2 bytes each)

```c
// store val variables
  dst = pickle_io(bars8->enable, dst);
  dst = pickle_io(bars8->period, dst);
  dst = pickle_io(bars8->mode, dst);
  dst = pickle_io(bars8->a, dst);
  dst = pickle_io(bars8->b, dst);
  dst = pickle_io(bars8->c, dst);
  dst = pickle_io(bars8->d, dst);
  dst = pickle_io(bars8->e, dst);
  dst = pickle_io(bars8->f, dst);
  dst = pickle_io(bars8->g, dst);
  dst = pickle_io(bars8->h, dst);
  return dst;
```

**develop size:** 22 bytes

**develop how:** pickle_io×11 (2 bytes each)

```c
// store val variables
  dst = pickle_io(bars8->enable, dst);
  dst = pickle_io(bars8->period, dst);
  dst = pickle_io(bars8->mode, dst);
  dst = pickle_io(bars8->a, dst);
  dst = pickle_io(bars8->b, dst);
  dst = pickle_io(bars8->c, dst);
  dst = pickle_io(bars8->d, dst);
  dst = pickle_io(bars8->e, dst);
  dst = pickle_io(bars8->f, dst);
  dst = pickle_io(bars8->g, dst);
  dst = pickle_io(bars8->h, dst);
  return dst;
```

### ID 49 — eOpMidiOutCC (`op_midi_out_cc.c`)

**0.7.1 size:** 4 bytes

**0.7.1 how:** pickle_io×2 (2 bytes each)

```c
dst = pickle_io(op->chan, dst);
  dst = pickle_io(op->num, dst);
  return dst;
```

**develop size:** 6 bytes

**develop how:** pickle_io×3 (2 bytes each)

```c
dst = pickle_io(op->cable, dst);
  dst = pickle_io(op->chan, dst);
  dst = pickle_io(op->num, dst);
  return dst;
```

## 4. Variable-length develop operators (detailed)

### `op_monome_grid_raw.c` (develop)

The develop version pickles `focus`, `x`, `y` (3×`pickle_io` = 6 bytes) and then the entire 256-byte `opLedBuffer` (`MONOME_MAX_LED_BYTES` = 256, defined in `libavr32/src/monome.h`).

**Total = 6 + 256 = 262 bytes.**

### `op_step.c` (develop)

The develop version pickles `focus` and `size` (2×`pickle_io` = 4 bytes), then dumps the internal step state as `u32` words from `&s_start` through `&steps[3][15]` inclusive, and finally writes the 256-byte LED buffer.

Region dumped: `s_start`–`s_cut` (5 bytes), `s_start2`–`s_cut2` (5 bytes), `steps[4][16]` (64 bytes) = 74 bytes. Because the loop uses a `u32` pointer with `<=` termination, it writes `floor(73/4)+1 = 19` words = 76 bytes (the final word covers the last few bytes of the `steps` array plus 2 bytes of trailing padding).

**Total = 4 + 76 + 256 = 336 bytes.**

### `op_cascades.c` (develop)

The develop version pickles `focus` and `size` (4 bytes) and then dumps all bytes from `positions` up to (but not including) `edit_row` as `u32` words.

Region dumped: `positions[8]` + `points[8]` + `points_save[8]` + `triggers[8]` + `trig_dests[8]` + `rules[8]` + `rule_dests[8]` = 56 bytes = 14 `u32`.

**Total = 4 + 56 = 60 bytes.**

### `op_ww.c` (develop)

The develop version pickles `focus` and `param` (4 bytes) and then dumps the entire `whale_set w` member (`sizeof(whale_set)` = 3976 bytes) as `u32` words, stopping before `whale_extra x`.

**Total = 4 + 3976 = 3980 bytes.**

## 5. Cross-validation with `life.scn`

The file `utils/release/scenes-0.7.1/life.scn` was parsed according to the serialization layout in `apps/bees/src/net.c` and `apps/bees/src/scene.c`:

- Scene header (name, version, module name, module version) ends at offset `0x70`.
- At `0x70` there is a little-endian `u32` operator count.
- For each operator: `u32 opId` followed by the operator-specific state bytes.
- After all operators come `NET_INS_MAX` input nodes (256 × 4 bytes) and `NET_OUTS_MAX` output nodes (256 × 4 bytes).

Validation script:

```python
import struct
data = open('utils/release/scenes-0.7.1/life.scn', 'rb').read()
count = struct.unpack_from('<I', data, 0x70)[0]  # 20
off = 0x74
for i in range(count):
    op_id = struct.unpack_from('<I', data, off)[0]
    off += 4 + size_table_071[op_id]
# off == 0x144 after operators
```

Results:

- Operator count: **20**
- All 20 IDs are in the 0–49 range.
- Total operator-region size: **208 bytes** (`0x74`–`0x144`).
- Input-node region begins exactly at `0x144`.
- I/O nodes occupy `0x144`–`0x944` (2048 bytes).
- Parameter count at `0x944` is **74** (`0x4a`).
- No size mismatch was found; the table successfully walks the operator region.

## 6. Discrepancies and unknowns

### Confirmed changes (0.7.1 → develop)

| ID | Name | 0.7.1 | develop | Cause |
|----|------|-------|---------|-------|
| 4 | eOpGate | 0 | 6 | New pickle function added (val/gate/store). |
| 16 | eOpRandom | 6 | 8 | New `seed` input added. |
| 32 | eOpMidiOutNote | 2 | 6 | New `cable`/`num` state pickled (old only pickled `chan`). |
| 49 | eOpMidiOutCC | 4 | 6 | New `cable` state pickled (old pickled `chan`/`num`). |
| 5 | eOpMonomeGridRaw | 6 | 262 | LED buffer (256 bytes) added. Also enum/semantic drift. |
| 34 | eOpStep | 4 | 336 | Internal step state + LED buffer dumped. |
| 36 | eOpCascades | 4 | 60 | Internal state dumped as u32 words. |
| 40 | eOpWW | 4 | 3980 | Entire `whale_set` dumped as u32 words. |

### Enum/operator drift note

In 0.7.1, `eOpMonomeGridRaw` (ID 5) was the only monome-grid operator and was implemented in `op_monome_grid_raw.c`. In develop, the enum was split:

- `eOpMonomeGridClassic` (ID 5) lives in `op_monome_grid_classic.c` and behaves like the old 0.7.1 grid (pickles focus/tog/mono = 6 bytes).
- `eOpMonomeGridRaw` (a new, higher ID) lives in `op_monome_grid_raw.c` and pickles focus/x/y plus the full 256-byte LED buffer.

Because the task asked us to read the **same filenames** for develop, the develop column for ID 5 shows the new `op_monome_grid_raw.c` behavior. A legacy-scene converter must map 0.7.1 ID 5 to develop `eOpMonomeGridClassic`, not to the modern `eOpMonomeGridRaw`.

### Unknowns

- **Struct-layout dependency:** the variable develop sizes for `op_step`, `op_cascades`, and `op_ww` were computed from the develop struct definitions and the observed loop logic. If compiler padding or struct ordering changes on AVR32, the actual runtime sizes could differ. Recompiling and instrumenting `net_pickle()` on the target would give the ground-truth byte counts.
- **0.7.1 `op_gate` state:** because 0.7.1 never serialized gate state, there is no source data to convert. A legacy converter should either default the gate fields or prompt the user.

## 7. Files and scripts produced

- `extract_pickles.py` — automated extraction/analyzer used for the first pass.
- `pickle_analysis.json` — raw per-operator counts and captured function bodies.
- `OPERATOR_PICKLE_SIZES_0.7.1.md` — final reference table.
- `PICKLE_EXTRACTION_PROCESS.md` — this document.

