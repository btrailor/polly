--- FILE: apps/bees/src/net_monome.c
--- OP: insert_after
--- ANCHOR: } else if(dev == eDeviceArc) {
--- CODE:
  } else if (dev == eDeviceGrid) {
    monome_grid_key_handler = op_monome->handler;
    monomeLedBuffer = op_monome->opLedBuffer;
    monome_set_quadrant_flag(0);
    monome_set_quadrant_flag(1);
  } else if (dev == eDeviceArc) {
    monome_ring_enc_handler = op_monome->handler;
  } else {
    print_dbg("\r\n warning! requested focus, but no handler was set. "
              " bad device type maybe?");
    // aha... this is ending up here on default scene load. 
    // maybe just a really gruesome delay in the monome comms, needs work 
    // this is kind of bad, but just set both grid and arc handlers by default.
    monome_grid_key_handler = op_monome->handler;
    monome_ring_enc_handler = op_monome->handler;

--- FILE: apps/bees/src/ops/op_monome_arc.c
--- OP: insert_after
--- ANCHOR: // release focus
--- CODE:
  // clear handler to avoid dangling pointer
  op->monome.handler = (monome_handler_t)&dummyHandler;

--- FILE: apps/bees/src/handler.c
--- OP: insert_before
--- ANCHOR: (*monome_grid_key_handler)(monomeOpFocus, data);
--- CODE:
  if (monome_device() == eDeviceArc) {
    return; // Ignore grid key events if the device is an Arc
  }

--- FILE: apps/bees/src/ops/op_monome_arc.h
--- OP: insert_after
--- ANCHOR: u8 vals[4];
--- CODE:
  u8 dummyHandlerData[MONOME_MAX_LED_BYTES];