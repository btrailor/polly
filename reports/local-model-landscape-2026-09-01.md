# Local Model Landscape Report — September 1, 2026

**Survey of new open-weight model releases in August–September 2026** that can fit in 64GB unified memory on a Mac Studio (Apple Silicon, Metal) when quantized to Q4 or Q5.

**Prepared by:** Scout subagent (Polly)
**Date:** 2026-09-01
**Supersedes:** 2026-07-18 landscape report

---

## Executive Summary

August 2026 was an exceptionally active month for open-weight model releases. Three major 30B-class models dropped within a two-week window, plus a new edge-class MoE from LiquidAI and a speculative-decoding speedup family. The previous report (July 18) identified Qwen3.6-35B-A3B, GLM-5.1, Gemma 4 31B, and Qwen3.6-27B as leading candidates. The landscape has shifted significantly — Meta's Muse Glimmer-30B is the standout new release for local agentic deployment on Apple Silicon.

---

## Tier 1 — New Models That Fit in 64GB at Q4/Q5 (High Priority for Evaluation)

### 1. Meta Muse Glimmer-30B

| Field | Value |
|---|---|
| **Release date** | August 9, 2026 |
| **Parameters** | 29.6B total (dense), ~1.8B perception encoder (ViT-G/14) |
| **Architecture** | Dense causal transformer + perception encoder |
| **License** | Apache 2.0 |
| **Q4 size estimate** | ~17GB (K-Quant-17GB variant officially provided) |
| **Context length** | 131,072 tokens |
| **Knowledge cutoff** | January 4, 2026 |
| **Multimodal** | Yes — text + image input, text output |
| **Speculative decoding** | DFlash block-diffusion drafter (5 layers, block size 16) |
| **Speed on Apple Silicon** | 26.6 tok/s baseline → 50.2 tok/s with DFlash on M5 Max (1.8x speedup) |
| **GGUF available** | Yes — unsloth, bartowski, lmstudio-community, meta-models official |

**Key capabilities:**
- Purpose-built for autonomous agentic tasks on consumer hardware
- Strong on SWE-Bench, DeepSearch QA, τ³-Bench, MCP-Atlas (agentic benchmarks)
- Reliable tool use with multi-step reasoning and failure recovery
- Scaffold compatibility: OpenClaw, Hermes Agent, and other orchestration patterns
- Controllable reasoning effort (low/high/max)
- Multilingual (100+ languages)
- 0.2% degradation at dynamic K-Quant, 1.0% at K-Quant-17GB

**Why it matters for Mac Studio (64GB):**
Meta explicitly designed this model for 24–32GB VRAM envelopes at Q4. On a 64GB Mac Studio, it fits comfortably with room for large KV cache, vision encoder, and the DFlash drafter simultaneously. The DFlash speculative decoding provides 1.5–1.8x speedup on Apple Silicon. Apache 2.0 license means unrestricted commercial use. This is the strongest local agentic model candidate this quarter.

**Links:**
- Model: https://huggingface.co/meta-models/Muse-Glimmer-30B
- GGUF (official): https://huggingface.co/meta-models/Muse-Glimmer-30B-GGUF
- GGUF (unsloth): https://huggingface.co/unsloth/Muse-Glimmer-30B-GGUF
- GGUF (bartowski): https://huggingface.co/bartowski/Muse-Glimmer-30B-GGUF
- Papers: https://arxiv.org/abs/2504.13181, https://arxiv.org/abs/2602.06036

---

### 2. NVIDIA Nemotron-3.5-Lightning-30B-A3B

| Field | Value |
|---|---|
| **Release date** | August 1–11, 2026 (BF16 on Aug 1, NVFP4 on Aug 4, GGUF on Aug 11) |
| **Parameters** | 30B total / 3B active (MoE) |
| **Architecture** | Hybrid Mamba-2 + MoE + Attention (nemotron_h) |
| **License** | OpenMDW-1.1 (open model license, commercially usable) |
| **Q4 size estimate** | ~16GB (NVFP4 native) |
| **Context length** | Up to 1M tokens |
| **Knowledge cutoff** | Pre-training: Sep 2025; Post-training: May 2026 |
| **Speculative decoding** | DSpark, MTP, and DFlash all supported |
| **GGUF available** | Yes — ggml-org official |

