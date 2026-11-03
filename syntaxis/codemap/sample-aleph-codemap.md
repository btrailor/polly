# Codemap: aleph

Generated: 2026-08-11T02:15:47Z
Root: `/Users/brettgershon/aleph`

## 1. Overview

**Total source files:** 1244

**By extension:**

```
 640 h
 576 c
  10 sh
   6 cpp
   5 hpp
   4 s
   3 py
```

## 2. Module Map

Source file counts by directory (top 2 levels):

```
apps/bees/                               227 files
apps/mix/                                11 files
apps/picolisp/                           27 files
avr32/src/                               84 files
avr32/startup/                           3 files
bfin_lib/src/                            38 files
bfin_lib_block/src/                      24 files
common/                                  7 files
development/docs/                        1 files
development/malloc_optimization/         6 files
development/optimization/                4 files
development/scripts/                     1 files
development/testing/                     1 files
dsp/                                     65 files
dsp/null/                                9 files
install.sh/                              1 files
libavr32/conf/                           19 files
libavr32/src/                            91 files
libavr32/test/                           7 files
modules/acid/                            12 files
modules/analyser/                        5 files
modules/dacs/                            4 files
modules/dsyn/                            8 files
modules/fmsynth/                         4 files
modules/grains/                          11 files
modules/lines/                           7 files
modules/mix/                             4 files
modules/monosynth/                       4 files
modules/pitch_shift/                     4 files
modules/tape/                            4 files
modules/varilines/                       5 files
modules/voder/                           5 files
modules/waves/                           11 files
modules_block/rawsc/                     7 files
utils/                                   2 files
utils/aleph-com/                         2 files
utils/avr32_blank/                       17 files
utils/avr32_boot/                        105 files
utils/avr32_sim/                         98 files
utils/avr8/                              130 files
utils/beekeep/                           43 files
utils/beekeep_juce/                      15 files
utils/bfin_pd/                           27 files
utils/bfin_sim/                          44 files
utils/bintool/                           1 files
utils/bmp/                               3 files
utils/i2c-repeater/                      3 files
utils/pd/                                28 files
utils/prototypes/                        1 files
utils/serial-com-proto/                  2 files
utils/tabletool/                         2 files
```

Files in small directories (≤ 15 source files):

```
apps/bees/ (227 files)
apps/mix/ (11): app_mix.c, app_timers.c, app_timers.h, ctl.c, ctl.h, handler.c, handler.h, render.c, render.h, scaler.c, scaler.h
apps/picolisp/ (27 files)
avr32/src/ (84 files)
avr32/startup/ (3): startup.S, trampoline.S, trampoline.h
bfin_lib/src/ (38 files)
bfin_lib_block/src/ (24 files)
common/ (7): buffer_common.h, fract32_emu.c, fract32_emu.h, module_common.h, param_common.h, protocol.h, types.h
development/docs/ (1): reorganize-docs.sh
development/malloc_optimization/ (6): dynamic_flash_buffer 2.c, dynamic_flash_buffer 2.h, dynamic_network 2.c, dynamic_network 2.h, flash_bees_dynamic_integration 2.c, malloc_optimization_test 2.c
development/optimization/ (4): graphics_memory_optimization 2.c, graphics_memory_optimization 2.h, net_optimization 2.c, net_optimization 2.h
development/scripts/ (1): find_output_changes.sh
development/testing/ (1): graphics_memory_test 2.c
dsp/ (65 files)
dsp/null/ (9): audio.c, audio.h, fract.h, fract_math.h, main.c, mono_fm.c, tape.c, ui.c, ui.h
install.sh/ (1): install.sh
libavr32/conf/ (19 files)
libavr32/src/ (91 files)
libavr32/test/ (7): compiler.h, conf_tc_irq.h, print_funcs.h, test_arp.c, test_midi_common.c, test_notes.c, test_random.c
modules/acid/ (12): acid.c, acid.h, dsyn_voice.c, dsyn_voice.h, module_custom.h, monosynth_voice.c, monosynth_voice.h, noise_acid.c, noise_acid.h, param_desc.c, params.c, params.h
modules/analyser/ (5): analyser.c, module_custom.h, params.c, params.h, soft_clip.c
modules/dacs/ (4): dacs.c, module_custom.h, params.c, params.h
modules/dsyn/ (8): dsyn.c, dsyn.h, module_custom.h, noise_dsyn.c, noise_dsyn.h, param_desc.c, params.c, params.h
modules/fmsynth/ (4): fmsynth.c, module_custom.h, params.c, params.h
modules/grains/ (11): example_server.c, fract32_jack.c, jack_pitch_tracker.c, main.c, types.h, fract32_jack.h, grains.c, module_custom.h, params.c, params.h, test-jack-client.sh
modules/lines/ (7): delayFadeN.c, delayFadeN.h, lines.c, module_custom.h, param_set.c, params.c, params.h
modules/mix/ (4): mix.c, module_custom.h, params.c, params.h
modules/monosynth/ (4): module_custom.h, monosynth.c, params.c, params.h
modules/pitch_shift/ (4): dacs.c, module_custom.h, params.c, params.h
modules/tape/ (4): module_custom.h, params.c, params.h, tape.c
modules/varilines/ (5): lines.c, module_custom.h, param_set.c, params.c, params.h
modules/voder/ (5): module_custom.h, params.c, params.h, polyblep-test.c, voder.c
modules/waves/ (11): module_custom.h, osc_waves.c, osc_waves.h, param_set.c, params.c, params.h, slew.h, svf_waves.c, svf_waves.h, waves.c, wavtab_data_inc.c
modules_block/rawsc/ (7): module.c, module_custom.h, osc.c, osc.h, params.c, params.h, sine_table_inc.c
utils/ (2): batch_convert_scenes.sh, convert_scenes.sh
utils/aleph-com/ (2): a.sh, aleph-com.py
utils/avr32_blank/ (17 files)
utils/avr32_boot/ (105 files)
utils/avr32_sim/ (98 files)
utils/avr8/ (130 files)
utils/beekeep/ (43 files)
utils/beekeep_juce/ (15): ConnectorComponent.cpp, ConnectorComponent.h, GfxUtil.cpp, GfxUtil.h, GraphEditorComponent.cpp, GraphEditorComponent.h, Main.cpp, OpComponent.cpp, OpComponent.h, OpGraph.cpp, OpGraph.h, app_beekeep.c, files.c, flash_beekeep.c, handler.c
utils/bfin_pd/ (27 files)
utils/bfin_sim/ (44 files)
utils/bintool/ (1): bintool.c
utils/bmp/ (3): aleph_bmp_region.c, xpm_convert.c, xpm_read.c
utils/i2c-repeater/ (3): i2c-repeater.c, twi.c, twi.h
utils/pd/ (28 files)
utils/prototypes/ (1): opPoolProto.c
utils/serial-com-proto/ (2): module-hotswap.c, prototype.c
utils/tabletool/ (2): main.c, tables.c
```

## 3. Export Surfaces (function signatures from headers)

