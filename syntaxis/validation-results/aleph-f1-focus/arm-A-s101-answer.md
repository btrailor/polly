--- FILE: apps/bees/src/net_monome.c
--- OP: insert_before
--- ANCHOR: print_dbg("\r\n setting ring_enc handler");
--- CODE:
    } else if (op_monome->super.flags & (1 << eOpFlagMonomeGrid)) {
      monome_grid_key_handler = op_monome->handler;
    } else if (op_monome->super.flags & (1 << eOpFlagMonomeRing)) {
      monome_ring_enc_handler = op_monome->handler;

--- FILE: apps/bees/src/net_monome.c
--- OP: insert_before
--- ANCHOR: } else {
--- CODE:
    } else if (op_monome->super.flags & (1 << eOpFlagMonomeGrid)) {
      monome_grid_key_handler = dummyHandler;
    } else if (op_monome->super.flags & (1 << eOpFlagMonomeRing)) {
      monome_ring_enc_handler = dummyHandler;

--- FILE: apps/bees/src/net_monome.c
--- OP: insert_after
--- ANCHOR: print_dbg("\r\n setting ring_enc handler");
--- CODE:
    } else if (op_monome->super.flags & (1 << eOpFlagMonomeGrid)) {
      monome_grid_key_handler = op_monome->handler;
    }

--- FILE: apps/bees/src/net_monome.c
--- OP: insert_after
--- ANCHOR: } else {
--- CODE:
    } else if (op_monome->super.flags & (1 << eOpFlagMonomeGrid)) {
      monome_grid_key_handler = dummyHandler;

--- FILE: apps/bees/src/ops/op_monome_arc.c
--- OP: insert_after
--- ANCHOR: op->super.type = eOpMonomeArc;
--- CODE:
  op->super.flags |= (1 << eOpFlagMonomeRing);

--- FILE: apps/bees/src/net_monome.h
--- OP: append_to_block
--- ANCHOR: #define eOpFlagMonomeGrid    0
--- CODE:
#define eOpFlagMonomeRing    1

--- FILE: apps/bees/src/ops/op_monome_arc.c
--- OP: insert_after
--- ANCHOR: op->monome.handler = (monome_handler_t)&op_marc_handler;
--- CODE:
  op->super.flags |= (1 << eOpFlagMonomeRing);

--- FILE: apps/bees/src/net_monome.c
--- OP: insert_before
--- ANCHOR: print_dbg("\r\n setting grid_key handler");
--- CODE:
    } else if (op_monome->super.flags & (1 << eOpFlagMonomeGrid)) {
      monome_grid_key_handler = op_monome->handler;

--- FILE: apps/bees/src/net_monome.c
--- OP: insert_before
--- ANCHOR: print_dbg("\r\n setting ring_enc handler");
--- CODE:
    } else if (op_monome->super.flags & (1 << eOpFlagMonomeRing)) {
      monome_ring_enc_handler = op_monome->handler;

--- FILE: apps/bees/src/net_monome.c
--- OP: insert_before
--- ANCHOR: } else {
--- CODE:
    } else if (op_monome->super.flags & (1 << eOpFlagMonomeGrid)) {
      monome_grid_key_handler = dummyHandler;
    } else if (op_monome->super.flags & (1 << eOpFlagMonomeRing)) {
      monome_ring_enc_handler = dummyHandler;