**Key benchmarks (NVFP4):**
- SWE-bench Verified: 52.80
- MMLU Pro: 81.62
- GPQA Diamond: 75.57
- τ³-bench (Banking): 9.48
- PinchBench: 83.43
- IFBench (loose): 72.88

**Why it matters for Mac Studio (64GB):**
This is a direct competitor to Qwen3.6-35B-A3B but with a more efficient 3B active vs 3B active at similar total params. The Mamba-2 hybrid architecture is interesting — it can handle 1M context efficiently. The NVFP4 version is pre-quantized by NVIDIA, and GGUF versions are available. However, the OpenMDW-1.1 license is more restrictive than Apache 2.0 (check terms before commercial deployment). The SWE-bench score of 52.80 with only 3B active is remarkable.

**Caveat for Apple Silicon:** The NVFP4 format is designed for NVIDIA Blackwell/Hopper. On Mac Studio with llama.cpp, you'd use the GGUF version at Q4_K_M or similar. The Mamba-2 layers require llama.cpp support (available but may have different performance characteristics than pure attention models on Metal).

**Links:**
- NVFP4 model: https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-NVFP4
- BF16 model: https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-BF16
- GGUF: https://huggingface.co/ggml-org/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-GGUF
- DSpark drafter: https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-NVFP4-DSpark
- Build page: https://build.nvidia.com/nvidia/nemotron-3.5-lightning-30b-a3b
- License: https://openmdw.ai/license/1-1/

---

### 3. IBM Granite 4.2 (30B / 8B / 3B)

| Field | Value |
|---|---|
| **Release date** | August 7, 2026 (base models); August 25, 2026 (blog + GGUF) |
| **Parameters** | 30B, 8B, and 3B (all dense, decoder-only) |
| **Architecture** | Dense transformer, GQA, SwiGLU, RoPE |
| **License** | Apache 2.0 |
| **Q4 size estimates** | 30B: ~17GB; 8B: ~5GB; 3B: ~2GB |
| **Context length** | 512K (trained), 131K (architecture) |
| **Training** | ~15T tokens, 5-phase pre-training |
| **GGUF available** | Yes — official ibm-granite GGUFs + bartowski |

**Key capabilities:**
- First reasoning-focused Granite family — thinking/non-thinking switch
- Low-effort thinking mode for quick answers
- Native tool calling (OpenAI function-calling format)
- Agentic RL training (8B and 30B) — tool use, code editing, terminal, web search in real sandboxes
- Multi-stage RL pipeline
- 30B has 64 layers, 4096 hidden dim

**Why it matters for Mac Studio (64GB):**
Granite 4.2-30B is an Apache 2.0 reasoning model at the same size class as Muse Glimmer, but text-only. The thinking/non-thinking switch is useful for matching effort to task. The agentic RL training is a differentiator — this model learned to use tools in real sandboxed environments. At Q4, the 30B fits comfortably in 64GB. The 8B is a drop-in replacement for any current 8B-class model. The 3B is excellent for lightweight tasks. IBM's training recipe is fully documented.

**Comparison with Muse Glimmer-30B:**
- Granite 4.2-30B: text-only, reasoning-first, agentic RL, 512K context, Apache 2.0
- Muse Glimmer-30B: multimodal (vision), agentic-first, DFlash speculative decoding, 131K context, Apache 2.0
- Both are strong candidates; they complement each other

**Links:**
- Blog: https://huggingface.co/blog/ibm-granite/granite-4-2
- 30B base: https://huggingface.co/ibm-granite/granite-4.2-30b
- 30B GGUF: https://huggingface.co/ibm-granite/granite-4.2-30b-GGUF
- 8B GGUF: https://huggingface.co/ibm-granite/granite-4.2-8b-GGUF
- 3B GGUF: https://huggingface.co/ibm-granite/granite-4.2-3b-GGUF
- bartowski 30B GGUF: https://huggingface.co/bartowski/granite-4.2-30b-GGUF
- GitHub: https://github.com/ibm-granite/granite-4.2-language-models
- HF Collection: https://huggingface.co/collections/ibm-granite/granite-42-language-models
- Docs: https://www.ibm.com/granite/docs/

