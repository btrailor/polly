--- FILE: apps/bees/src/op.h
--- OP: insert_before
--- ANCHOR: numOpClasses // dummy/count 
--- CODE:
  eOpMax,

--- FILE: apps/bees/src/op.h
--- OP: append_to_block
--- ANCHOR: #define NUM_USER_OP_TYPES (numOpClasses - 4)
--- CODE:
eOpMax

--- FILE: apps/bees/src/op.c
--- OP: insert_before
--- ANCHOR: eOpCkdiv,
--- CODE:
  eOpMax,

--- FILE: apps/bees/src/op.c
--- OP: append_to_block
--- ANCHOR: .size = sizeof(op_linlin_t),
    .init = &op_linlin_init,
    .deinit = NULL
  }, {
    .name = "LIST4",
    .size = sizeof(op_list4_t),
    .init = &op_list4_init,
    .deinit = NULL
  }
--- CODE:
  {
    .name = "MAX",
    .size = sizeof(op_max_t),
    .init = &op_max_init,
    .deinit = NULL
  }

--- FILE: apps/bees/src/op_derived.h
--- OP: insert_before
--- ANCHOR: #include "ops/op_mem0d.h"
--- CODE:
#include "ops/op_max.h"

--- FILE: apps/bees/config.mk
--- OP: append_to_block
--- ANCHOR: $(APP_DIR)/src/ops/op_linlin.c \
	$(APP_DIR)/src/ops/op_list4.c \
--- CODE:
	$(APP_DIR)/src/ops/op_max.c \

--- FILE: apps/bees/src/ops/op_max.h
--- OP: create
--- ANCHOR: 
--- CODE:
#ifndef _op_max_H_
#define _op_max_H_
#include "types.h"
#include "op.h"
#include "op_math.h"

typedef struct op_max_struct {
  op_t super;
  volatile io_t val;
  volatile io_t a;
  volatile io_t b;
  volatile io_t * in_val[2];
  op_out_t outs[1];
} op_max_t;

void op_max_init(void* mem);
#endif

--- FILE: apps/bees/src/ops/op_max.c
--- OP: create
--- ANCHOR: 
--- CODE:
#include "net_protected.h"
#include "op_max.h"

static void op_max_in_a(op_max_t* max, const io_t v);
static void op_max_in_b(op_max_t* max, const io_t v);
static u8* op_max_pickle(op_max_t* op, u8* dst);
static const u8* op_max_unpickle(op_max_t* op, const u8* src);

static const char* op_max_instring  = "A\0B\0      ";
static const char* op_max_outstring = "VAL\0     ";
static const char* op_max_opstring  = "MAX";

static op_in_fn op_max_in_fn[2] = { (op_in_fn)&op_max_in_a, (op_in_fn)&op_max_in_b };

void op_max_init(void* mem) {
  op_max_t* max = (op_max_t*)mem;
  max->super.numInputs = 2;
  max->super.numOutputs = 1;
  max->outs[0] = -1;
  max->super.in_fn = op_max_in_fn;
  max->super.in_val = max->in_val;
  max->super.pickle = (op_pickle_fn)(&op_max_pickle);
  max->super.unpickle = (op_unpickle_fn)(&op_max_unpickle);
  max->super.out = max->outs;
  max->super.opString = op_max_opstring;
  max->super.inString = op_max_instring;
  max->super.outString = op_max_outstring;
  max->super.type = eOpMax;
  max->in_val[0] = &(max->a);
  max->in_val[1] = &(max->b);
  max->a = 0;
  max->b = 0;
  max->val = 0;
}

static void op_max_in_a(op_max_t* max, const io_t v) {
  max->a = v;
  max->val = (max->a > max->b) ? max->a : max->b;
  net_activate(max, 0, max->val);
}

static void op_max_in_b(op_max_t* max, const io_t v) {
  max->b = v;
  max->val = (max->a > max->b) ? max->a : max->b;
  net_activate(max, 0, max->val);
}

static u8* op_max_pickle(op_max_t* op, u8* dst) {
  dst = pickle_io(op->a, dst);
  dst = pickle_io(op->b, dst);
  dst = pickle_io(op->val, dst);
  return dst;
}

static const u8* op_max_unpickle(op_max_t* op, const u8* src) {
  src = unpickle_io(src, &(op->a));
  src = unpickle_io(src, &(op->b));
  src = unpickle_io(src, &(op->val));
  return src;
}