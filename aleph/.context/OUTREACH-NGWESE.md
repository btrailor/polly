# Reaching out to Greg Wuller (ngwese)

**Recommendation: open a PR — don't cold-email.** Reasoning in
`STATE.md` → "Reaching out to ngwese". Summary:

- monome/aleph has **issues enabled but no Discussions**; his own work lives
  in PRs there (#318, #319).
- His last words on his prior deep thread were *"considering this fixed as of
  #319 - improvements can come as part of other changes"* — he explicitly
  invites follow-ups to land via other changes.
- He said of PR #82: *"This is the first of a series of PRs; the rest will be
  in the aleph repo."*
- His email is private; `monomeforum.org` was unreachable from here. **Verify
  the forum manually before ruling it out** — it's still the right place for a
  human-facing question if a PR feels too big a first step.

---

## Option A (recommended): open a PR on `monome/libavr32`

**Branch:** `btrailor/libavr32` → new branch off upstream `main`
**Content:** the three `src/events.c` robustness fixes

1. **NULL-handler safety.** `app_event_handlers[]` is initialised as
   `{ handler_Ignore }`, which only sets the **first** slot. Every other slot
   stays NULL until a product assigns it, so an unassigned event type
   dispatches through a NULL pointer. This fills **all** slots with the no-op
   in `init_events()`.
2. **`MAX_EVENTS` 40 → 128.** A modern CDC grid emits an initial burst of
   key-state events on connect; 40 is tight against a queue that never drains
   during the burst.
3. **`events_flush()`.** Flush the event queue without touching the handler
   table — currently there is no way to discard accumulated events without
   clobbering already-assigned handlers.

**Why this is the right first move:** it touches no CDC code, conflicts with
nothing, benefits every monome product (ansible, earthsea, kria,
meadowphysics, teletype, whitewhale), and it makes a reviewer look at your
work rather than at your reputation.

**Suggested PR title:**
```
events: NULL-safe handler table, larger queue, queue-only flush
```

**Suggested body:**

```markdown
Three small robustness fixes to the shared event system. These came out of
working on Aleph CDC grid support, where a modern grid's connect-time key
burst and unassigned event types surfaced two latent issues.

**1. NULL-safe handler table.**

`app_event_handlers[]` is declared as:

    void (*app_event_handlers[kNumEventTypes])(s32 data) = { handler_Ignore };

which only initialises the *first* entry. Every other slot is NULL until a
product assigns it, so dispatching an event type a product never handled
calls through a NULL pointer. `init_events()` now fills all slots with
`handler_Ignore`.

**2. `MAX_EVENTS` 40 -> 128.**

A 2021+ monome grid (USB-CDC) emits a burst of key-state events on connect.
With a 40-slot queue that can overflow before the main loop drains it.

**3. `events_flush()`.**

Adds a queue-only flush that resets the event ring without touching the
handler table. Currently there is no way to discard accumulated events
without clobbering handlers that were already assigned.

No behavioural change for any product that already assigns all the handlers
it needs. Happy to split these into separate PRs if that's preferred.
```

---

## Option B: the Aleph-side CDC PR (on `monome/aleph`)

This is the substantive one. **Don't lead with it** — land Option A first so
the relationship exists.

**What it would contain:**
- `avr32/src/main.c`: CDC connect/disconnect handlers
- `apps/bees/src/app_timers.c`: poll via the transport abstraction
- `apps/aleph_avr32_src.mk`: compile the CDC sources
- `apps/bees/src/ops/`: the `op_cascades` / `op_step` grid-width fix
  *(arguably a separate, very small PR — good candidate for a first Aleph PR)*

**The honest framing to use.** Don't say "I have a CDC implementation and
upstream doesn't." Say something like:

> I have a working CDC implementation for the Aleph (USB-CDC grids, verified
> against a 2021+ grid on hardware). It diverges from the libavr32 CDC code
> because it adds line-coding configuration, accepts VID `0x0483`, and supports
> FTDI and CDC simultaneously — and because the Aleph needs to keep working
> with FTDI grids, which the current `serial_read()`-only approach in
> `f4b7512` doesn't do.
>
> Happy to work out how to combine this with what's upstream rather than
> replace it.

**The concrete thing to ask for:** whether he'd prefer this land as a PR
against `monome/aleph` with the CDC bits in `monome/libavr32`, or whether he'd
rather take the Aleph-side part directly into his `dev-3` series.

**Things worth volunteering, because they're his stated interests:**
- Your `events.c` fixes (Option A) — same area he's touching
- Your `op_cascades`/`op_step` grid-width fix — an Aleph-side bug that
  upstream's code has too, since it also derives width from the scene
- The `print_dbg` blocking-write finding — **very relevant to him.** He is
  doing real-time block DSP work, and `print_dbg` is a blocking UART write.
  `handler.c` was stalling the main loop ~11.4 ms per grid key event, which
  starved the AVR32<->Blackfin SPI transport. If he adds debug prints to
  per-frame DSP paths, that hazard is directly relevant to his work.

That last point may be the single most valuable thing you can offer him, and
it costs nothing to mention.

---

## Draft DM/issue comment (if you go that route instead)

```markdown
Hi Greg - I've been working on CDC grid support for the Aleph and saw your
libavr32#82 and the aleph#318/#319 series.

I've got a working USB-CDC implementation for the Aleph that diverges from
the upstream CDC code: it adds line-coding configuration, accepts VID 0x0483
for 2021+ grids, and keeps FTDI and CDC working simultaneously (the Aleph
still has users on classic FTDI grids).

A couple of things that might be useful to you independently:

- A fix for the shared event system in libavr32: `app_event_handlers[]` is
  initialised as `{ handler_Ignore }`, which only sets the first slot, so
  every other slot is NULL until a product assigns it. Happy to PR that.
- `print_dbg` is a blocking UART write. In the grid key-event path it was
  stalling the Aleph's main loop ~11.4ms per key event, which starved the
  AVR32<->Blackfin SPI transport and caused audible audio dropouts. Relevant
  if you're adding instrumentation to per-frame DSP paths.

Would you be open to me opening a PR for the events fix? And for the CDC
work, would you rather it land as a PR against monome/aleph + monome/libavr32,
or would you prefer to take the Aleph-side part into your dev-3 series?

Cheers,
Brett
```

---

## Channels to check manually

- `monomeforum.org` — unreachable from this machine (HTTP 000). Try it in a
  browser; it's the right venue for a human-facing question if a PR feels
  like too large a first step.
- `https://afofo.com` — his site. Check for a contact route before assuming
  there's no direct channel.
- monome/aleph issues — 48 open, mostly dormant since 2014-2018. Low signal;
  an issue would read as a proposal, not a contribution.

---

## ✅ PR #83 — OPENED AS DRAFT (2026-10-30 16:00, revised 17:05)

**https://github.com/monome/libavr32/pull/83**

`events: make the handler table NULL-safe`
- Base `main`, head `btrailor:feature/events-null-safety`
- **DRAFT**
- `MERGEABLE`, **1 file, +17/-3**
- Built and verified against the Aleph firmware before opening

### Revised at 17:05 — reduced to the one part with a demonstrated need
Originally three changes. Two were cut after verification:

- **`events_flush()` — removed.** Speculative API added during the fork work.
  Nothing uses it (verified: zero callers in the aleph repo), and the
  alignment build succeeded without it.
- **`MAX_EVENTS` 40 → 128 — removed.** The original rationale was "a modern
  CDC grid bursts key-state events on connect", but **the grid connected fine
  on the aligned build, which still has `MAX_EVENTS 40`**. So the burst
  doesn't exceed 40, or the queue drains fast enough. 704 bytes of RAM on
  every monome product for a hypothetical overflow is a poor trade in a PR
  aimed at a memory-constrained AVR32.

**Kept: the NULL-handler fix** — because it has a concrete real-world failure:

> teletype compiles `libavr32/src/usb/msc/msc.c`, and the shared
> `conf/conf_usb_host.h` enables `UHI_MSC`, so `msc.c` posts
> `kEventMscDisconnect` when a mass-storage device is unplugged. teletype
> assigns a handler for `kEventMscConnect` but not for `kEventMscDisconnect`,
> and its dispatch is unguarded:
> `if (event_next(&e)) { (app_event_handlers)[e.type](e.data); }`

So unplugging a USB drive from a teletype dispatches through a NULL function
pointer. A concrete reproduction is what gets a PR merged.

### Why this PR is MORE relevant after the alignment, not less
All three issues are still live in upstream `main` (`5eca040` — unchanged since
the branch was cut, and it applies cleanly). And the aleph repo now tracks
upstream's `events.c` verbatim, so it has the same first-slot-only
initializer and `MAX_EVENTS 40`. **Aligning with upstream means upstream's
bugs are now your bugs too — until upstream fixes them, and the fix route is a
PR rather than a local patch.**

### Still open for Brett before marking ready
1. Keep the closing "Background" paragraph asking about combining the Aleph
   CDC work? *(Recommended: yes. It is the point of contact.)*
2. Mention the `op_cascades`/`op_step` grid-width fix as a future Aleph-side
   PR?
3. Mention the `print_dbg` blocking-write hazard? *(Directly relevant to his
   block-DSP work.)*

**Suggested command:**
```bash
gh pr ready 83 --repo monome/libavr32
```

**The branch was created from upstream `5eca040`** (not from our fork), so the
diff shows only the three fixes and nothing else. The branch lives at
`btrailor/libavr32:feature/events-null-safety`.

**How it was created:**
```bash
git clone --no-checkout https://github.com/monome/libavr32.git /tmp/pr_events
git remote add fork git@github.com:btrailor/libavr32.git
git checkout -b feature/events-null-safety origin/main
# ... patch src/events.c and src/events.h ...
git push -u fork feature/events-null-safety
gh pr create --repo monome/libavr32 --base main \
  --head btrailor:feature/events-null-safety --draft --body-file ...
```

**Before making it non-draft, decide:**
1. Whether to keep the trailing "Background" paragraph asking about
   combining the Aleph CDC work. **Recommend keeping it** - it is the actual
   point of contact, and it frames the contribution as a collaboration
   invitation rather than a fork announcement.
2. Whether to mention the `op_cascades`/`op_step` grid-width fix (an
   Aleph-side bug upstream has too) as a separate future PR.
3. Whether to mention the `print_dbg` blocking-write hazard, which is directly
   relevant to the block-DSP work in flight.

**Note found while verifying:** building our Aleph repo against **upstream**
libavr32 fails with `implicit declaration of cdc_setup` / `cdc_disconnect` -
upstream's `cdc.h` does not declare them. This is the documented
incompatibility (the Aleph-side port needs `cdc_setup`/`cdc_disconnect`
shims, or aleph's `main.c` needs to call `monome_setup_mext()` directly the
way upstream's does). **It does not affect PR #83**, which touches only
`src/events.c` / `src/events.h` and was verified by swapping just those two
files into a working build.
