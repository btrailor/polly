--- FILE: apps/bees/src/net_monome.c
--- OP: insert_before
--- ANCHOR: //// FIXME: differentiate on device type (grid/arc)
--- CODE:
    if (op_monome->handler == monome_grid_key_handler) {
      print_dbg("\r\n op_monome is a grid handler");
      dev = eDeviceGrid;
    } else if (op_monome->handler == monome_ring_enc_handler) {
      print_dbg("\r\n op_monome is a ring handler");
      dev = eDeviceArc;
    }

--- FILE: apps/bees/src/net_monome.c
--- OP: insert_after
--- ANCHOR:     // we don't want the second call to *unset* focus!
--- CODE:
    if (focus == 0) {
      return; // skip clearing focus if deinitializing
    }

--- FILE: apps/bees/src/ops/op_monome_arc.c
--- OP: insert_after
--- ANCHOR:   op->monome.handler = (monome_handler_t)&op_marc_handler;
--- CODE:
  op->super.flags |= (1 << eOpFlagMonomeRing); // set arc flag

--- FILE: apps/bees/src/ops/op_monome_arc.c
--- OP: insert_after
--- ANCHOR:   net_activate(op, 2, (io_t)op->vals[n]);
--- CODE:
  if (n >= sizeof(op->vals)) {
    print_dbg("\r\n op_marc_handler: index out of bounds");
    return;
  }

--- FILE: apps/bees/src/ops/op_monome_arc.h
--- OP: insert_after
--- ANCHOR:   u8 vals[4];
--- CODE:
  // ensure array size matches expected input range

--- FILE: apps/bees/src/handler.c
--- OP: insert_before
--- ANCHOR: #if DEBUG_MONOME
--- CODE:
  if (monomeOpFocus == NULL) {
    print_dbg("\r\n monome grid key event but no focus");
    return;
  }

--- FILE: apps/bees/src/handler.c
--- OP: insert_before
--- ANCHOR:   (*monome_ring_enc_handler)(monomeOpFocus, data);
--- CODE:
  if (monomeOpFocus == NULL) {
    print_dbg("\r\n monome ring enc event but no focus");
    return;
  }