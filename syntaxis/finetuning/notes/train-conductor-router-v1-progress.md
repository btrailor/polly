# Conductor Router v1 — Training Progress (live)

## Current status
- Started: Mon Dec 14 11:44 EST 2026
- Framework: `mlx_lm.lora` (Apple Silicon native path)
- Current iteration: 750 / 1,395 (≈ 54 % complete)
- Last train loss: 0.059
- Last validation loss: 0.055 (iter 700)
- First adapter checkpoint saved: `adapters.safetensors` (167 MB)
- ETA: ~3–4 hours remaining at current ~10 iter/min pace

## Why this path
The original Unsloth CPU QLoRA run crashed at step 0 because the system disk had only ~216 MB free and PyTorch multiprocessing failed to allocate. Unsloth’s MLX backend refuses GGUF inputs (`mlx-lm reads safetensors only`), so the GGUF was converted to bfloat16 safetensors and training switched to the Mac-native `mlx_lm.lora` path, which is the only practical Apple Silicon option for this hardware.

## Automation in place
A detached `screen` watcher is monitoring the training process and will automatically:
1. Wait for `mlx_lm.lora` to finish
2. Fuse the adapter into the base model and export a GGUF
3. Bootstrap the `ai.unsloth.studio.conductor-router` launchd service on port 8888
4. Test `/v1/chat/completions`
5. Write the final results note

## Paths
- Training log: `/Users/brettgershon/.openclaw/workspace/projects/syntaxis/finetuning/logs/mlx-lora-20261214-114401.log`
- Watcher log: `/Users/brettgershon/.openclaw/workspace/projects/syntaxis/finetuning/logs/complete-and-serve-screen.log`
- Completion script: `/Users/brettgershon/.openclaw/workspace/projects/syntaxis/finetuning/complete_and_serve.sh`
- Final results note: `/Users/brettgershon/.openclaw/workspace/projects/syntaxis/finetuning/notes/train-conductor-router-v1-results.md`
- Exported GGUF: `/Volumes/media/syntaxis-conductor-router/conductor-router-v1.gguf`
- Adapter path: `/Volumes/media/syntaxis-conductor-router/adapter`

Updated: Mon Dec 14 13:18 EST 2026
