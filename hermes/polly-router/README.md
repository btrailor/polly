# Polly-Router (Local Proxy)

A lightweight OpenAI-compatible reverse proxy that routes chat completion requests to different local models based on the requested model name.

## Architecture

```
Hermes (or any OpenAI-compatible client)
  │
  ▼
POST /v1/chat/completions  →  Polly-Router (:4213)
  │
  ├─ Parse model field from request
  ├─ Match against routing rules
  ├─ Health-check the selected backend
  ├─ Forward request (with model name rewritten)
  ├─ Stream response back to client
  └─ On backend failure → try fallback chain
```

## Backends

| Name | URL | Model | Role |
|------|-----|-------|------|
| muse-glimmer | http://127.0.0.1:4211/v1 | muse-glimmer-30b | Default / general |
| qwen-coder | http://127.0.0.1:4210/v1 | qwen2.5-coder:32b | Code generation |
| qwen-72b | http://127.0.0.1:11434/v1 | qwen2.5:72b | Heavy reasoning |
| qwen-7b | http://127.0.0.1:11434/v1 | qwen2.5:7b | Light / aux |

## Routing Rules

The proxy examines the `model` field in the incoming request:

| Model name contains... | Routed to |
|------------------------|-----------|
| `code`, `coder` | Qwen2.5-Coder 32B (:4210) |
| `reason`, `heavy` | Qwen2.5 72B (:11434) |
| `fast`, `aux`, `light` | Qwen2.5 7B (:11434) |
| anything else (default) | Muse Glimmer 30B (:4211) |

The proxy rewrites the `model` field to the backend's actual model name before forwarding.

## Endpoints

- `GET /health` — Health check (probes all backends)
- `GET /v1/models` — Lists available models (OpenAI-compatible)
- `POST /v1/chat/completions` — Chat completions (OpenAI-compatible, streaming supported)

## Running

```bash
cd ~/.openclaw/workspace/projects/hermes/polly-router
nohup /opt/homebrew/bin/node server.js > /dev/null 2>&1 &
```

Or in foreground for debugging:

```bash
/opt/homebrew/bin/node server.js
```

Logs are written to `polly-router.log` in the same directory.

## Config

Edit `config.json` to change backends, routing rules, ports, or fallback chain.

## Fallback Chain

If the selected backend is unhealthy (fails health check), the proxy tries backends in this order:

1. muse-glimmer (default)
2. qwen-72b
3. qwen-coder
4. qwen-7b

If all backends are down, returns HTTP 502 with an error message.