```
[apps/bees/src/module_no.h] const char* get_module_name(void)
[apps/bees/src/module_no.h] const u16 get_module_minor_version(void)
[apps/bees/src/module_no.h] const u16 get_module_major_version(void)
[apps/bees/src/module_no.h] u16 get_(void)
[apps/bees/src/module_no.h] ParamHandle getParam(u16 idx)
[apps/bees/src/module_no.h] ParamHandle* getParamPointer(u16 idx)
[apps/bees/src/module_no.h] ParamHandle** getParamArrayPointer(void)
[apps/bees/src/module_no.h] void setNumParams(u16 num)
[apps/bees/src/module_no.h] void setModuleName(const char* name)
[apps/bees/src/module_no.h] void setModuleVersionMajor(u16 v)
[apps/bees/src/module_no.h] void setModuleVersionMinor(u16 v)
[apps/bees/src/module_no.h] u8 sbxCallback(const f32*, f32*)
[apps/bees/src/module_no.h] u8 sbxInit(void)
[apps/bees/src/module_no.h] u8 sbxDeinit(void)
[apps/bees/src/net.h] s16 net_add_op_at(op_id_t opId, int opIdx)
[apps/bees/src/net.h] void net_print(void)
[apps/bees/src/net_monome.h] void net_monome_init(op_monome_t *op_monome, void *op)
[apps/bees/src/net_poll.h] void net_poll_handler(s32 data)
[apps/bees/src/op_pool.h] void initBigMemPool (void)
[apps/bees/src/op_pool.h] u8* allocBigOp(void)
[apps/bees/src/op_pool.h] void initMediumMemPool (void)
[apps/bees/src/op_pool.h] u8* allocMediumOp(void)
[apps/bees/src/op_pool.h] void initSmallMemPool (void)
[apps/bees/src/op_pool.h] u8* allocSmallOp(void)
[apps/bees/src/op_pool.h] int freeBigOp(u8* region)
[apps/bees/src/op_pool.h] int freeMediumOp(u8* region)
[apps/bees/src/op_pool.h] int freeSmallOp(u8* region)
[apps/bees/src/op_pool.h] int freeOp(u8* region)
[apps/bees/src/op_pool.h] void getPoolStats(u32* smallUsed, u32* mediumUsed, u32* bigUsed)
[apps/bees/src/op_pool.h] void printPoolUsage(void)
[apps/bees/src/ops/op_add.h] void op_add_init(void* mem)
[apps/bees/src/ops/op_bits.h] void op_bits_init(void* mem)
[apps/bees/src/ops/op_cascades.h] void op_cascades_init(void* op)
[apps/bees/src/ops/op_cascades.h] void op_cascades_deinit(void* op)
[apps/bees/src/ops/op_change.h] void op_change_init(void* mem)
[apps/bees/src/ops/op_ckdiv 2.h] void op_ckdiv_init(void* op)
[apps/bees/src/ops/op_ckdiv 2.h] void op_ckdiv_deinit(void* op)
[apps/bees/src/ops/op_ckdiv.h] void op_ckdiv_init(void* op)
[apps/bees/src/ops/op_ckdiv.h] void op_ckdiv_deinit(void* op)
[apps/bees/src/ops/op_cpu.h] void op_cpu_init(void* cpu)
[apps/bees/src/ops/op_delay.h] void op_delay_init(void* op)
[apps/bees/src/ops/op_delay.h] void op_delay_deinit(void* op)
[apps/bees/src/ops/op_div.h] void op_div_init(void* div)
[apps/bees/src/ops/op_divr.h] void op_divr_init(void* div)
[apps/bees/src/ops/op_fade.h] void op_fade_init(void* mem)
[apps/bees/src/ops/op_gate.h] void op_gate_init(void* gate)
[apps/bees/src/ops/op_harry.h] void op_harry_init(void* harry)
[apps/bees/src/ops/op_hid_word.h] void op_hid_word_init(void* op)
[apps/bees/src/ops/op_hid_word.h] void op_hid_word_deinit(void* op)
[apps/bees/src/ops/op_history.h] void op_history_init(void* history)
[apps/bees/src/ops/op_is.h] void op_is_init(void* is)
[apps/bees/src/ops/op_iter.h] void op_iter_init(void* mem)
[apps/bees/src/ops/op_kria.h] void op_kria_init(void* op)
[apps/bees/src/ops/op_kria.h] void op_kria_deinit(void* op)
[apps/bees/src/ops/op_life.h] void op_life_init(void* life)
[apps/bees/src/ops/op_life.h] void op_life_deinit(void* life)
[apps/bees/src/ops/op_life_classic.h] void op_life_classic_init(void* life)
[apps/bees/src/ops/op_life_classic.h] void op_life_classic_deinit(void* life)
[apps/bees/src/ops/op_linlin 2.h] void op_linlin_init(void* linlin)
[apps/bees/src/ops/op_linlin.h] void op_linlin_init(void* linlin)
[apps/bees/src/ops/op_list16.h] void op_list16_init(void* mem)
[apps/bees/src/ops/op_list2.h] void op_list2_init(void* mem)
[apps/bees/src/ops/op_list4 2.h] void op_list4_init(void* mem)
[apps/bees/src/ops/op_list4.h] void op_list4_init(void* mem)
[apps/bees/src/ops/op_list8.h] void op_list8_init(void* mem)
[apps/bees/src/ops/op_logic.h] void op_logic_init(void* is)
[apps/bees/src/ops/op_mem0d.h] void op_mem0d_init(void* mem)
[apps/bees/src/ops/op_mem1d.h] void op_mem1d_init(void* mem)
[apps/bees/src/ops/op_mem2d.h] void op_mem2d_init(void* mem)
[apps/bees/src/ops/op_metro.h] void op_metro_init(void* op)
[apps/bees/src/ops/op_metro.h] void op_metro_deinit(void* op)
[apps/bees/src/ops/op_midi_cc.h] void op_midi_cc_init(void* op)
[apps/bees/src/ops/op_midi_cc.h] void op_midi_cc_deinit(void* op)
[apps/bees/src/ops/op_midi_clock.h] void op_midi_clock_init(void* op)
[apps/bees/src/ops/op_midi_clock.h] void op_midi_clock_deinit(void* op)
[apps/bees/src/ops/op_midi_note.h] void op_midi_note_init(void* op)
[apps/bees/src/ops/op_midi_note.h] void op_midi_note_deinit(void* op)
[apps/bees/src/ops/op_midi_out_cc.h] void op_midi_out_cc_init(void* op)
[apps/bees/src/ops/op_midi_out_cc.h] void op_midi_out_cc_deinit(void* op)
[apps/bees/src/ops/op_midi_out_clock.h] void op_midi_out_clock_init(void* op)
[apps/bees/src/ops/op_midi_out_clock.h] void op_midi_out_clock_deinit(void* op)
[apps/bees/src/ops/op_midi_out_note.h] void op_midi_out_note_init(void* op)
[apps/bees/src/ops/op_midi_out_note.h] void op_midi_out_note_deinit(void* op)
[apps/bees/src/ops/op_midi_prog.h] void op_midi_prog_init(void* op)
[apps/bees/src/ops/op_midi_prog.h] void op_midi_prog_deinit(void* op)
[apps/bees/src/ops/op_mod.h] void op_mod_init(void* mod)
[apps/bees/src/ops/op_monome_arc.h] void op_marc_init(void* op)
[apps/bees/src/ops/op_monome_arc.h] void op_marc_deinit(void* op)
[apps/bees/src/ops/op_monome_grid_classic.h] void op_mgrid_classic_init(void* op)
[apps/bees/src/ops/op_monome_grid_classic.h] void op_mgrid_classic_deinit(void* op)
[apps/bees/src/ops/op_monome_grid_raw.h] void op_mgrid_raw_init(void* op)
[apps/bees/src/ops/op_monome_grid_raw.h] void op_mgrid_raw_deinit(void* op)
[apps/bees/src/ops/op_mul.h] void op_mul_init(void* mul)
[apps/bees/src/ops/op_poly.h] void op_poly_init(void* poly)
[apps/bees/src/ops/op_preset.h] void op_preset_init(void* preset)
[apps/bees/src/ops/op_random.h] void op_random_init(void* mem)
[apps/bees/src/ops/op_random.h] const u8* op_random_unpickle_legacy(op_random_t* op, const u8* src)
[apps/bees/src/ops/op_serial.h] void op_serial_out (op_serial_t* op, const io_t v)
[apps/bees/src/ops/op_shl.h] void op_shl_init(void* shl)
[apps/bees/src/ops/op_shr.h] void op_shr_init(void* shr)
[apps/bees/src/ops/op_step.h] void op_step_init(void* op)
[apps/bees/src/ops/op_step.h] void op_step_deinit(void* op)
[apps/bees/src/ops/op_sub.h] void op_sub_init(void* mem)
[apps/bees/src/ops/op_ww.h] void op_ww_init(void* op)
[apps/bees/src/ops/op_ww.h] void op_ww_deinit(void* op)
[apps/bees/src/ser.h] void serial_process(s32 data)
[apps/bees/src/ser.h] void serial_init(void)
[apps/bees/src/ser.h] void op_serial_out (op_serial_t* op, io_t v)
[apps/bees/src/ser.h] void serial_putc(char c)
[apps/bees/src/ser.h] void serial_puts(const char *str)
[apps/bees/src/ser.h] void serial_framedPutc (char x)
[apps/bees/src/ser.h] void serial_debug(const char *str)
[apps/bees/src/ser.h] void proto_debug(const char *c)
[apps/bees/src/ser.h] void serial_startTx(void)
[apps/bees/src/ser.h] void serial_endTx(void)
[apps/bees/src/ser.h] char hiByte (int x)
[apps/bees/src/ser.h] char loByte (int x)
[apps/bees/src/ser.h] void serial_insDump (void)
[apps/bees/src/ser.h] void serial_paramsDump (void)
[apps/bees/src/ser.h] void serial_outVal (int addr, int data)
[apps/bees/src/ser.h] void serial_bfinProgEcho (volatile u8* buf, int len)
[apps/bees/src/ser.h] void serial_triggerParam (s16 idx, s16 data)
[apps/bees/src/ser.h] void serial_triggerIn (s16 idx, s16 data)
[apps/bees/src/ser.h] void serial_inVal (s16 idx)
[apps/bees/src/ser.h] void serial_paramVal (s16 idx)
[apps/bees/src/ser.h] void serial_storePreset (s16 idx)
[apps/bees/src/ser.h] void serial_recallPreset (s16 idx)
[apps/bees/src/ser.h] s16 charsToS16 (char hi, char lo)
[apps/bees/src/ser.h] void serial_bfinProgStart(void)
[apps/bees/src/ser.h] void serial_bfinHexChunk(char* c, int len)
[apps/bees/src/ser.h] void serial_bfinDscChunk(char* c, int len)
[apps/bees/src/ser.h] void serial_bfinProgEnd(void)
[apps/bees/src/ser.h] void processMessage (char* c, int len)
[apps/bees/src/ser.h] void recv_char (char c)
[apps/bees/src/ser.h] void serial_disconnect (s16 idx)
[apps/bees/src/ser.h] void serial_deleteOp (s16 idx)
[apps/bees/src/ser.h] void serial_newOp (s16 opType, s16 opIdx)
[apps/bees/src/ser.h] void serial_connect (s16 outIdx, s16 inIdx)
[apps/bees/src/ser.h] void serial_opDescriptionsDump (void)
[apps/bees/src/ser.h] void serial_connectionsDump (void)
[apps/bees/src/ser.h] void serial_outputsDump (void)
[apps/bees/src/ser.h] void serial_opsDump (void)
[apps/bees/src/ui.h] void ui_init(void)
[apps/bees/src/ui.h] void ui_deinit(void)
[apps/bees/src/ui.h] u8 ui_loop(void)
[apps/bees/src/ui.h] void ui_println(u8 y, const char* str)
[apps/bees/src/ui.h] u16 ui_print(u8 y, u8 x, const char* str, u8 hl)
[apps/bees/src/util.h] void uint_to_hex_ascii(char* dst, u32 src)
[apps/bees/src/util.h] u32 hex_ascii_to_uint(char* str)
[apps/mix/src/ctl.h] void ctl_toggle_mute(u32 ch)
[apps/picolisp/src/ctl.h] void ctl_toggle_mute(u32 ch)
[apps/picolisp/src/pico.h] any stringToSym(char* str)
[apps/picolisp/src/pico.h] any callLisp1 (char *fnNmae, any arg1)
[apps/picolisp/src/pico.h] int pil_main(void)
[apps/picolisp/src/pico.h] void pil_init(void)
[apps/picolisp/src/pico.h] void readLispString(char *c)
[apps/picolisp/src/pico.h] void warn_error(char* mess)
[apps/picolisp/src/pico.h] void *alloc(void*,size_t)
[apps/picolisp/src/pico.h] any apply(any,any,bool,int,cell*)
[apps/picolisp/src/pico.h] void argError(any,any) __attribute__ ((noreturn))
[apps/picolisp/src/pico.h] void atomError(any,any) __attribute__ ((noreturn))
[apps/picolisp/src/pico.h] void begString(void)
[apps/picolisp/src/pico.h] any boxSubr(fun)
[apps/picolisp/src/pico.h] void brkLoad(any)
[apps/picolisp/src/pico.h] int bufNum(char[BITS/2],long)
[apps/picolisp/src/pico.h] int bufSize(any)
[apps/picolisp/src/pico.h] void bufString(any,char*)
[apps/picolisp/src/pico.h] void bye(int) __attribute__ ((noreturn))
[apps/picolisp/src/pico.h] void pairError(any,any) __attribute__ ((noreturn))
[apps/picolisp/src/pico.h] any circ(any)
[apps/picolisp/src/pico.h] long compare(any,any)
[apps/picolisp/src/pico.h] any cons(any,any)
[apps/picolisp/src/pico.h] any consName(word,any)
[apps/picolisp/src/pico.h] any consSym(any,word)
[apps/picolisp/src/pico.h] void newline(void)
[apps/picolisp/src/pico.h] any endString(void)
[apps/picolisp/src/pico.h] bool equal(any,any)
[apps/picolisp/src/pico.h] void err(any,any,char*,...) __attribute__ ((noreturn))
[apps/picolisp/src/pico.h] any evExpr(any,any)
[apps/picolisp/src/pico.h] any evList(any)
[apps/picolisp/src/pico.h] long evNum(any,any)
[apps/picolisp/src/pico.h] any evSym(any)
[apps/picolisp/src/pico.h] void execError(char*) __attribute__ ((noreturn))
[apps/picolisp/src/pico.h] int firstByte(any)
[apps/picolisp/src/pico.h] any get(any,any)
[apps/picolisp/src/pico.h] int getByte(int*,word*,any*)
[apps/picolisp/src/pico.h] int getByte1(int*,word*,any*)
[apps/picolisp/src/pico.h] void getStdin(void)
[apps/picolisp/src/pico.h] void giveup(char*) __attribute__ ((noreturn))
[apps/picolisp/src/pico.h] void heapAlloc(void)
[apps/picolisp/src/pico.h] void initSymbols(void)
[apps/picolisp/src/pico.h] any intern(any,any[2])
[apps/picolisp/src/pico.h] bool isBlank(any)
[apps/picolisp/src/pico.h] any isIntern(any,any[2])
[apps/picolisp/src/pico.h] void lstError(any,any) __attribute__ ((noreturn))
[apps/picolisp/src/pico.h] any load(int,any)
[apps/picolisp/src/pico.h] any loadAll(void)
[apps/picolisp/src/pico.h] any method(any)
[apps/picolisp/src/pico.h] any mkChar(int)
[apps/picolisp/src/pico.h] any mkChar2(int,int)
[apps/picolisp/src/pico.h] any mkSym(byte*)
[apps/picolisp/src/pico.h] any mkStr(char*)
[apps/picolisp/src/pico.h] any mkTxt(int)
[apps/picolisp/src/pico.h] any name(any)
[apps/picolisp/src/pico.h] int numBytes(any)
[apps/picolisp/src/pico.h] void numError(any,any) __attribute__ ((noreturn))
[apps/picolisp/src/pico.h] any numToSym(any,int,int,int)
[apps/picolisp/src/pico.h] void outName(any)
[apps/picolisp/src/pico.h] void outNum(long)
[apps/picolisp/src/pico.h] void outString(char*)
[apps/picolisp/src/pico.h] void pack(any,int*,word*,any*,cell*)
[apps/picolisp/src/pico.h] int pathSize(any)
[apps/picolisp/src/pico.h] void pathString(any,char*)
[apps/picolisp/src/pico.h] any popSym(int,word,any,cell*)
[apps/picolisp/src/pico.h] void prin(any)
[apps/picolisp/src/pico.h] void print_pl(any)
[apps/picolisp/src/pico.h] void protError(any,any) __attribute__ ((noreturn))
[apps/picolisp/src/pico.h] void put(any,any,any)
[apps/picolisp/src/pico.h] void putByte(int,int*,word*,any*,cell*)
[apps/picolisp/src/pico.h] void putByte0(int*,word*,any*)
[apps/picolisp/src/pico.h] void putByte1(int,int*,word*,any*)
[apps/picolisp/src/pico.h] void putStdout(int)
[apps/picolisp/src/pico.h] any read1(int)
[apps/picolisp/src/pico.h] int secondByte(any)
[apps/picolisp/src/pico.h] void space(void)
[apps/picolisp/src/pico.h] int symBytes(any)
[apps/picolisp/src/pico.h] void symError(any,any) __attribute__ ((noreturn))
[apps/picolisp/src/pico.h] any symToNum(any,int,int,int)
[apps/picolisp/src/pico.h] void undefined(any,any)
[apps/picolisp/src/pico.h] void unintern(any,any[2])
[apps/picolisp/src/pico.h] void unwind (catchFrame*)
[apps/picolisp/src/pico.h] void varError(any,any) __attribute__ ((noreturn))
[apps/picolisp/src/pico.h] long xNum(any,any)
[apps/picolisp/src/pico.h] any xSym(any)
[apps/picolisp/src/pico.h] any doAbs(any)
[apps/picolisp/src/pico.h] any doAdd(any)
[apps/picolisp/src/pico.h] any doAll(any)
[apps/picolisp/src/pico.h] any doAnd(any)
[apps/picolisp/src/pico.h] any doAny(any)
[apps/picolisp/src/pico.h] any doAppend(any)
[apps/picolisp/src/pico.h] any doApply(any)
[apps/picolisp/src/pico.h] any doArg(any)
[apps/picolisp/src/pico.h] any doArgs(any)
[apps/picolisp/src/pico.h] any doArgv(any)
[apps/picolisp/src/pico.h] any doArrow(any)
[apps/picolisp/src/pico.h] any doAsoq(any)
[apps/picolisp/src/pico.h] any doAs(any)
[apps/picolisp/src/pico.h] any doAssoc(any)
[apps/picolisp/src/pico.h] any doAt(any)
[apps/picolisp/src/pico.h] any doAtom(any)
[apps/picolisp/src/pico.h] any doBind(any)
[apps/picolisp/src/pico.h] any doBitAnd(any)
[apps/picolisp/src/pico.h] any doBitOr(any)
[apps/picolisp/src/pico.h] any doBitQ(any)
[apps/picolisp/src/pico.h] any doBitXor(any)
[apps/picolisp/src/pico.h] any doBool(any)
[apps/picolisp/src/pico.h] any doBox(any)
[apps/picolisp/src/pico.h] any doBoxQ(any)
[apps/picolisp/src/pico.h] any doBreak(any)
[apps/picolisp/src/pico.h] any doBy(any)
[apps/picolisp/src/pico.h] any doBye(any) __attribute__ ((noreturn))
[apps/picolisp/src/pico.h] any doCaaar(any)
[apps/picolisp/src/pico.h] any doCaadr(any)
[apps/picolisp/src/pico.h] any doCaar(any)
[apps/picolisp/src/pico.h] any doCadar(any)
[apps/picolisp/src/pico.h] any doCadddr(any)
[apps/picolisp/src/pico.h] any doCaddr(any)
[apps/picolisp/src/pico.h] any doCadr(any)
[apps/picolisp/src/pico.h] any doCar(any)
[apps/picolisp/src/pico.h] any doCase(any)
[apps/picolisp/src/pico.h] any doCasq(any)
[apps/picolisp/src/pico.h] any doCatch(any)
[apps/picolisp/src/pico.h] any doCdaar(any)
[apps/picolisp/src/pico.h] any doCdadr(any)
[apps/picolisp/src/pico.h] any doCdar(any)
[apps/picolisp/src/pico.h] any doCddar(any)
[apps/picolisp/src/pico.h] any doCddddr(any)
[apps/picolisp/src/pico.h] any doCdddr(any)
[apps/picolisp/src/pico.h] any doCddr(any)
[apps/picolisp/src/pico.h] any doCdr(any)
[apps/picolisp/src/pico.h] any doChain(any)
[apps/picolisp/src/pico.h] any doChar(any)
[apps/picolisp/src/pico.h] any doChop(any)
[apps/picolisp/src/pico.h] any doCirc(any)
[apps/picolisp/src/pico.h] any doCircQ(any)
[apps/picolisp/src/pico.h] any doClip(any)
[apps/picolisp/src/pico.h] any doCmd(any)
[apps/picolisp/src/pico.h] any doCnt(any)
[apps/picolisp/src/pico.h] any doCol(any)
[apps/picolisp/src/pico.h] any doCon(any)
[apps/picolisp/src/pico.h] any doConc(any)
[apps/picolisp/src/pico.h] any doCond(any)
[apps/picolisp/src/pico.h] any doCons(any)
[apps/picolisp/src/pico.h] any doCopy(any)
[apps/picolisp/src/pico.h] any doCut(any)
[apps/picolisp/src/pico.h] any doDate(any)
[apps/picolisp/src/pico.h] any doDe(any)
[apps/picolisp/src/pico.h] any doDec(any)
[apps/picolisp/src/pico.h] any doDef(any)
[apps/picolisp/src/pico.h] any doDefault(any)
[apps/picolisp/src/pico.h] any doDel(any)
[apps/picolisp/src/pico.h] any doDelete(any)
[apps/picolisp/src/pico.h] any doDelq(any)
[apps/picolisp/src/pico.h] any doDiff(any)
[apps/picolisp/src/pico.h] any doDiv(any)
[apps/picolisp/src/pico.h] any doDm(any)
[apps/picolisp/src/pico.h] any doDo(any)
[apps/picolisp/src/pico.h] any doE(any)
[apps/picolisp/src/pico.h] any doEnv(any)
[apps/picolisp/src/pico.h] any doEof(any)
[apps/picolisp/src/pico.h] any doEol(any)
[apps/picolisp/src/pico.h] any doEq(any)
[apps/picolisp/src/pico.h] any doEq0(any)
[apps/picolisp/src/pico.h] any doEqT(any)
[apps/picolisp/src/pico.h] any doEqual(any)
[apps/picolisp/src/pico.h] any doEval(any)
[apps/picolisp/src/pico.h] any doExtra(any)
[apps/picolisp/src/pico.h] any doExtract(any)
[apps/picolisp/src/pico.h] any doFifo(any)
[apps/picolisp/src/pico.h] any doFill(any)
[apps/picolisp/src/pico.h] any doFilter(any)
[apps/picolisp/src/pico.h] any doFin(any)
[apps/picolisp/src/pico.h] any doFinally(any)
[apps/picolisp/src/pico.h] any doFind(any)
[apps/picolisp/src/pico.h] any doFish(any)
[apps/picolisp/src/pico.h] any doFlgQ(any)
[apps/picolisp/src/pico.h] any doFlip(any)
[apps/picolisp/src/pico.h] any doFlush(any)
[apps/picolisp/src/pico.h] any doFold(any)
[apps/picolisp/src/pico.h] any doFor(any)
[apps/picolisp/src/pico.h] any doFormat(any)
[apps/picolisp/src/pico.h] any doFrom(any)
[apps/picolisp/src/pico.h] any doFull(any)
[apps/picolisp/src/pico.h] any doFully(any)
[apps/picolisp/src/pico.h] any doFunQ(any)
[apps/picolisp/src/pico.h] any doGc(any)
[apps/picolisp/src/pico.h] any doGe(any)
[apps/picolisp/src/pico.h] any doGe0(any)
[apps/picolisp/src/pico.h] any doGet(any)
[apps/picolisp/src/pico.h] any doGetl(any)
[apps/picolisp/src/pico.h] any doGlue(any)
[apps/picolisp/src/pico.h] any doGt(any)
[apps/picolisp/src/pico.h] any doGt0(any)
[apps/picolisp/src/pico.h] any doHead(any)
[apps/picolisp/src/pico.h] any doHeap(any)
[apps/picolisp/src/pico.h] any doHide(any)
[apps/picolisp/src/pico.h] any doIdx(any)
[apps/picolisp/src/pico.h] any doIf(any)
[apps/picolisp/src/pico.h] any doIf2(any)
[apps/picolisp/src/pico.h] any doIfn(any)
[apps/picolisp/src/pico.h] any doIn(any)
[apps/picolisp/src/pico.h] any doInc(any)
[apps/picolisp/src/pico.h] any doIndex(any)
[apps/picolisp/src/pico.h] any doIntern(any)
[apps/picolisp/src/pico.h] any doIsa(any)
[apps/picolisp/src/pico.h] any doJob(any)
[apps/picolisp/src/pico.h] any doLast(any)
[apps/picolisp/src/pico.h] any doLe(any)
[apps/picolisp/src/pico.h] any doLe0(any)
[apps/picolisp/src/pico.h] any doLength(any)
[apps/picolisp/src/pico.h] any doLet(any)
[apps/picolisp/src/pico.h] any doLetQ(any)
[apps/picolisp/src/pico.h] any doLine(any)
[apps/picolisp/src/pico.h] any doLink(any)
[apps/picolisp/src/pico.h] any doList(any)
[apps/picolisp/src/pico.h] any doLit(any)
[apps/picolisp/src/pico.h] any doLstQ(any)
[apps/picolisp/src/pico.h] any doLoad(any)
[apps/picolisp/src/pico.h] any doLoop(any)
[apps/picolisp/src/pico.h] any doLowQ(any)
[apps/picolisp/src/pico.h] any doLowc(any)
[apps/picolisp/src/pico.h] any doLt(any)
[apps/picolisp/src/pico.h] any doLt0(any)
[apps/picolisp/src/pico.h] any doLup(any)
[apps/picolisp/src/pico.h] any doMade(any)
[apps/picolisp/src/pico.h] any doMake(any)
[apps/picolisp/src/pico.h] any doMap(any)
[apps/picolisp/src/pico.h] any doMapc(any)
[apps/picolisp/src/pico.h] any doMapcan(any)
[apps/picolisp/src/pico.h] any doMapcar(any)
[apps/picolisp/src/pico.h] any doMapcon(any)
[apps/picolisp/src/pico.h] any doMaplist(any)
[apps/picolisp/src/pico.h] any doMaps(any)
[apps/picolisp/src/pico.h] any doMatch(any)
[apps/picolisp/src/pico.h] any doMax(any)
[apps/picolisp/src/pico.h] any doMaxi(any)
[apps/picolisp/src/pico.h] any doMember(any)
[apps/picolisp/src/pico.h] any doMemq(any)
[apps/picolisp/src/pico.h] any doMeta(any)
[apps/picolisp/src/pico.h] any doMeth(any)
[apps/picolisp/src/pico.h] any doMethod(any)
[apps/picolisp/src/pico.h] any doMin(any)
[apps/picolisp/src/pico.h] any doMini(any)
[apps/picolisp/src/pico.h] any doMix(any)
[apps/picolisp/src/pico.h] any doMmeq(any)
[apps/picolisp/src/pico.h] any doMul(any)
[apps/picolisp/src/pico.h] any doMulDiv(any)
[apps/picolisp/src/pico.h] any doName(any)
[apps/picolisp/src/pico.h] any doNand(any)
[apps/picolisp/src/pico.h] any doNEq(any)
```

