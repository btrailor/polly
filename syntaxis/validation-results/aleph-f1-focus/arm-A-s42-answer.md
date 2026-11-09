--- FILE: apps/bees/src/net_monome.c
--- OP: insert_after
--- ANCHOR: print_dbg(" , value: ");
--- CODE:
  print_dbg_ulong(focus);
  print_dbg("; device type: ");
  print_dbg_ulong(dev);

--- FILE: apps/bees/src/net_monome.c
--- OP: append_to_block
--- ANCHOR: //// FIXME: differentiate on device type (grid/arc)
--- CODE:
  if (op_monome->handler == monome_grid_key_handler) {
    dev = eDeviceGrid;
  } else if (op_monome->handler == monome_ring_enc_handler) {
    dev = eDeviceArc;
  }

--- FILE: apps/bees/src/net_monome.c
--- OP: insert_after
--- ANCHOR: if((monomeOpFocus != NULL) && (monomeOpFocus != op_monome)) {
--- CODE:
      // release focus from previous operator
      net_monome_set_focus(monomeOpFocus, 0);

--- FILE: apps/bees/src/net_monome.c
--- OP: insert_after
--- ANCHOR: } else if(dev == eDeviceArc) {
--- CODE:
    monome_ring_enc_handler = op_monome->handler;

--- FILE: apps/bees/src/net_monome.c
--- OP: insert_after
--- ANCHOR: } else {
--- CODE:
    // clear both handlers to prevent stale references
    monome_grid_key_handler = (monome_handler_t)&dummyHandler;
    monome_ring_enc_handler = (monome_handler_t)&dummyHandler;

--- FILE: apps/bees/src/ops/op_monome_arc.c
--- OP: insert_after
--- ANCHOR: op->super.flags |= (1 << eOpFlagMonomeRing);
--- CODE:
  // initialize vals to default values
  for (int i = 0; i < 4; i++) {
    op->vals[i] = CASCADE_INIT_DEFAULTS;
  }

--- FILE: apps/bees/src/ops/op_monome_arc.c
--- OP: insert_after
--- ANCHOR: static void op_marc_handler(op_monome_t* op_monome, u32 data) {
--- CODE:
  if (op->super.flags & (1 << eOpFlagMonomeRing)) {

--- FILE: apps/bees/src/ops/op_monome_arc.c
--- OP: insert_before
--- ANCHOR: }
--- CODE:
  }

--- FILE: apps/bees/src/handler.c
--- OP: insert_after
--- ANCHOR: #if DEBUG_MONOME
--- CODE:
  print_dbg("; event type: ");
  if (monomeOpFocus && monomeOpFocus->handler == monome_grid_key_handler) {
    print_dbg("grid key");
  } else if (monomeOpFocus && monomeOpFocus->handler == monome_ring_enc_handler) {
    print_dbg("ring enc");
  } else {
    print_dbg("unknown");
  }

--- FILE: apps/bees/src/ops/op_monome_arc.h
--- OP: insert_after
--- ANCHOR: #define CASCADE_INIT_DEFAULTS 0
--- CODE:
#define CASCADE_INIT_DEFAULTS 127

--- FILE: libavr32/src/monome.c
--- OP: insert_after
--- ANCHOR: *n = bdata[0];
--- CODE:
  if (*n >= 4) {
    print_dbg("\r\n warning! index out of bounds for arc operator");
    return;
  }