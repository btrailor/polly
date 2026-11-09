--- FILE: apps/bees/src/net_monome.c
--- OP: insert_before
--- ANCHOR: //// FIXME: differentiate on device type (grid/arc)
--- CODE:
    if (focus > 0 && monomeOpFocus != op_monome) {
        // Reset both handlers when a new focus is set to avoid stale pointers
        monome_grid_key_handler = &dummyHandler;
        monome_ring_enc_handler = &dummyHandler;
    }

--- FILE: apps/bees/src/net_monome.c
--- OP: insert_after
--- ANCHOR: if(dev == eDeviceGrid) {
--- CODE:
        // Reset ring enc handler to avoid stale pointer when grid is focused
        monome_ring_enc_handler = &dummyHandler;

--- FILE: apps/bees/src/net_monome.c
--- OP: insert_after
--- ANCHOR: } else if(dev == eDeviceArc) {
--- CODE:
        // Reset grid key handler to avoid stale pointer when arc is focused
        monome_grid_key_handler = &dummyHandler;

--- FILE: apps/bees/src/ops/op_monome_arc.c
--- OP: insert_after
--- ANCHOR: net_monome_set_focus(&(((op_marc_t*)op)->monome), 0);
--- CODE:
    // Reset the handler to avoid stale pointer
    ((op_marc_t*)op)->monome.handler = &dummyHandler;

--- FILE: apps/bees/src/handler.c
--- OP: insert_after
--- ANCHOR: if (focus > 0 && monomeOpFocus != op_monome) {
--- CODE:
        // Reset both handlers when a new focus is set to avoid stale pointers
        monome_grid_key_handler = &dummyHandler;
        monome_ring_enc_handler = &dummyHandler;

--- FILE: apps/bees/src/handler.c
--- OP: insert_after
--- ANCHOR: } else if(dev == eDeviceGrid) {
--- CODE:
        // Reset ring enc handler to avoid stale pointer when grid is focused
        monome_ring_enc_handler = &dummyHandler;

--- FILE: apps/bees/src/handler.c
--- OP: insert_after
--- ANCHOR: } else if(dev == eDeviceArc) {
--- CODE:
        // Reset grid key handler to avoid stale pointer when arc is focused
        monome_grid_key_handler = &dummyHandler;