# EdgeLLM — Experiments Log

## Experiment Template

```markdown
### EXP-XXX: [Title]
- **Hypothesis**: 
- **Method**: 
- **Hardware**: 
- **Model**: 
- **Backend**: 
- **Metrics**: 
- **Status**: [planned | running | blocked | completed | abandoned]
- **Result**: 
- **Decision**: [adopt | reject | iterate | shelve]
- **Artifacts**: [link to logs, configs, scripts]
```

## Planned Experiments

### EXP-001: Quantization Comparison — Q4_K_M vs IQ4_XS vs Q6_K
- **Hypothesis**: IQ4_XS delivers better perplexity than Q4_K_M at same ~4.25 bpw but is measurably slower on Metal/MLX
- **Method**: Run same evaluation dataset (lambada, wikitext) on Qwen3-30B at three quants; measure perplexity + tok/s
- **Hardware**: Brett-Mac-Studio-M4-Max (64GB unified memory)
- **Model**: Qwen3-30B-A3B (or Qwen3-30B if available)
- **Backend**: llama.cpp Metal, MLX
- **Metrics**: Perplexity, tok/s prefill, tok/s generation, peak RAM
- **Status**: queued for execution — start date: 2026-06-01 at 08:00 EDT (cron job `4f8b75ef-13fa-4c3a-9ee2-77bebe7cbf1b`)
- **Dependencies**: ✅ Hardware confirmed; pending model download + benchmark harness

### EXP-002: Backend Performance Matrix
- **Hypothesis**: MLX is 1.2–2x faster than llama.cpp Metal on Apple Silicon for same model/quant
- **Method**: Same model + quant across three backends; 5 runs each; measure median
- **Hardware**: Brett-Mac-Studio-M4-Max
- **Model**: One small (8B), one medium (30B), one large (70B if fits)
- **Backend**: llama.cpp Metal, MLX, exo (single device)
- **Metrics**: tok/s, latency, RAM, thermal
- **Status**: planned — gated on EXP-001 results

### EXP-003: Prompt Caching Efficacy
- **Hypothesis**: mlx-lm prompt caching gives >2x speedup on repeated calls with shared prefix
- **Method**: Long system prompt + varying user prompts; measure with/without cache
- **Hardware**: Brett-Mac-Studio-M4-Max
- **Model**: Any instruction-tuned model
- **Backend**: mlx-lm
- **Metrics**: Time to first token, total generation time
- **Status**: planned

### EXP-004: KV Cache Quantization — Quality vs. Memory
- **Hypothesis**: Q4 KV cache is unnoticeable at ≤8K context but degrades at >32K
- **Method**: Long-context QA benchmark; compare Q8_0 vs Q4 KV at 4K, 8K, 16K, 32K context
- **Hardware**: Brett-Mac-Studio-M4-Max
- **Model**: Long-context model (Qwen3-30B)
- **Backend**: llama.cpp (has KV quant flags)
- **Metrics**: QA accuracy, RAM usage
- **Status**: planned

### EXP-005: Speculative Decode — Draft Model Selection
- **Hypothesis**: A generic 3B draft model gives 1.5x speedup across multiple 30B+ target models
- **Method**: Pair Qwen3-3B as draft with Qwen3-30B target; measure speedup. Repeat with Llama-4-1B draft + Llama-4-17B target.
- **Hardware**: Brett-Mac-Studio-M4-Max
- **Model**: Draft + target pairs
- **Backend**: llama.cpp (has --draft-model)
- **Metrics**: tok/s with/without draft, acceptance rate
- **Status**: planned

## Completed Experiments
*None yet.*

## Abandoned Experiments
*None yet.*