## 4. Dependency Graph (module-level #includes)

Aggregated: which modules include headers from which other modules.

```
apps -> ?(aleph-mix.ldr.inc)
apps -> ?(aleph-mix.ldr_size.inc)
apps -> ?(amp_table_db.inc)
apps -> ?(amp_table_linear.inc)
apps -> ?(flashc.h)
apps -> ?(ops/op_monome.h)
apps -> ?(pages_protected.h)
apps -> ?(sd_mmc_spi.h)
apps -> ?(stddef.h)
apps -> ?(string.h)
apps -> ?(usart.h)
apps -> avr32
apps -> bfin_lib
apps -> common
apps -> dsp
apps -> libavr32
apps -> utils
avr32 -> ?(board.h)
avr32 -> ?(conf_aleph.h)
avr32 -> ?(ctrl_access.h)
avr32 -> ?(fat_custom.h)
avr32 -> ?(flashc.h)
avr32 -> ?(intc.h)
avr32 -> ?(pdca.h)
avr32 -> ?(pm.h)
avr32 -> ?(power_clocks_lib.h)
avr32 -> ?(sd_mmc_spi.h)
avr32 -> ?(smc.h)
avr32 -> ?(startup_glyph.c)
avr32 -> ?(sysclk.h)
avr32 -> ?(tc.h)
avr32 -> ?(uhc.h)
avr32 -> ?(usart.h)
avr32 -> apps
avr32 -> bfin_lib
avr32 -> common
avr32 -> dsp
avr32 -> libavr32
avr32 -> modules
bfin_lib -> ?(ccblkfn.h)
bfin_lib -> ?(sysreg.h)
bfin_lib -> apps
bfin_lib -> avr32
bfin_lib -> common
bfin_lib -> dsp
bfin_lib -> modules
bfin_lib_block -> ?(ccblkfn.h)
bfin_lib_block -> apps
bfin_lib_block -> avr32
bfin_lib_block -> bfin_lib
bfin_lib_block -> common
bfin_lib_block -> dsp
bfin_lib_block -> modules
common -> bfin_lib
common -> libavr32
development -> ?(../apps/bees/src/flash_bees.h)
development -> ?(flashc.h)
development -> ?(graphics_memory_optimization.h)
development -> ?(net_optimization.h)
development -> apps
development -> avr32
development -> common
dsp -> ?(bl_osc.c)
dsp -> ?(filters.h)
dsp -> ?(halfsine_1024.inc)
dsp -> ?(math.h)
dsp -> ?(sin_fr32.h)
dsp -> ?(stdio.h)
dsp -> apps
dsp -> avr32
dsp -> bfin_lib
dsp -> bfin_lib_block
dsp -> common
libavr32 -> ?(arp.c)
libavr32 -> ?(board.h)
libavr32 -> ?(euclidean/data.c)
libavr32 -> ?(euclidean/euclidean.c)
libavr32 -> ?(intc.h)
libavr32 -> ?(interrupt.h)
libavr32 -> ?(midi_common.c)
libavr32 -> ?(notes.c)
libavr32 -> ?(random.c)
libavr32 -> ?(sd_mmc_spi.h)
libavr32 -> ?(tc.h)
libavr32 -> ?(uhc.h)
libavr32 -> ?(uhd.h)
libavr32 -> ?(uhi.h)
libavr32 -> ?(unity.h)
libavr32 -> ?(usart.h)
libavr32 -> ?(usb_protocol.h)
libavr32 -> ?(usb_protocol_cdc.h)
libavr32 -> ?(usb_protocol_hid.h)
libavr32 -> ?(util.c)
libavr32 -> apps
libavr32 -> avr32
libavr32 -> bfin_lib
libavr32 -> common
libavr32 -> dsp
libavr32 -> utils
modules -> ?(env_int.h)
modules -> ?(lo/lo.h)
modules -> ?(param_set.c)
modules -> ?(wavtab_data_inc.c)
modules -> bfin_lib
modules -> bfin_lib_block
modules -> common
modules -> dsp
modules -> libavr32
modules_block -> ?(sine_table_inc.c)
modules_block -> bfin_lib
modules_block -> bfin_lib_block
modules_block -> common
modules_block -> dsp
modules_block -> modules
utils -> ?(../../../../Common/Common.h)
utils -> ?(../../../Common/Common.h)
utils -> ?(../../Common/Common.h)
utils -> ?(../../Core/StdDescriptors.h)
utils -> ?(../../Core/USBMode.h)
utils -> ?(../../Misc/TerminalCodes.h)
utils -> ?(../../USB.h)
utils -> ?(../Common/AndroidAccessoryClassCommon.h)
utils -> ?(../Common/AudioClassCommon.h)
utils -> ?(../Common/CDCClassCommon.h)
utils -> ?(../Common/Common.h)
utils -> ?(../Common/HIDClassCommon.h)
utils -> ?(../Common/MIDIClassCommon.h)
utils -> ?(../Common/MassStorageClassCommon.h)
utils -> ?(../Common/PrinterClassCommon.h)
utils -> ?(../Common/RNDISClassCommon.h)
utils -> ?(../Common/StillImageClassCommon.h)
utils -> ?(../Core/USBMode.h)
utils -> ?(../Device.h)
utils -> ?(../DeviceStandardReq.h)
utils -> ?(../Endpoint.h)
utils -> ?(../EndpointStream.h)
utils -> ?(../Events.h)
utils -> ?(../Host.h)
utils -> ?(../HostStandardReq.h)
utils -> ?(../JuceLibraryCode/JuceHeader.h)
utils -> ?(../OTG.h)
utils -> ?(../Pipe.h)
utils -> ?(../PipeStream.h)
utils -> ?(../Serial.h)
utils -> ?(../StdDescriptors.h)
utils -> ?(../TWI.h)
utils -> ?(../USBController.h)
utils -> ?(../USBInterrupt.h)
utils -> ?(../USBMode.h)
utils -> ?(../USBTask.h)
utils -> ?(Python.h)
utils -> ?(Template/Template_Endpoint_Control_R.c)
utils -> ?(Template/Template_Endpoint_Control_W.c)
utils -> ?(Template/Template_Endpoint_RW.c)
utils -> ?(Template/Template_Pipe_RW.c)
utils -> ?(UC3/ClockManagement.h)
utils -> ?(UC3/Device_UC3.h)
utils -> ?(UC3/EndpointStream_UC3.h)
utils -> ?(UC3/Endpoint_UC3.h)
utils -> ?(UC3/Host_UC3.h)
utils -> ?(UC3/InterruptManagement.h)
utils -> ?(UC3/PipeStream_UC3.h)
utils -> ?(UC3/Pipe_UC3.h)
utils -> ?(UC3/USBController_UC3.h)
utils -> ?(UC3/USBInterrupt_UC3.h)
utils -> ?(XMEGA/ClockManagement.h)
utils -> ?(XMEGA/Device_XMEGA.h)
utils -> ?(XMEGA/EndpointStream_XMEGA.h)
utils -> ?(XMEGA/Endpoint_XMEGA.h)
utils -> ?(XMEGA/SPI_XMEGA.h)
utils -> ?(XMEGA/SerialSPI_XMEGA.h)
utils -> ?(XMEGA/Serial_XMEGA.h)
utils -> ?(XMEGA/TWI_XMEGA.h)
utils -> ?(XMEGA/USBController_XMEGA.h)
utils -> ?(XMEGA/USBInterrupt_XMEGA.h)
utils -> ?(aleph_hebrew.xpm)
utils -> ?(board.h)
utils -> ?(ccblkfn.h)
utils -> ?(conf_aleph.h)
utils -> ?(ctrl_access.h)
utils -> ?(eic.h)
utils -> ?(fat_custom.h)
utils -> ?(flashc.h)
utils -> ?(getopt.h)
utils -> ?(inc/aleph_font_array.inc)
utils -> ?(inc/aleph_font_headers.inc)
utils -> ?(inc/aleph_font_names.inc)
utils -> ?(intc.h)
utils -> ?(interrupt.h)
utils -> ?(jansson.h)
utils -> ?(lo/lo.h)
utils -> ?(m_pd.h)
utils -> ?(math.h)
utils -> ?(op_mul.c)
utils -> ?(pdca.h)
utils -> ?(pm.h)
utils -> ?(power_clocks_lib.h)
utils -> ?(scaler_amp_rep.dat_le.inc)
utils -> ?(scaler_amp_val.dat_le.inc)
utils -> ?(scaler_integrator_rep.dat_le.inc)
```

