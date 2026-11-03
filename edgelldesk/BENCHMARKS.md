# EdgeLLM — Benchmark Suite

## Benchmark Protocol
All benchmarks must be:
- **Reproducible**: Same seed, same prompt, same model file hash
- **Comparable**: Same metrics across backends
- **Automated**: Run via script, not manual CLI
- **Recorded**: Results logged with timestamp + git commit of benchmark harness

## Metrics

| Metric | Definition | Tool |
|---|---|---|
| tok/s prefill | Tokens per second for prompt processing | bench script |
| tok/s generation | Tokens per second for new token generation | bench script |
| TTFT | Time to first token (ms) | bench script |
| Peak RAM | Maximum resident memory (GB) | /usr/bin/time -v |
| Peak GPU RAM | Maximum GPU memory allocated (GB) | mlx.top / nvidia-smi |
| Thermal throttle | Did CPU/GPU clock down during run? | powermetrics / nvidia-smi |
| Perplexity | Cross-entropy on eval dataset | lm-eval-harness or custom |

## Benchmark Harness Design (Pending)

```bash
# Target interface
./bench.sh \
  --model qwen3-30b \
  --quant Q4_K_M \
  --backend mlx \
  --prompt-file prompts/creative-writing.txt \
  --output runs/$(date +%Y%m%d-%H%M%S).json
```

## Results Table

| Date | Model | Quant | Backend | Hardware | tok/s (prefill) | tok/s (gen) | Peak RAM | Notes |
|---|---|---|---|---|---|---|---|---|
| *None yet* | | | | | | | | |

## Eval Prompts
- `prompts/creative-writing.txt` — 500-token creative prompt (measures prefill + generation)
- `prompts/rag-long-context.txt` — 16K context RAG prompt (measures long-context handling)
- `prompts/code-generation.txt` — 200-token coding prompt (measures structured output)
- `prompts/qa-short.txt` — 50-token factual prompt (measures TTFT)
