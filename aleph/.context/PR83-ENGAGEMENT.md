# PR #83 — engagement plan (2026-10-31)

## The comments

**tehn** (member):
> i believe @ngwese has some CDC aleph work as well, might be some overlap

**ngwese** (member):
> yes definitely have some work on cdc grid rc support for aleph. i need to go
> look where that got left. fwiw i also have improved hid keyboard support
> (deals with keyboards that advertise multiple endpoints) which should be
> applicable to the teletype as well.

Both are constructive. **Neither asks for changes to PR #83.**

## PR #83 is unaffected

- Upstream `main` has not moved — still `5eca040`. PR is `MERGEABLE`,
  `mergeStateStatus: CLEAN`.
- **Zero overlap with PR #82.** PR #82 added `app_idle_handler` to
  `events.c`/`events.h`; our diff touches only the handler-table declaration
  and `init_events()`. Upstream's `app_idle_handler` survives in our branch.
- Different area from his CDC work entirely (event dispatch vs USB transport).

## What we found that he needs

His CDC work is on `monome/libavr32` branch **`fix/general-device-hardening`**,
3 commits ahead of `main`, dated **2026-08-15** (two weeks *after* PR #82
merged):

| Commit | What |
|---|---|
| `8141cdd` | `feat(cdc): open ACM and identify mext over CDC` — 7 files, +327/−91 |
| `fd0dc50` | `feat(cdc): chain monome refresh on TX complete` — 2 files, +58/−30 |
| `62fa3f1` | `fix(hid): accept 3-byte boot mouse reports` |

**`8141cdd` supersedes several of our fork's deltas**, and does them properly:

| Our fork's approach | His `8141cdd` |
|---|---|
| line coding via `uhi_cdc_open()` — but the `SET_LINE_CODING` request was **commented out and never sent** | `uhi_cdc_acm_open()` sends a **real** `SET_LINE_CODING` (115200 8N1) **plus DTR** |
| identify via the `"cdc"` serial prefix, read from USB descriptor strings | identify via `monome_mext_identify()` — a **live protocol query** after ACM DTR. No prefix check, no descriptor reading |
| explicit VID `0x0483` check | no VID filter at all (more permissive) |
| `use_cdc` flag + `monome_transport_*` | `serial_read = &ftdi_read` at init, repointed to `&cdc_read` after CDC setup — FTDI preserved |

So the honest framing: **our fork's CDC work is largely superseded by his
unmerged branch.** That is a good outcome — it means upstream is converging on
the same problem, which is what we wanted.

## Recommended steps

1. **Do not withdraw or reshape PR #83.** It is independent, clean, mergeable,
   and has a concrete reproduction (teletype + USB mass storage disconnect →
   NULL function pointer).
2. **Reply to both comments** (draft below).
3. **Ask him the direct question**: does his branch work on the Aleph with a
   2021+ grid, and does it preserve FTDI grids? Offer to test and coordinate.
4. **Offer the Aleph-side HID/keyboard work as a second, small PR.** His
   "keyboards that advertise multiple endpoints" is in the same file
   (`src/usb/hid/uhi_hid.c`) our fork touched, so the Aleph-side port is small.

   **Correction (verified 2026-10-31):** our fork's *net* HID change was
   smaller than previously thought. The two monome-VID commits
   (`2421eb7` added a rejection, `58a30bf` removed it again) **cancel out** —
   neither our fork nor upstream `main` has a monome-VID rejection today
   (verified: 0 occurrences of `0x2047` in both). The only net differences are
   a debug print and an older form of the error check that upstream already
   fixed in PR #80 (`b37dc3f`, "invert hid_process_frame error check").
   So we have **nothing meaningful to contribute in `uhi_hid.c`** — the
   offer should be about *porting his work* to the Aleph, not about merging
   ours.

   Also worth noting for the reply: his `62fa3f1` (accept 3-byte boot mouse
   reports) is exactly the kind of fix our fork also needed by accident —
   our fork's older error check (`nb_transfered >= 4`) would reject those
   reports. Upstream `main` already has the inverted check, and his commit
   refines it further.

## Draft reply

