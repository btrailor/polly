---
title: "How to Set Up Ollama Local LLM on UGREEN NAS with 7.5GB RAM"
created: 2026-04-30
updated: 2026-04-30
domain: grids
stage: knowledge
tags:
  - ollama
  - local-llm
  - nas
  - ugreen
  - debian
  - docker
  - sop
  - polly
aliases:
  - "Ollama NAS setup"
  - "local LLM Debian"
---

# How to Set Up Ollama Local LLM on UGREEN NAS with 7.5GB RAM

*Setup walkthrough for Ollama on the UGREEN NAS (Debian GNU/Linux 12 Bookworm, 7.5GB RAM). The RAM constraint limits usable models — 7B quantized models fit; 13B is tight; 32B is not viable without RAM upgrade.*

## Environment confirmed

```
OS: Debian GNU/Linux 12 (bookworm) — x86_64
RAM: 7.5GB total, ~5.5GB available
Storage: /volume1 = 15TB (14TB free) — ample for models
```

## Model selection given 7.5GB RAM

| Model | RAM needed | Verdict |
|-------|-----------|---------|
| 7B quantized (Q4) | ~4-6GB | ✅ Runs comfortably |
| 13B quantized | ~8-10GB | ⚠️ Tight, may OOM |
| 32B+ | ~20GB+ | ❌ Not possible |

**Best starting model for this hardware:** `phi3:mini` (3.8B, ~2.4GB) or `llama3.2:3b` (~2GB) for reliable performance. `llama3.1:8b` (~4.7GB) if you want more capability and can tolerate risk of OOM.

## Installation

**Step 1: Install Ollama**
```bash
curl -fsSL https://ollama.ai/install.sh | sh
```

This installs the Ollama binary and creates a systemd service. On Debian Bookworm it should work without modification.

**Step 2: Verify installation**
```bash
ollama --version
systemctl status ollama
```

**Step 3: Pull a model**
```bash
# Start small and verify it works
ollama pull phi3:mini

# Or if feeling confident:
ollama pull llama3.1:8b
```

Models download to `/usr/share/ollama/.ollama/models/` by default. With /volume1 having 14TB free, move model storage there:
```bash
# Add to ollama service environment or set before running:
export OLLAMA_MODELS=/volume1/ollama/models
mkdir -p /volume1/ollama/models
```

**Step 4: Test basic interaction**
```bash
ollama run phi3:mini
# Type a test prompt, Ctrl+D or /bye to exit
```

**Step 5: Access API**
Ollama runs an HTTP API on port 11434 by default:
```bash
curl http://localhost:11434/api/generate \
  -d '{"model": "phi3:mini", "prompt": "Hello"}'
```

## Optional: Open WebUI interface

```bash
docker run -d \
  --name open-webui \
  -p 3000:8080 \
  --add-host=host.docker.internal:host-gateway \
  -v /volume1/ollama/open-webui:/app/backend/data \
  ghcr.io/open-webui/open-webui:main
```

Access at `http://[NAS-IP]:3000`

## RAM monitoring during inference

```bash
# Watch RAM usage while a model is loaded
watch -n 1 free -h
```

If available RAM drops below ~500MB, the model is likely to OOM. Kill the process and use a smaller model.

## Upgrade path

When RAM upgraded to 32GB or 64GB:
- `llama3.1:70b-q4` (~35GB) — substantial capability jump
- `qwen2.5:32b` (~20GB) — better for code tasks
- Multiple small models simultaneously (domain specialists)

## Connection to Polly architecture

This is the inference layer for [[Polly]]. Keep it separate from infrastructure automation — Ollama serves as the reasoning/interpretation layer, not the deterministic automation layer. See [[Deterministic Infrastructure and Probabilistic LLM Reasoning Are Separate Layers]] for the architectural principle.

*Domain: [[00_Grids Hub]]*
