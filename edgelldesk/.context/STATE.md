# EdgeLLM Project State

> Status: **EXP-001 executed; blocked on backend/model health, tooling now in place to resume**
> Updated: 2026-07-13

## What changed today (2026-07-13)

- Inspected current environment and clarified the two EXP-001 blockers:
  1. **Homebrew llama.cpp is a thin wrapper (~50 KB binaries) that hangs/defaults.** Root cause identified; source build required.
  2. **Local `Qwen3-8B-Q8_0.gguf` is suspiciously large** (26.9 GB vs. expected ~8 GB). Header is valid but file may be mislabelled/padded. Flagged for verification before benchmarking.
- Confirmed TLS to HuggingFace now works with `requests`+`certifi`; earlier failure was environment-specific cert-bundle mismatch.
- Confirmed `mlx-lm` 0.31.3 is installed and default MLX device is GPU.
- Added reusable tooling:
  - `harness/mlx_bench.py` — MLX benchmark runner that appends rows to `experiments/exp-001/results.csv` and logs raw responses.
  - `harness/download_helper.py` — robust HuggingFace downloader using certifi CA bundle.
  - `DECISIONS.md` — decision log entry with findings, decisions, and concrete next commands.
- Decided not to run `qwen2.5:72b` today because free RAM is only ~7.6 GB / 64 GB; would likely swap heavily.

## Current blockers

| Blocker | Impact | Next action |
|---------|--------|-------------|
| Homebrew llama.cpp wrapper | GGUF backend unusable | Build llama.cpp from source with Metal |
| `Qwen3-8B-Q8_0.gguf` size anomaly | Cannot trust benchmark numbers | Verify checksum or re-download |
| No MLX models present locally | MLX backend not benchmarked | Download via `harness/download_helper.py` |
| Tight RAM (56/64 GB used) | Large-model tests risky | Run 8B class models first; defer 30B/72B until headroom confirmed |

## What remains

1. Build llama.cpp from source (commands in `DECISIONS.md`).
2. Download known-good Qwen3-8B-Instruct GGUF and MLX variants.
3. Re-run EXP-001 matrix across llama.cpp (source build), MLX, and Ollama.
4. Add perplexity pass and more accuracy scoring.
5. Verify/remove the anomalous 26.9 GB GGUF.
6. Optionally expand to 30B/72B models once memory and backends are stable.

## Existing results

- Ollama `qwen2.5:7b` on M4 Max GPU: ~86 tok/s generation, 2/2 scored prompts correct.
- Full CSV and logs: `experiments/exp-001/results.csv` and `experiments/exp-001/logs/`.
- Previous report: `experiments/exp-001/EXP-001_RESULTS.md`.