> Thanks both — and yes, there's overlap, but in a good way: my CDC work was
> a fork of libavr32 that I've now retired in favour of tracking upstream
> `main`.
>
> For reference on what I ended up with, in case it's useful when you dig out
> where your Aleph CDC work got to:
>
> - The Aleph firmware now builds against upstream `monome/libavr32` `main`
>   (`5eca040`, your PR #82) and **works on hardware** with a 2021+ USB-CDC
>   grid — enumeration, LEDs, and key input all verified.
> - The Aleph-side changes to move to upstream's API were small: the CDC
>   connect handler calls `monome_setup_mext()` directly, the poll calls
>   `serial_read()`, and I removed a stale local `cdc.h` that was shadowing
>   upstream's.
> - My fork did have some CDC deltas that upstream `main` doesn't: line
>   coding, an explicit VID `0x0483` check, `"cdc"` serial-prefix detection
>   with ASCII/UTF-16 descriptor handling, and an FTDI RX-callback guard. I
>   suspect most of that is redundant with what you've since built — in
>   particular your `8141cdd` "open ACM" looks like it does the line coding
>   properly, which mine never actually transmitted.
> - I did keep the FTDI path working, since the Aleph still has users on
>   classic FTDI grids.
>
> Two things I'd be glad to help with:
>
> 1. Have you been able to get your CDC branch running on the Aleph with a
>    modern grid? If it's useful I can flash and test it — I've got a 2021+
>    grid and the Aleph set up for it, and it'd be good to know whether it
>    holds up before it lands.
> 2. The HID keyboard work you mention — I'd like to port that to the Aleph
>    side too. It's the same file (`src/usb/hid/uhi_hid.c`) my fork touched,
>    though in my case the net change was small: my fork's
>    add-then-remove of a monome-VID rejection cancelled out, and the only
>    real difference from upstream is a debug print and the older form of
>    the error check you already fixed in #80. So I'd be porting your work
>    rather than merging mine.
>
> Separately, I've opened a small PR against libavr32 for an unrelated
> NULL-pointer dispatch in the event handler table — it reproduces on teletype
> when a USB mass-storage device is unplugged. Happy to split it up or drop
> it if you'd rather handle it separately.

## Why this approach

The instinct here matters: **the members are inviting engagement, not
gatekeeping.** tehn pointed at a possible overlap rather than closing the PR.
ngwese said "i need to go look where that got left" — which is someone
looking for the prior art, not someone defending territory.

Being the person who shows up with a *retired* fork, a working hardware
result, and a specific account of what the fork did and didn't do — and who
then offers to help test his branch — is a much stronger position than
arguing that our fork should have been upstream's.

---

## Appendix: what the HID bullet in the draft actually means (2026-11-02)

Brett asked to unpack it. It is two separate things tangled together.

### 1. "my fork's add-then-remove of a monome-VID rejection cancelled out"

Our fork made **two** commits to `src/usb/hid/uhi_hid.c`:
- `2421eb7` (2025-11-11) "HID driver: reject monome VIDs to allow CDC driver to handle grids" - **added** a rejection of monome USB VIDs
- `58a30bf` (2025-11-11) "Remove HID monome VID rejection - CDC now claims device first" - **removed** it again

Same day, hours apart. The net result: **neither our fork nor upstream `main`
rejects monome VIDs today** (verified: 0 occurrences of `0x2047` in both
`src/usb/hid/uhi_hid.c` files).

So when the draft said our fork "removed a monome-VID rejection," that was
misleading - the net contribution was **nothing**. The only real differences
between our fork's `uhi_hid.c` and upstream's are:
- a `print_dbg` debug line
- an older form of the transfer-error check, which upstream already fixed in
  PR #80 (`b37dc3f`, "invert hid_process_frame error check")

### 2. "I'd be porting your work rather than merging mine"

ngwese said he has "improved hid keyboard support (deals with keyboards that
advertise multiple endpoints)." **That work is not public yet** - the only
public HID commit of his is `62fa3f1` on `fix/hid-boot-mouse-rx`
("accept 3-byte boot mouse reports").

His "multiple endpoints" fix is presumably still local to him. So there is
nothing of his to merge - but there may be something to **port**: the Aleph
consumes HID through `apps/bees/src/net_hid.c` and `apps/bees/src/ops/op_hid_word.c`,
which read `hid_get_frame_data()` and `hid_get_byte_flag()` from libavr32.

**The Aleph-relevant question:** does the Aleph's HID path care about report
length? `op_hid_word_handler()` reads `frame[byte]` and `frame[(byte+1) &
HID_FRAME_IDX_MASK]` - it indexes into the frame buffer, so a device
advertising multiple endpoints (or sending short boot-keyboard reports) could
be mishandled on the Aleph the same way it is on teletype.

