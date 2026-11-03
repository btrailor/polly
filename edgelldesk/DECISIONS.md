# EdgeLLM Decision Log

## 2026-07-13: EXP-001 blockers and next steps

### Context
EXP-001 (quantization comparison across llama.cpp Metal, MLX, and Ollama) ran on 2026-07-05 but produced only one usable data series: Ollama `qwen2.5:7b` at ~86 tok/s generation. The planned llama.cpp and MLX model matrix could not be completed.

### Findings from today's inspection
1. **Homebrew `llama-cli` is a thin wrapper.** The `llama-cli` binary in `/opt/homebrew/Cellar/llama.cpp/9870/bin/` is only ~50 KB and contains no useful strings; it appears to delegate or fail silently, explaining the 100% CPU hang with no output on both local Qwen3 GGUFs.
2. **Local GGUF files are structurally valid.** `llama-gguf` confirms both are GGUF v3 with Qwen3 architecture metadata.
   - `Qwen3-30B-A3B-Q4_K_M.gguf`: 17 GB, 579 tensors — size is plausible for a 30B MoE Q4_K_M.
   - `Qwen3-8B-Q8_0.gguf`: 26.9 GB, 399 tensors — header is valid but the file is far larger than an 8-bit 8B model should be (~8 GB expected). It may be mislabelled, padded, or contain an FP16-level quant. This is now flagged as suspicious and should not be benchmarked until verified.
3. **TLS to HuggingFace works today.** `requests` + `certifi` returns HTTP 200; earlier failures were likely caused by the macOS/Python default cert bundle mismatch. A download helper using `certifi` should now work.
4. **MLX environment is ready.** `mlx-lm` 0.31.3 is installed and default device is GPU.
5. **Memory headroom is tight.** Current usage is ~56 GB / 64 GB with 7.6 GB free. Running the 47 GB `qwen2.5:72b` would likely hit heavy swap; not attempted.

### Decisions
1. **Do not use Homebrew llama.cpp for benchmarks.** Rebuild `llama.cpp` from source with Metal enabled before any GGUF benchmarking.
2. **Do not trust the `Qwen3-8B-Q8_0.gguf` label.** Re-download a known-good Qwen3-8B-Instruct variant via the new helper and compare checksums/size.
3. **Use `harness/download_helper.py` for all model downloads.** It pins the certifi CA bundle to avoid TLS regressions.
4. **Use `harness/mlx_bench.py` for MLX runs.** It produces rows compatible with `experiments/exp-001/results.csv` and logs raw responses.

### Next actions
1. Build `llama.cpp` from source:
   ```bash
   git clone https://github.com/ggml-org/llama.cpp.git /tmp/llama.cpp-build
   cd /tmp/llama.cpp-build
   cmake -B build -DGGML_METAL=ON -DGGML_BLAS=ON -DGGML_BLAS_VENDOR=Apple -DCMAKE_BUILD_TYPE=Release
   cmake --build build --config Release -j$(sysctl -n hw.logicalcpu)
   export PATH="/tmp/llama.cpp-build/build/bin:$PATH"
   ```
2. Download a known-good Qwen3-8B-Instruct quant set:
   ```bash
   python3 harness/download_helper.py --repo unsloth/Qwen3-8B-Instruct-GGUF --include '*Q4_K_M.gguf' --local-dir experiments/exp-001/models/llama.cpp/qwen3-8b-instruct-q4_k_m
   python3 harness/download_helper.py --repo mlx-community/Qwen3-8B-Instruct-4bit --local-dir experiments/exp-001/models/mlx/Qwen3-8B-Instruct-4bit
   ```
3. Re-run the full EXP-001 matrix with the new backends.
4. Verify the 26.9 GB Q8_0 file checksum against the upstream repo; remove or rename it if it does not match.