---

## Tier 2 — Smaller / Edge-Class New Releases

### 4. LiquidAI LFM2.5-2.6B

| Field | Value |
|---|---|
| **Release date** | August 4, 2026 (blog); July 28, 2026 (model) |
| **Parameters** | 2.6B (dense, LFM2 architecture) |
| **License** | LFM 1.0 (LiquidAI license — check terms) |
| **Q4 size estimate** | ~1.7GB (under 2.5GB memory at FP16 even) |
| **Context length** | 128K |
| **Training** | ~34T tokens |
| **Speed** | 220 tok/s on Apple M5 Max, 113 tok/s on AMD Ryzen CPU |

**Key capabilities:**
- Best-in-class agentic performance for its size — competitive with 4x larger models on tool use
- Agentic RL training inside real harnesses (OpenClaw, Hermes Agent)
- Strong instruction following (tops all benchmarks vs Gemma 4 E2B/E4B and Qwen3.5-4B/9B)
- Tool calling, multi-step workflows
- Day-one llama.cpp, MLX, vLLM, SGLang, ONNX support

**Why it matters:**
This is the model to use for on-device agents when you need speed and low memory. At 2.6B, it's incredibly fast on Apple Silicon. The MLX build is specifically optimized for Mac. While not a replacement for a 30B-class model on complex reasoning, it's excellent for routing, tool calling, and lightweight agentic tasks. The DSpark speculative decoding version pushes it to ~140 tok/s on M4 Max.

**Links:**
- Model: https://huggingface.co/LiquidAI/LFM2.5-2.6B
- GGUF: https://huggingface.co/LiquidAI/LFM2.5-2.6B-GGUF
- Blog: https://huggingface.co/blog/LiquidAI/lfm2-5-2-6b
- DSpark: https://huggingface.co/blog/LiquidAI/lfm25-dspark

---

### 5. LiquidAI LFM2.5-8B-A1B (MoE)

| Field | Value |
|---|---|
| **Release date** | May 24, 2026 (GGUF); model earlier |
| **Parameters** | 8.3B total / 1.5B active (MoE) |
| **Architecture** | Hybrid: 18 double-gated conv + 6 GQA layers |
| **License** | LFM 1.0 |
| **Q4 size estimate** | ~5GB |
| **Context length** | 128K |
| **Training** | ~38T tokens |

**Key capabilities:**
- MoE with only 1.5B active — very fast inference
- Tool calling, function use, agentic workflows
- MLX format available for Apple Silicon
- DSpark speculative decoding drafter available (328M params)
- 10 language support

**Why it matters:**
The 8B-A1B is the middle ground between LFM2.5-2.6B and the 30B-class models. At 1.5B active params, it's extremely fast while offering more capability than the 2.6B dense model. The MLX format is a significant advantage for Mac Studio deployment. The conv+GQA hybrid architecture gives it different performance characteristics than pure-attention models.

**Links:**
- Model: https://huggingface.co/LiquidAI/LFM2.5-8B-A1B
- GGUF: https://huggingface.co/LiquidAI/LFM2.5-8B-A1B-GGUF
- MLX 8-bit: https://huggingface.co/LiquidAI/LFM2.5-8B-A1B-MLX-8bit

---

### 6. AMD Instella-MoE-16B-A3B-Think

| Field | Value |
|---|---|
| **Release date** | July 23, 2026 (base); July 31, 2026 (GGUF) |
| **Parameters** | 16B total / 2.8B active (MoE) |
| **Architecture** | MoE, Gated MLA, FarSkip-Collective |
| **License** | ResearchRail (research use — NOT Apache 2.0) |
| **Q4 size estimate** | ~9GB |
| **Experts** | 64 total, 6 activated per token + 2 shared |
| **GGUF available** | Yes — DevQuasar, NANI-Nithin |