A "port to the Aleph side" would mean: once ngwese's keyboard fix lands
upstream, the Aleph needs whatever Aleph-side change is needed to benefit -
possibly none, possibly a change in `net_hid.c` / `op_hid_word.c`.

### Why this bullet is in the draft at all
It is an **offer**, not a claim. It says: I noticed your HID work, I touched
the same file, and I have hardware and an Aleph port to test on if it would
help. It also pre-empts the obvious follow-up question ("so what's in your
fork for HID?") by answering honestly: almost nothing.

### Suggested simplification
If the paragraph is doing too much work, it could be reduced to:

> 2. The HID keyboard work you mention - I'd like to port that to the Aleph
>    side too. The Aleph consumes HID through its own net_hid.c /
>    op_hid_word.c, so I'm not sure how much of it applies, but I'm happy to
>    try it against the hardware.

That keeps the offer and drops the archaeology, which is the part that
actually made it hard to follow.

---

## Appendix: what "line coding" means (2026-11-02)

Brett asked. It is a USB CDC term of art, and there are three different
positions across the three implementations.

### The definition
USB CDC devices (modems, serial adapters, and - importantly - the monome 2021+
grids) present themselves as a **virtual serial port**. Before the host can
talk to them, the host has to configure the port the way a serial port would
be configured. That configuration is a 7-byte **line coding** structure:

```
byte 0-3: dwDTERate   (baud rate, little-endian)
byte 4  : bCharFormat (1 stop bit, 2 = 2 stop bits)
byte 5  : bParityType (0 = none)
byte 6  : bDataBits   (8)
```

It is sent as a **USB control transfer**, not as data:
`bRequest = SET_LINE_CODING (0x20)`, type CLASS, recipient INTERFACE.

For a real serial device this matters a lot - set the wrong baud rate and
nothing works. The host also often raises **DTR** (`SET_CONTROL_LINE_STATE`)
to tell the device "the host is here, start talking."

### The three positions

**1. Upstream `main` (5eca040) - neither.**
Verified: 0 references to `SET_LINE_CODING` / `SET_CONTROL_LINE_STATE`, and
**0 control transfers at all** in `src/usb/cdc/uhi_cdc.c`. It goes straight to
bulk transfers. It assumes the grid works without any port configuration.

**2. Our fork (`162b653`) - intends to, doesn't.**
```c
bool uhi_cdc_open(uint8_t port, usb_cdc_line_coding_t *configuration) {
  ...
  memcpy(&cdc_line_coding, configuration, sizeof(usb_cdc_line_coding_t));
  cdc_port_open = 1;

  // send SET_LINE_CODING request
  // u8 reqtype = CDC_DEVICE_OUT_REQTYPE;
  // u8 reqnum = CDC_REQ_SET_LINE_CODING;
  // For now, just mark as open without sending control request

  return true;
}
```
The request is **commented out**. The 115200-8N1 struct is copied into a
static that is never read for transmission. So our fork put the *intent* and
the *data structure* in place but **never sends anything**.

**3. ngwese's branch (`8141cdd`) - actually does it.**
```c
static uint8_t coding[7] = {0x00, 0xC2, 0x01, 0x00, 0, 0, 8};  // 115200 8N1
req.bRequest = USB_REQ_CDC_SET_LINE_CODING;
...
uhd_setup_request(..., &req, coding, sizeof(coding), NULL, &cdc_ctl_end);
...
req.bRequest = USB_REQ_CDC_SET_CONTROL_LINE_STATE;
req.wValue = CDC_CTRL_SIGNAL_DTE_PRESENT | CDC_CTRL_SIGNAL_ACTIVATE_CARRIER;
```
Two real control transfers: the line coding, then DTR. Verified: 2
`uhd_setup_request` calls in his branch vs 0 in upstream main.

### Why it matters for the reply
This is the concrete sense in which his work **supersedes ours**: ours was a
stub that claimed to configure the port but did not; his actually does it,
and adds the DTR step we never had.

It also explains the phrase in the draft - *"which mine never actually
transmitted"* - more precisely than it did before.

### A caveat worth holding
Our grid worked **without** any line coding, because upstream main (which our
aligned build uses) sends none. So the port configuration is evidently not
required for a 2021+ monome grid to work on the Aleph. His branch adds it
anyway - which may matter for other CDC devices, or for grids in other
states, or it may be belt-and-braces. **It is not a fix for something we
observed breaking.**