Per-file includes (key directories only):

```
  apps/bees/src/app_bees.h: util.h
  apps/bees/src/app_timers.h: timers.h,types.h,util.h
  apps/bees/src/dynamic_flash_buffer.h: types.h
  apps/bees/src/dynamic_network.h: types.h
  apps/bees/src/files.h: types.h,util.h
  apps/bees/src/flash_bees.h: param_scaler.h,scene.h,util.h
  apps/bees/src/handler.h: app.h,op_math.h,types.h,util.h
  apps/bees/src/module_no.h: param.h,types.h,util.h
  apps/bees/src/net.h: op.h,op_math.h,param_common.h,types.h,util.h
  apps/bees/src/net_hid.h: types.h,util.h
  apps/bees/src/net_midi.h: midi.h,midi_common.h,types.h,util.h
  apps/bees/src/net_monome.h: monome.h,op_math.h,ops/op_monome.h,types.h
  apps/bees/src/net_poll.h: types.h
  apps/bees/src/net_protected.h: dynamic_network.h,module_common.h,net.h,op.h,op_derived.h,param_scaler.h,types.h,util.h
  apps/bees/src/op.h: op_math.h,types.h,util.h
  apps/bees/src/op_derived.h: ops/op_accum.h,ops/op_adc.h,ops/op_add.h,ops/op_bars.h,ops/op_bars8.h,ops/op_bignum.h,ops/op_bits.h,ops/op_cascades.h,ops/op_change.h,ops/op_ckdiv.h,ops/op_cpu.h,ops/op_delay.h,ops/op_div.h,ops/op_divr.h,ops/op_enc.h,ops/op_fade.h,ops/op_gate.h,ops/op_harry.h,ops/op_hid_word.h,ops/op_history.h,ops/op_is.h,ops/op_iter.h,ops/op_kria.h,ops/op_life_classic.h,ops/op_linlin.h,ops/op_list16.h,ops/op_list2.h,ops/op_list4.h,ops/op_list8.h,ops/op_logic.h,ops/op_maginc.h,ops/op_mem0d.h,ops/op_mem1d.h,ops/op_mem2d.h,ops/op_metro.h,ops/op_midi_cc.h,ops/op_midi_clock.h,ops/op_midi_note.h,ops/op_midi_out_cc.h,ops/op_midi_out_clock.h,ops/op_midi_out_note.h,ops/op_midi_prog.h,ops/op_mod.h,ops/op_monome_arc.h,ops/op_monome_grid_classic.h,ops/op_monome_grid_raw.h,ops/op_mul.h,ops/op_param.h,ops/op_poly.h,ops/op_preset.h,ops/op_random.h,ops/op_route.h,ops/op_route16.h,ops/op_route8.h,ops/op_screen.h,ops/op_serial.h,ops/op_shl.h,ops/op_shr.h,ops/op_split.h,ops/op_split4.h,ops/op_step.h,ops/op_sub.h,ops/op_sw.h,ops/op_thresh.h,ops/op_timer.h,ops/op_tog.h,ops/op_ww.h
  apps/bees/src/op_gfx.h: types.h
  apps/bees/src/op_math.h: fix.h,pickle.h,types.h
  apps/bees/src/op_pool.h: types.h
  apps/bees/src/ops/op_accum.h: op.h,op_math.h,types.h
  apps/bees/src/ops/op_adc.h: op.h,op_math.h,types.h
  apps/bees/src/ops/op_add.h: op.h,op_math.h,types.h
  apps/bees/src/ops/op_bars.h: net_poll.h,op.h,op_math.h,region.h,timers.h,types.h
  apps/bees/src/ops/op_bars8.h: net_poll.h,op.h,op_math.h,region.h,timers.h,types.h
  apps/bees/src/ops/op_bignum.h: net_poll.h,op.h,op_math.h,region.h,timers.h,types.h
  apps/bees/src/ops/op_bits.h: op.h,op_math.h,types.h
  apps/bees/src/ops/op_cascades.h: net_monome.h,op.h,op_math.h,types.h
  apps/bees/src/ops/op_change.h: op.h,op_math.h,types.h
  apps/bees/src/ops/op_ckdiv 2.h: net_poll.h,op.h,op_math.h,timers.h,types.h
  apps/bees/src/ops/op_ckdiv.h: net_poll.h,op.h,op_math.h,timers.h,types.h
  apps/bees/src/ops/op_cpu.h: op.h,op_math.h,types.h
  apps/bees/src/ops/op_delay.h: net_poll.h,op.h,op_math.h,timers.h,types.h
  apps/bees/src/ops/op_div.h: op.h,op_math.h,types.h
  apps/bees/src/ops/op_divr.h: op.h,op_math.h,types.h
  apps/bees/src/ops/op_enc.h: op.h,op_math.h,types.h
  apps/bees/src/ops/op_fade.h: op.h,op_math.h,types.h
  apps/bees/src/ops/op_gate.h: op.h,op_math.h,types.h
  apps/bees/src/ops/op_harry.h: op.h,op_math.h,types.h
  apps/bees/src/ops/op_hid_word.h: net_hid.h
  apps/bees/src/ops/op_history.h: op.h,op_math.h,types.h
  apps/bees/src/ops/op_is.h: op.h,op_math.h,types.h
  apps/bees/src/ops/op_iter.h: op.h,op_math.h,types.h
  apps/bees/src/ops/op_kria.h: net_monome.h,net_poll.h,op.h,op_math.h,types.h
  apps/bees/src/ops/op_life.h: net_monome.h,op.h,op_math.h,types.h
  apps/bees/src/ops/op_life_classic.h: net_monome.h,op.h,op_math.h,types.h
  apps/bees/src/ops/op_linlin 2.h: op.h,op_math.h,types.h
  apps/bees/src/ops/op_linlin.h: op.h,op_math.h,types.h
  apps/bees/src/ops/op_list16.h: op.h,op_math.h,types.h
  apps/bees/src/ops/op_list2.h: op.h,op_math.h,types.h
  apps/bees/src/ops/op_list4 2.h: op.h,op_math.h,types.h
  apps/bees/src/ops/op_list4.h: op.h,op_math.h,types.h
  apps/bees/src/ops/op_list8.h: op.h,op_math.h,types.h
  apps/bees/src/ops/op_logic.h: op.h,op_math.h,types.h
  apps/bees/src/ops/op_maginc.h: op.h,op_math.h,types.h
  apps/bees/src/ops/op_mem0d.h: op.h,op_math.h,types.h
  apps/bees/src/ops/op_mem1d.h: op.h,op_math.h,types.h
  apps/bees/src/ops/op_mem2d.h: op.h,op_math.h,types.h
  apps/bees/src/ops/op_metro.h: net_poll.h,op.h,op_math.h,timers.h,types.h
  apps/bees/src/ops/op_midi_cc.h: net_midi.h
  apps/bees/src/ops/op_midi_clock.h: net_midi.h
  apps/bees/src/ops/op_midi_note.h: net_midi.h
  apps/bees/src/ops/op_midi_out_cc.h: op.h
  apps/bees/src/ops/op_midi_out_clock.h: op.h
  apps/bees/src/ops/op_midi_out_note.h: op.h
  apps/bees/src/ops/op_midi_prog.h: net_midi.h
  apps/bees/src/ops/op_mod.h: op.h,op_math.h,types.h
  apps/bees/src/ops/op_monome_arc.h: net_monome.h,op.h,op_math.h,types.h
  apps/bees/src/ops/op_monome_grid_classic.h: net_monome.h,op.h,op_math.h,types.h
  apps/bees/src/ops/op_monome_grid_raw.h: net_monome.h,op.h,op_math.h,types.h
  apps/bees/src/ops/op_mul.h: op.h,op_math.h,types.h
  apps/bees/src/ops/op_param.h: op.h,op_math.h,types.h
  apps/bees/src/ops/op_poly.h: op.h,op_math.h,types.h
  apps/bees/src/ops/op_preset.h: op.h,op_math.h,types.h
  apps/bees/src/ops/op_random.h: op.h,op_math.h,types.h
  apps/bees/src/ops/op_route.h: op.h,op_math.h,types.h
  apps/bees/src/ops/op_route16.h: op.h,op_math.h,types.h
  apps/bees/src/ops/op_route8.h: op.h,op_math.h,types.h
  apps/bees/src/ops/op_screen.h: net_poll.h,op.h,op_math.h,region.h,timers.h,types.h
  apps/bees/src/ops/op_serial.h: op.h,op_math.h,ser.h,types.h
  apps/bees/src/ops/op_shl.h: op.h,op_math.h,types.h
  apps/bees/src/ops/op_shr.h: op.h,op_math.h,types.h
  apps/bees/src/ops/op_split.h: op.h,op_math.h,types.h
  apps/bees/src/ops/op_split4.h: op.h,op_math.h,types.h
  apps/bees/src/ops/op_step.h: net_monome.h,op.h,op_math.h,types.h
  apps/bees/src/ops/op_sub.h: op.h,op_math.h,types.h
  apps/bees/src/ops/op_sw.h: op.h,op_math.h,types.h
  apps/bees/src/ops/op_thresh.h: op.h,op_math.h,types.h
  apps/bees/src/ops/op_timer.h: op.h,op_math.h,types.h
  apps/bees/src/ops/op_tog.h: op.h,op_math.h,types.h
  apps/bees/src/ops/op_ww.h: net_monome.h,net_poll.h,op.h,op_math.h,types.h
  apps/bees/src/pages.h: types.h
  apps/bees/src/param.h: net_protected.h,op_math.h,param_common.h,types.h
  apps/bees/src/param_scaler.h: op_math.h,param_common.h,scalers/scaler_amp.h,scalers/scaler_bool.h,scalers/scaler_fix.h,scalers/scaler_fract.h,scalers/scaler_integrator.h,scalers/scaler_integrator_short.h,scalers/scaler_label.h,scalers/scaler_note.h,scalers/scaler_short.h,scalers/scaler_svf_fc.h,util.h
  apps/bees/src/pickle.h: types.h
  apps/bees/src/play.h: op.h,param_common.h
  apps/bees/src/preset.h: net.h,op_math.h
  apps/bees/src/render.h: font.h,pages.h,region.h
  apps/bees/src/scalers/scaler_amp.h: param_scaler.h,types.h
  apps/bees/src/scalers/scaler_bool.h: param_scaler.h,types.h
  apps/bees/src/scalers/scaler_fix.h: param_scaler.h,types.h
```

