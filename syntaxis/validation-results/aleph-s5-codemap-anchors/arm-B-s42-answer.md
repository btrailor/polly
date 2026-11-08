--- FILE: apps/bees/src/op.h
--- OP: append_to_block
--- ANCHOR: numOpClasses // dummy/count 
--- CODE:
  eOpMax,

--- FILE: apps/bees/src/op.c
--- OP: insert_before
--- ANCHOR: };
--- CODE:
  }, {
    .name = "MAX",
    .size = sizeof(op_max_t),
    .init = &op_max_init,
    .deinit = NULL

--- FILE: apps/bees/src/op_derived.h
--- OP: append_to_block
--- ANCHOR: #include "ops/op_ww.h"
--- CODE:
#include "ops/op_max.h"

--- FILE: apps/bees/config.mk
--- OP: insert_before
--- ANCHOR: $(APP_DIR)/src/scalers/scaler_short.c \
--- CODE:
	$(APP_DIR)/src/ops/op_max.c \