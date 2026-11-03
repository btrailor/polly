# EdgeLLM — Research Backlog

## Active Research Questions

### RQ1: Hardware Baseline Mapping
- What specific hardware configurations are we targeting?
- Collect specs: Mac Studio M2/M3 Ultra (RAM, GPU cores), any NVIDIA GPU, etc.
- Document thermal throttling behavior under sustained LLM load

### RQ2: Quantization Landscape
- I-quants vs K-quants: real perplexity + speed tradeoffs on Metal/MLX
- IQ4_XS vs Q4_K_M: when is the quality loss worth the speed gain?
- KV cache quantization: at what context length does Q4 KV become necessary?
- BitNet 1.58-bit: is post-training quantization viable, or only from-scratch training?

### RQ3: Backend Performance Matrix
- Same model (Qwen3-30B, Llama-4-17B), same quant, three backends: llama.cpp Metal, MLX, exo
- Measure: tok/s prefill, tok/s generation, peak RAM, thermal behavior
- Document reproducible benchmark protocol

### RQ4: Speculative Decoding Local Viability
- EAGLE-2: can a generic draft head be trained once and applied to multiple base models?
- Self-speculative (layer skipping): which layers can be safely skipped for draft?
- Draft model selection: universal small draft vs. model-specific

### RQ5: MoE on Edge
- DeepSeek V3/R1: expert routing analysis — which experts are hot?
- Can we offload cold experts to CPU/disk and keep hot ones in GPU memory?
- Memory footprint: how much RAM does 671B MoE actually need at 4-bit?

### RQ6: Context Length Optimization
- Where does prompt caching (mlx-lm) give real wins?
- Rotating KV cache: quality degradation curve vs. memory savings
- Long-context models: Qwen3-235B-8B — can it run on 64GB Mac?

## Completed Research
| Question | Answer | Source | Date |
|---|---|---|---|
| Is this worth pursuing? | Yes — "Performance Lab" niche is underserved | ai-expert | 2026-05-31 |
| State of quantization | K-quants mature, I-quants better quality but slower on non-CUDA, BitNet 1.58-bit promising but requires training from scratch | the-researcher | 2026-05-31 |
| Backend landscape | llama.cpp (universal), MLX (Apple SOTA), exo (multi-device), ExLlamaV2 (CUDA fastest) | the-researcher | 2026-05-31 |
| Optimization techniques | Spec decode 1.5-3x, EAGLE-2 3-4x, KV cache quant standard, GQA standard in new models | the-researcher | 2026-05-31 |
| Model trends for edge | Qwen3 series, Gemma 3, Llama 4 (MoE), DeepSeek distilled, Phi-4 — all strong on consumer HW at 4-bit | the-researcher | 2026-05-31 |

## Sources & References
- llama.cpp feature matrix: https://github.com/ggml-org/llama.cpp
- MLX docs: https://ml-explore.github.io/mlx/build/html/index.html
- exo repo: https://github.com/exo-explore/exo
- BitNet: https://github.com/microsoft/BitNet
- EAGLE-2 paper: arXiv 2025
- Ollama MLX preview announcement (March 2026)
