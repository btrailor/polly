--- FILE: apps/bees/src/ops/op_max.h
--- OP: create
--- CODE:
#ifndef _OP_MAX_H_
#define _OP_MAX_H_

#include "op.h"

typedef struct {
  op_t super;
  // inputs
  io_t* in0;
  io_t* in1;
  // outputs
  io_t* out;
} op_max_t;

void op_max_init(void* op);

#endif // _OP_MAX_H_

--- FILE: apps/bees/src/ops/op_max.c
--- OP: create
--- CODE:
#include "op_max.h"

void op_max_init(void* op) {
  op_max_t* m = (op_max_t*)op;

  io_init(&m->in0, OP_ARG_IN, IO_TYPE_FLOAT);
  io_init(&m->in1, OP_ARG_IN, IO_TYPE_FLOAT);
  io_init(&m->out, OP_OUT, IO_TYPE_FLOAT);

  op_state_super_init(m);
}

void op_max_compute(void* op) {
  op_max_t* m = (op_max_t*)op;
  float in0_val = io_get_float(&m->in0);
  float in1_val = io_get_float(&m->in1);
  float out_val = (in0_val > in1_val) ? in0_val : in1_val;
  io_set_float(&m->out, out_val);
}

--- FILE: apps/bees/src/op.h
--- OP: insert_before
--- ANCHOR: numOpClasses // dummy/count 
--- CODE:
  eOpMax,

--- FILE: apps/bees/src/op.c
--- OP: append_to_block
--- ANCHOR: op_registry[numOpClasses] = {
--- CODE:
  {
    .name = "MAX",
    .size = sizeof(op_max_t),
    .init = &op_max_init,
    .compute = &op_max_compute,
    .deinit = NULL
  }

--- FILE: apps/bees/src/op_derived.h
--- OP: insert_after
--- ANCHOR: #include "ops/op_linlin.h"
--- CODE:
#include "ops/op_max.h"

--- FILE: apps/bees/config.mk
--- OP: append_to_block
--- ANCHOR: CSRCS += \
--- CODE:
	$(APP_DIR)/src/ops/op_max.c \