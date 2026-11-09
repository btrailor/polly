--- FILE: apps/bees/src/net_monome.c
--- OP: insert_before
--- ANCHOR: // we don't want the second call to *unset* focus!
--- CODE:
    if (monomeOpFocus == op_monome) {
      return; // already has focus, do nothing
    }

--- FILE: apps/bees/src/net_monome.c
--- OP: insert_after
--- ANCHOR: } else {
--- CODE:
      print_dbg("\r\n setting both grid_key and ring_enc handlers as default");
      monome_grid_key_handler = op_monome->handler;
      monome_ring_enc_handler = op_monome->handler;

--- FILE: apps/bees/src/net_monome.c
--- OP: insert_after
--- ANCHOR: void net_monome_set_focus(op_monome_t* op_monome, u8 focus) {
--- CODE:
static monome_handler_t saved_grid_key_handler = &dummyHandler;
static monome_handler_t saved_ring_enc_handler = &dummyHandler;

--- FILE: apps/bees/src/net_monome.c
--- OP: insert_after
--- ANCHOR: if(focus > 0) {
--- CODE:
    saved_grid_key_handler = monome_grid_key_handler;
    saved_ring_enc_handler = monome_ring_enc_handler;

--- FILE: apps/bees/src/net_monome.c
--- OP: insert_before
--- ANCHOR: } else {
--- CODE:
    if (monomeOpFocus) {
      monome_grid_key_handler = saved_grid_key_handler;
      monome_ring_enc_handler = saved_ring_enc_handler;
    }

--- FILE: apps/bees/src/handler.c
--- OP: insert_after
--- ANCHOR: (*monome_grid_key_handler)(monomeOpFocus, data);
--- CODE:
  if (monome_device() == eDeviceArc) {
    print_dbg("\r\n Warning: Grid key event received when Arc is focused.");
    return;
  }

--- FILE: apps/bees/src/handler.c
--- OP: insert_after
--- ANCHOR: (*monome_ring_enc_handler)(monomeOpFocus, data);
--- CODE:
  if (monome_device() == eDeviceGrid) {
    print_dbg("\r\n Warning: Ring encoder event received when Grid is focused.");
    return;
  }

--- FILE: apps/bees/src/ops/op_monome_arc.c
--- OP: insert_after
--- ANCHOR: void op_marc_deinit(void* op) {
--- CODE:
  if (monomeOpFocus == &(((op_marc_t*)op)->monome)) {
    monome_grid_key_handler = &dummyHandler;
    monome_ring_enc_handler = &dummyHandler;
  }

--- FILE: apps/bees/src/ops/op_monome_arc.c
--- OP: insert_after
--- ANCHOR: u8 vals[4];
--- CODE:
  monome_handler_t* prev_handler;