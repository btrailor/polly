--- FILE: apps/bees/src/ops/op_max.h
--- OP: create
--- ANCHOR:
--- CODE:
#ifndef _OP_MAX_H_
#define _OP_MAX_H_

#include "m_pd.h"
#include "operator.h"

typedef struct op_max_struct {
  operator_t super;
  // Add any state variables here if necessary
} op_max_t;

void op_max_init(void* x);

#endif // _OP_MAX_H_

--- FILE: apps/bees/src/ops/op_max.c
--- OP: create
--- ANCHOR:
--- CODE:
#include "m_pd.h"
#include "op_max.h"

void op_max_init(void* x) {
  op_max_t* self = (op_max_t*)x;
  // Initialize any state variables here if necessary
}

t_int* op_max_perform(t_int* w) {
  op_max_t* self = (op_max_t*)(w[1]);
  t_float* in1 = (t_float*)(w[2]);
  t_float* in2 = (t_float*)(w[3]);
  t_float* out = (t_float*)(w[4]);

  *out = (*in1 > *in2) ? *in1 : *in2;

  return w + 5;
}

void op_max_dsp(op_max_t* self, t_signal** sp) {
  dsp_add(op_max_perform, 4, self, sp[0]->s_vec, sp[1]->s_vec, sp[2]->s_vec);
}

void* op_max_new(t_symbol* s, int argc, t_atom* argv) {
  op_max_t* x = (op_max_t*)pd_new(op_max_class);
  outlet_new(&x->super.super, &s_signal);
  inlet_new(&x->super.super, &s_signal);
  return (void*)x;
}

void op_max_free(op_max_t* x) {}

static t_class* op_max_class;

void setup_op0x23max(void) {
  op_max_class = class_new(gensym("op_max"), 
                            (t_newmethod)op_max_new, 
                            (t_method)op_max_free, 
                            sizeof(op_max_t), 
                            CLASS_DEFAULT, 
                            A_GIMME, 0);
  class_addmethod(op_max_class, (t_method)op_max_dsp, gensym("dsp"), A_CANT, 0);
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
    .deinit = NULL
  }

--- FILE: apps/bees/src/op_derived.h
--- OP: insert_after
--- ANCHOR: #include "ops/op_linlin.h"
--- CODE:
#include "ops/op_max.h"

--- FILE: apps/bees/config.mk
--- OP: append_to_block
--- ANCHOR: CSRCS +=
--- CODE:
	$(APP_DIR)/src/ops/op_max.c \