## 5. Type Index (typedefs from headers)

```
[apps/bees/src/app_bees.h] 21:typedef struct _AppVersion { 
[apps/bees/src/dynamic_flash_buffer.h] 29:typedef struct _dynamic_flash_buffer {
[apps/bees/src/flash_bees.h] 11:typedef struct {
[apps/bees/src/net_hid.h] 19:typedef void(*hid_handler_t)(void* op);
[apps/bees/src/net_hid.h] 23:typedef struct _op_hid {
[apps/bees/src/net_midi.h] 26:typedef void (*net_midi_note_on_t)(void *op, u8 ch, u8 num, u8 vel);
[apps/bees/src/net_midi.h] 27:typedef void (*net_midi_note_off_t)(void *op, u8 ch, u8 num, u8 vel);
[apps/bees/src/net_midi.h] 28:typedef void (*net_midi_channel_pressure_t)(void *op, u8 ch, u8 val);
[apps/bees/src/net_midi.h] 29:typedef void (*net_midi_pitch_bend_t)(void *op, u8 ch, u16 bend);
[apps/bees/src/net_midi.h] 30:typedef void (*net_midi_control_change_t)(void *op, u8 ch, u8 num, u8 val);
[apps/bees/src/net_midi.h] 31:typedef void (*net_midi_program_change_t)(void *op, u8 ch, u8 num);
[apps/bees/src/net_midi.h] 32:typedef void (*net_midi_real_time_t)(void *op);
[apps/bees/src/net_midi.h] 33:typedef void (*net_midi_panic_t)(void *op);
[apps/bees/src/net_midi.h] 35:typedef struct {
[apps/bees/src/net_midi.h] 51:typedef struct _op_midi {
[apps/bees/src/net_monome.h] 22:typedef void(*monome_handler_t)(void* op, u32 event);
[apps/bees/src/net_monome.h] 26:typedef struct _op_monome {
[apps/bees/src/net_poll.h] 22:typedef void(*poll_handler_t)(void* op);
[apps/bees/src/net_poll.h] 25:typedef struct _op_poll {
[apps/bees/src/net_protected.h] 40:typedef struct _inode {
[apps/bees/src/net_protected.h] 50:typedef struct _onode {
[apps/bees/src/net_protected.h] 60:typedef struct _pnode {
[apps/bees/src/net_protected.h] 73:typedef struct _ctlnet {
[apps/bees/src/net_protected.h] 101:typedef struct _ctlnet {
[apps/bees/src/op.h] 30:typedef enum {
[apps/bees/src/op.h] 45:typedef enum {
[apps/bees/src/op.h] 120:typedef void(*op_in_fn)(void* op, const io_t input );
[apps/bees/src/op.h] 122:typedef void(*op_inc_fn)(void* op, const s16 idx, const io_t inc);
[apps/bees/src/op.h] 124:typedef void(*op_class_init)(void* op);
[apps/bees/src/op.h] 126:typedef void(*op_class_deinit)(void* op);
[apps/bees/src/op.h] 128:typedef u8* (*op_pickle_fn)(void* op, u8* dst);
[apps/bees/src/op.h] 130:typedef u8* (*op_unpickle_fn)(void* op, const u8* src);
[apps/bees/src/op.h] 135:typedef s16 op_out_t; 
[apps/bees/src/op.h] 146:typedef struct op_struct {
[apps/bees/src/op_math.h] 16:typedef s16 io_t;
[apps/bees/src/ops/op_accum.h] 9:typedef struct op_accum_struct {
[apps/bees/src/ops/op_adc.h] 12:typedef struct op_adc_struct {
[apps/bees/src/ops/op_add.h] 9:typedef struct op_add_struct {
[apps/bees/src/ops/op_bars.h] 26:typedef struct op_bars_struct {
[apps/bees/src/ops/op_bars8.h] 26:typedef struct op_bars8_struct {
[apps/bees/src/ops/op_bignum.h] 32:typedef struct op_bignum_struct {
[apps/bees/src/ops/op_bits.h] 9:typedef struct op_bits_struct {
[apps/bees/src/ops/op_cascades.h] 10:typedef struct op_cascades_struct {
[apps/bees/src/ops/op_change.h] 9:typedef struct op_change_struct {
[apps/bees/src/ops/op_ckdiv 2.h] 14:typedef struct op_ckdiv_struct {
[apps/bees/src/ops/op_ckdiv.h] 14:typedef struct op_ckdiv_struct {
[apps/bees/src/ops/op_cpu.h] 9:typedef struct op_cpu_struct {
[apps/bees/src/ops/op_delay.h] 14:typedef struct op_delay_struct {
[apps/bees/src/ops/op_div.h] 9:typedef struct op_div_struct {
[apps/bees/src/ops/op_divr.h] 9:typedef struct op_divr_struct {
[apps/bees/src/ops/op_enc.h] 9:typedef struct op_enc_struct {
[apps/bees/src/ops/op_fade.h] 9:typedef struct op_fade_struct {
[apps/bees/src/ops/op_gate.h] 9:typedef struct op_gate_struct {
[apps/bees/src/ops/op_harry.h] 9:typedef struct op_harry_struct {
[apps/bees/src/ops/op_hid_word.h] 7:typedef struct op_hid_word_struct {
[apps/bees/src/ops/op_history.h] 9:typedef struct op_history_struct {
[apps/bees/src/ops/op_is.h] 9:typedef struct op_is_struct {
[apps/bees/src/ops/op_iter.h] 9:typedef struct op_iter_struct {
[apps/bees/src/ops/op_kria.h] 10:typedef enum {
[apps/bees/src/ops/op_kria.h] 14:typedef enum {
[apps/bees/src/ops/op_kria.h] 18:typedef enum {
[apps/bees/src/ops/op_kria.h] 26:typedef struct {
[apps/bees/src/ops/op_kria.h] 46:typedef struct {
[apps/bees/src/ops/op_kria.h] 53:typedef struct op_kria_struct {
[apps/bees/src/ops/op_life.h] 27:typedef struct op_life_struct {
[apps/bees/src/ops/op_life_classic.h] 27:typedef struct op_life_classic_struct {
[apps/bees/src/ops/op_linlin 2.h] 9:typedef struct op_linlin_struct {
[apps/bees/src/ops/op_linlin.h] 9:typedef struct op_linlin_struct {
[apps/bees/src/ops/op_list16.h] 9:typedef struct op_list16_struct {
[apps/bees/src/ops/op_list2.h] 9:typedef struct op_list2_struct {
[apps/bees/src/ops/op_list4 2.h] 9:typedef struct op_list4_struct {
[apps/bees/src/ops/op_list4.h] 9:typedef struct op_list4_struct {
[apps/bees/src/ops/op_list8.h] 9:typedef struct op_list8_struct {
[apps/bees/src/ops/op_logic.h] 9:typedef struct op_logic_struct {
[apps/bees/src/ops/op_maginc.h] 9:typedef struct op_maginc_struct {
[apps/bees/src/ops/op_mem0d.h] 9:typedef struct op_mem0d_struct {
[apps/bees/src/ops/op_mem1d.h] 11:typedef struct op_mem1d_struct {
[apps/bees/src/ops/op_mem2d.h] 11:typedef struct op_mem2d_struct {
[apps/bees/src/ops/op_metro.h] 14:typedef struct op_metro_struct {
[apps/bees/src/ops/op_midi_cc.h] 9:typedef struct op_midi_cc_struct {
[apps/bees/src/ops/op_midi_clock.h] 9:typedef struct op_midi_clock_struct {
[apps/bees/src/ops/op_midi_note.h] 9:typedef struct op_midi_note_struct {
[apps/bees/src/ops/op_midi_out_cc.h] 15:typedef struct op_midi_out_cc_struct {
[apps/bees/src/ops/op_midi_out_clock.h] 15:typedef struct op_midi_out_clock_struct {
[apps/bees/src/ops/op_midi_out_note.h] 15:typedef struct op_midi_out_note_struct {
[apps/bees/src/ops/op_midi_prog.h] 9:typedef struct op_midi_prog_struct {
[apps/bees/src/ops/op_mod.h] 9:typedef struct op_mod_struct {
[apps/bees/src/ops/op_monome_arc.h] 10:typedef struct op_marc_struct {
[apps/bees/src/ops/op_monome_grid_classic.h] 10:typedef struct op_mgrid_classic_struct {
[apps/bees/src/ops/op_monome_grid_raw.h] 10:typedef struct op_mgrid_raw_struct {
[apps/bees/src/ops/op_mul.h] 9:typedef struct op_mul_struct {
[apps/bees/src/ops/op_param.h] 9:typedef struct op_param_struct {
[apps/bees/src/ops/op_poly.h] 8:typedef struct _poly_voice{
[apps/bees/src/ops/op_poly.h] 17:typedef struct op_poly_struct {
[apps/bees/src/ops/op_preset.h] 9:typedef struct op_preset_struct {
[apps/bees/src/ops/op_random.h] 9:typedef struct op_random_struct {
[apps/bees/src/ops/op_route.h] 9:typedef struct op_route_struct {
[apps/bees/src/ops/op_route16.h] 9:typedef struct op_route16_struct {
[apps/bees/src/ops/op_route8.h] 9:typedef struct op_route8_struct {
[apps/bees/src/ops/op_screen.h] 32:typedef struct op_screen_struct {
[apps/bees/src/ops/op_shl.h] 9:typedef struct op_shl_struct {
[apps/bees/src/ops/op_shr.h] 9:typedef struct op_shr_struct {
[apps/bees/src/ops/op_split.h] 9:typedef struct op_split_struct {
[apps/bees/src/ops/op_split4.h] 9:typedef struct op_split4_struct {
[apps/bees/src/ops/op_step.h] 10:typedef struct op_step_struct {
[apps/bees/src/ops/op_sub.h] 9:typedef struct op_sub_struct {
[apps/bees/src/ops/op_sw.h] 9:typedef struct op_sw_struct {
[apps/bees/src/ops/op_thresh.h] 9:typedef struct op_thresh_struct {
[apps/bees/src/ops/op_timer.h] 9:typedef struct op_timer_struct {
[apps/bees/src/ops/op_tog.h] 9:typedef struct op_tog_struct {
[apps/bees/src/ops/op_ww.h] 10:typedef enum {
[apps/bees/src/ops/op_ww.h] 14:typedef enum {
[apps/bees/src/ops/op_ww.h] 18:typedef struct {
[apps/bees/src/ops/op_ww.h] 32:typedef struct {
[apps/bees/src/ops/op_ww.h] 40:typedef void(*re_t)(op_monome_t *op_monome);
[apps/bees/src/ops/op_ww.h] 42:typedef struct {
[apps/bees/src/ops/op_ww.h] 98:typedef struct op_ww_struct {
[apps/bees/src/pages.h] 20:typedef enum {
[apps/bees/src/pages.h] 33:typedef enum {
[apps/bees/src/pages.h] 45:typedef void(*page_handler_t)(s32 val);
[apps/bees/src/pages.h] 47:typedef void(*page_select_t)(void);
[apps/bees/src/pages.h] 51:typedef struct page_struct {
[apps/bees/src/param_scaler.h] 59:typedef s32 (*scaler_get_value_fn)(void* scaler, io_t in);
[apps/bees/src/param_scaler.h] 61:typedef void (*scaler_get_str_fn)(char* dst, void* scaler, io_t in);
[apps/bees/src/param_scaler.h] 64:typedef io_t (*scaler_get_in_fn)(void* scaler, s32 value);
[apps/bees/src/param_scaler.h] 66:typedef s32 (*scaler_tune_fn)(void* scaler, u8 tuneId, io_t in);
[apps/bees/src/param_scaler.h] 68:typedef s32 (*scaler_inc_fn)(void* scaler, io_t *pin, io_t inc);
[apps/bees/src/param_scaler.h] 71:typedef struct _paramScaler { 
[apps/bees/src/param_scaler.h] 81:typedef void (*scaler_init_fn)(void* scaler);
[apps/bees/src/preset.h] 21:typedef struct _presetIn {
[apps/bees/src/preset.h] 30:typedef struct _presetOut {
[apps/bees/src/preset.h] 46:typedef struct _preset {
[apps/bees/src/scene.h] 19:typedef struct _sceneDesc {
[apps/bees/src/scene.h] 50:typedef struct _sceneData {
[apps/bees/src/ser.h] 12:typedef struct op_serial_struct {
[apps/picolisp/src/pico.h] 18:typedef unsigned long word;
[apps/picolisp/src/pico.h] 19:typedef unsigned char byte;
[apps/picolisp/src/pico.h] 20:typedef unsigned char *ptr;
[apps/picolisp/src/pico.h] 23:typedef enum {NO,YES} bool;
[apps/picolisp/src/pico.h] 25:typedef struct cell {            // PicoLisp primary data type
[apps/picolisp/src/pico.h] 30:typedef any (*fun)(any);
[apps/picolisp/src/pico.h] 32:typedef struct heap {
[apps/picolisp/src/pico.h] 37:typedef struct bindFrame {
[apps/picolisp/src/pico.h] 43:typedef struct inFrame {
[apps/picolisp/src/pico.h] 49:typedef struct outFrame {
[avr32/src/app 2.h] 17:typedef enum {
[avr32/src/app.h] 17:typedef enum {
[avr32/src/encoders.h] 14:typedef struct _enc {
[avr32/src/fat_io_lib/fat_access 2.h] 24:typedef int (*fn_diskio_read)(uint32 sector, uint8 *buffer,
[avr32/src/fat_io_lib/fat_access 2.h] 26:typedef int (*fn_diskio_write)(uint32 sector, uint8 *buffer,
```

## 6. Build Targets (Makefile)

```
[Makefile]
  build-bees
  build-lines
  clean-docker
  dev
  help
  setup
  shell
[apps/aleph_avr32_config.mk]
[apps/aleph_avr32_src.mk]
[bfin_lib/bfin_lib.mk]
  bfin_lib_clean
  bfin_lib_target
[bfin_lib_block/bfin_lib_block 2.mk]
  bfin_lib_clean
  bfin_lib_target
[bfin_lib_block/bfin_lib_block.mk]
  bfin_lib_clean
  bfin_lib_target
```

---
_Size: 50106 bytes, 1032 lines (~12526 tokens)_
