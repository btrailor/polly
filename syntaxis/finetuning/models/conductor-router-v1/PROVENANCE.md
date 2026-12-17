# Provenance — conductor-router-v1-q8_0.gguf

This file records the identity of a **gitignored** model artifact. The GGUF
itself is not tracked in git (8.3 GB; GitHub rejects blobs over 100 MB).

## The artifact

| Field | Value |
|---|---|
| File | `syntaxis/finetuning/models/conductor-router-v1-q8_0.gguf` |
| Size | 8,709,519,040 bytes (8.1 GiB) |
| SHA-256 | `7f60a2c12c94852417ece7eacfb5118f64604bfda444e5e0a75c452da85e414c` |
| Quantization | `q8_0` |
| Built | 2026-12-14 23:00 |
| Ollama name | `conductor-router-v1` (see `Modelfile` beside this file) |

## How it was built

1. Base model: **Qwen3-8B**, fine-tuned with **MLX LoRA** (rank 16, lr 2e-4,
   max-seq-length 4096).
2. Adapter trained on `syntaxis/finetuning/datasets/conductor-router-v1.jsonl`.
3. Adapter fused back into the base with `mlx_lm.fuse`.
4. Fused model converted to GGUF with llama.cpp's `convert_hf_to_gguf.py`
   (vendored at `syntaxis/finetuning/tools/convert_hf_to_gguf.py`) at `q8_0`.

Training log: `syntaxis/finetuning/notes/train-conductor-router-v1-results.md`.
Progress log: `syntaxis/finetuning/notes/train-conductor-router-v1-progress.md`.

## Canonical location

The canonical artifact tree lives on the NAS:

```
/Volumes/polly-workspace/models/syntaxis/conductor-router-v1/
  base/  adapter/  fused/  gguf/  ollama/  config/  eval/  datasets/
```

The copy in this directory is the **local-SSD serving cache**, so Ollama can
serve the model across a NAS unmount. The `Modelfile` beside this file points
at this local path.

## If this file is lost

The cache is regenerable in two ways:

- **Restore from NAS** — copy
  `/Volumes/polly-workspace/models/syntaxis/conductor-router-v1/gguf/conductor-router-v1-q8_0.gguf`
  to this directory, then verify with `shasum -a 256` against the SHA-256 above.
- **Retrain** — `syntaxis/finetuning/retrain_router.sh` rebuilds from the
  tracked dataset. The dataset is in git; the base model is not, and must be
  fetched separately.

## Related

- `syntaxis/finetuning/notes/conductor-router-v1.md` — model card
- `syntaxis/finetuning/eval/` — evaluation results
- `syntaxis/worker/README.md` — the parallel general-worker pipeline (v1)