**Key capabilities:**
- Fully open model with complete training pipeline (pretrain → midtrain → long-context → SFT → DPO → RL)
- Trained entirely on AMD Instinct MI300X/MI325X
- Gated Multi-head Latent Attention (Gated MLA)
- All training checkpoints released (pretrain, midtrain, base, SFT, DPO, Think)

**Why it matters (with caveats):**
At 16B/2.8B active, this is close to Qwen3.6-35B-A3B in active efficiency but with a smaller total footprint (~9GB at Q4). However, the ResearchRail license restricts commercial use — this is primarily a research model. Worth evaluating for capability comparison but unlikely to be a deployment candidate for commercial workloads.

**Links:**
- Think model: https://huggingface.co/amd/Instella-MoE-16B-A3B-Think
- GGUF: https://huggingface.co/DevQuasar/amd.Instella-MoE-16B-A3B-Think-GGUF
- Blog: https://rocm.blogs.amd.com/artificial-intelligence/instella-moe/README.html
- GitHub: https://github.com/AMD-AGI/Instella-MoE
- Collection: https://huggingface.co/collections/amd/instella-moe

---

## Tier 3 — Notable Releases That Don't Fit 64GB Locally

### 7. GLM-5.3-Flash (zai-org / Z.ai)

| Field | Value |
|---|---|
| **Release date** | August 25, 2026 |
| **Parameters** | 320B total / 18B active (MoE) |
| **License** | MIT |
| **Q4 size estimate** | ~160GB+ (does NOT fit in 64GB) |
| **Architecture** | Hybrid sparse + linear attention, mHC |
| **Context** | Very long (designed for agentic workloads) |
| **Multimodal** | Yes — first natively multimodal GLM-5 |

**Why it's notable even though it doesn't fit locally:**
GLM-5.3-Flash outperforms GLM-5.2 across benchmarks at 1/10th the price and approaches Claude Opus 4.8 on coding/agentic tasks. The user currently uses GLM-5.2 via Ollama Pro. GLM-5.3-Flash is available via Z.ai API platform and may be available through Ollama Pro. The MIT license is the most permissive available for a frontier-scale model. Worth evaluating as a hosted upgrade from GLM-5.2.

**Links:**
- Model: https://huggingface.co/zai-org/GLM-5.3-Flash
- Blog: https://z.ai/blog/glm-5.3-flash
- API: https://docs.z.ai/guides/llm/glm-5.3-flash
- Paper: https://arxiv.org/abs/2602.15763

---

## Speculative Decoding Updates (August 2026)

### LiquidAI LFM2.5-DSpark

Released August 20, 2026. DSpark draft model checkpoints for LFM2.5-1.2B-Instruct, LFM2.5-2.6B, and LFM2.5-8B-A1B. Key results on Apple Silicon (M4 Max):
- LFM2.5-2.6B: 2.27x average speedup (61 → 139 tok/s)
- LFM2.5-1.2B: 2.54x average speedup (138 → 350 tok/s)
- LFM2.5-8B-A1B: modest on-device speedup (memory-bound regime)

Day-one llama.cpp and SGLang support. The DSpark implementation uses a parallel backbone + Markov chain head + confidence-scheduled verifier. Output quality is identical to baseline greedy decoding by construction.

### Meta DFlash (Muse Glimmer)

Muse Glimmer ships with a DFlash block-diffusion drafter. Block size 16, 5 draft layers. Results:
- RTX 5090: 3.1x speedup (74.9 → 233.4 tok/s)
- M4 Max: 1.5x speedup (23.7 → 37.8 tok/s)
- M5 Max: 1.8x speedup (26.6 → 50.2 tok/s)

### NVIDIA Nemotron DSpark

DSpark drafter for Nemotron-3.5-Lightning-30B-A3B. Available alongside the main model.

---

## Models From Previous Report — Status Update

