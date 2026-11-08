--- FILE: apps/bees/src/op.h
--- OP: insert_before
--- ANCHOR: numOpClasses // dummy/count 
--- CODE:
  eOpMax,

--- FILE: apps/bees/src/op.c
--- OP: append_to_block
--- ANCHOR: const op_id_t userOpTypes[NUM_USER_OP_TYPES] = {
--- CODE:
  eOpMax,

--- FILE: apps/bees/src/op.c
--- OP: append_to_block
--- ANCHOR: const op_desc_t op_registry[numOpClasses] = {
--- CODE:
  {
    .name = "MAX",
    .size = sizeof(op_max_t),
    .init = &op_max_init,
    .deinit = NULL
  }

--- FILE: apps/bees/src/op_derived.h
--- OP: append_to_block
--- ANCHOR: #include "ops/op_ww.h"
--- CODE:
#include "ops/op_max.h"

--- FILE: apps/bees/config.mk
--- OP: append_to_block
--- ANCHOR: CSRCS += \
--- CODE:
	$(APP_DIR)/src/ops/op_max.c \