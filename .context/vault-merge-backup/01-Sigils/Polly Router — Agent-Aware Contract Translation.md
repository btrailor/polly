---
title: "Polly Router — Agent-Aware Contract Translation"
domain: sigils
type: reference
bloomed: 2026-05-12
source: runtime-debug
status: resolved
tags:
  - polly-router
  - openclaw
  - contract-translation
  - subagents
---

# Polly Router — Agent-Aware Contract Translation

## Problem

When OpenClaw routes subagent requests to the Polly Router, local models (e.g. `ollama/qwen2.5-coder:32b`) receive **contract translation** — a reduction of the tool surface from ~20 tools to 5 tools. The default local surface was:

```
[memory_search, memory_get, update_plan, read, write]
```

`exec` was explicitly excluded with the comment: "system-level, dangerous with hallucinated args".