| Model | July Report Status | September Update |
|---|---|---|
| **Qwen3.6-35B-A3B** | Top candidate (MoE, ~20.9GB Q4) | Still strong. No new Qwen release in Aug-Sep. Qwen3.5-9B (Feb 2026) remains the latest dense Qwen. |
| **GLM-5.1** | Recommended (MIT license) | Superseded by GLM-5.2 (Jun 2026, already deployed) and now GLM-5.3-Flash (Aug 2026, 320B — too large for local). |
| **Gemma 4 31B** | Recommended (Apache 2.0, ~17GB Q4) | Still relevant. No Gemma 5 announced. Gemma 4 12B-it (May 2026) is a newer addition. |
| **Qwen3.6-27B dense** | Recommended (~15GB Q4) | Still a solid choice. No direct upgrade in this release window. |

---

## Recommendations for 64GB Mac Studio

### Top priority for evaluation:
1. **Meta Muse Glimmer-30B** — Apache 2.0, multimodal, agentic-first, DFlash speculative decoding, explicitly designed for consumer hardware. The K-Quant-17GB variant fits in 32GB, leaving 47GB for KV cache and system on a 64GB Mac Studio. This is the single most important new release.

2. **IBM Granite 4.2-30B** — Apache 2.0, reasoning-first, agentic RL, 512K context. Complements Muse Glimmer (text-only but stronger reasoning focus). Try the thinking/non-thinking switch.

3. **NVIDIA Nemotron-3.5-Lightning-30B-A3B** — 3B active params make this very efficient. MoE+Mamba hybrid. SWE-bench 52.80 is excellent. Caveat: OpenMDW-1.1 license, not Apache 2.0. The GGUF version works in llama.cpp but Mamba-2 layer performance on Metal needs testing.

### Edge/lightweight tier:
4. **LFM2.5-2.6B** — Best-in-class for on-device agents at this size. MLX support. Use for routing, tool calls, lightweight tasks.
5. **LFM2.5-8B-A1B** — MoE with 1.5B active, MLX format available. Middle ground.
6. **Granite 4.2-8B** — Apache 2.0, reasoning + tool calling, drop-in 8B upgrade.

### Hosted upgrade:
7. **GLM-5.3-Flash** — If available via Ollama Pro or Z.ai API, this is the natural upgrade from GLM-5.2. 320B/18B active, MIT license, multimodal.

### Comparative table for 30B-class models:

| Model | Params | Active | License | Q4 Size | Context | Multimodal | Spec Decoding | Key Strength |
|---|---|---|---|---|---|---|---|---|
| Muse Glimmer-30B | 29.6B | 29.6B | Apache 2.0 | ~17GB | 131K | Yes (vision) | DFlash 1.8x | Agentic, local-first design |
| Granite 4.2-30B | 30B | 30B | Apache 2.0 | ~17GB | 512K | No | No | Reasoning, 512K context |
| Nemotron-3.5-Lightning | 30B | 3B | OpenMDW-1.1 | ~16GB | 1M | No | DSpark | MoE efficiency, 1M context |
| Qwen3.6-35B-A3B | 35B | 3B | Apache 2.0 | ~20.9GB | 131K | Yes (VL) | No | MoE efficiency, established |
| Gemma 4 31B | 31B | 31B | Apache 2.0 | ~17GB | 128K | Yes | No | Multimodal, established |

---

## Sources

- Hugging Face Blog (August 2026 posts): https://huggingface.co/blog
- State of Open Models Summer 2026: https://huggingface.co/blog/state-of-open-models-summer-2026
- Granite 4.2 blog: https://huggingface.co/blog/ibm-granite/granite-4-2
- LFM2.5-2.6B blog: https://huggingface.co/blog/LiquidAI/lfm2-5-2-6b
- LFM2.5-DSpark blog: https://huggingface.co/blog/LiquidAI/lfm25-dspark
- Muse Glimmer model card: https://huggingface.co/meta-models/Muse-Glimmer-30B
- Nemotron-3.5-Lightning model card: https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-NVFP4
- GLM-5.3-Flash model card: https://huggingface.co/zai-org/GLM-5.3-Flash
- AMD Instella-MoE model card: https://huggingface.co/amd/Instella-MoE-16B-A3B-Think
- Hugging Face API (model listings for Qwen, Mistral, Google, THUDM, LiquidAI)