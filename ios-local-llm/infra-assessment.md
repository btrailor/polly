# iPhone Local LLM — Infrastructure Assessment

**Date:** 2026-11-13  
**Assessor:** infra-eng (subagent)  
**Scope:** Determine whether Brett's iPhone, already an OpenClaw node, can be configured as a local inference provider for a ~2B-parameter model.

---

## 1. Current iPhone node registration

From `/Users/brettgershon/.openclaw/nodes/paired.json.migrated`:

```json
{
  "97915497bc84f955cbb0a1882c176cc2505f6cbba1b6027cb1b419cd558f1615": {
    "nodeId": "97915497bc84f955cbb0a1882c176cc2505f6cbba1b6027cb1b419cd558f1615",
    "displayName": "iPhone",
    "platform": "iOS 26.5.2",
    "version": "2026.7.2",
    "deviceFamily": "iPhone",
    "modelIdentifier": "iPhone16,1",
    "caps": [
      "canvas", "screen", "camera", "device", "talk", "watch",
      "photos", "contacts", "calendar", "reminders", "motion"
    ],
    "commands": [
      "system.notify",
      "talk.ptt.start", "talk.ptt.stop", "talk.ptt.cancel", "talk.ptt.once",
      "camera.list", "device.status", "device.info", "photos.latest",
      "contacts.search", "calendar.events", "reminders.list",
      "motion.activity", "motion.pedometer"
    ],
    "permissions": {
      "calendar": false, "camera": true, "contacts": false, "location": false,
      "microphone": true, "motion": false, "photos": false, "reminders": false,
      "screenRecording": true, "speechRecognition": true
    },
    "remoteIp": "100.124.115.21",
    "createdAtMs": 1782904878504,
    "approvedAtMs": 1785033353242,
    "lastConnectedAtMs": 1787014362346
  }
}
```

**Key observation:** the iPhone node does **not** advertise `local-inference`, `ollama.chat`, or `ollama.models`.

Across the entire paired-node registry, only one node advertises local inference:

```text
6a098c60c806987039ee1235074e6fa10369c9886f45ccf6345ddcbbec291681: Brett's MacBook Pro (macos)
caps=['system', 'browser', 'local-inference']
commands=['ollama.chat', 'ollama.models']
```

---

## 2. How OpenClaw node-local inference works today

Per `/opt/homebrew/lib/node_modules/openclaw/docs/providers/ollama/node-local-inference.md`:

- Node-local inference is **Ollama-specific**.
- The paired node must run the `openclaw node run` client (macOS, Linux, Windows).
- The node advertises `ollama.models` and `ollama.chat` commands.
- The bundled Ollama plugin exposes the `node_inference` tool to agents.
- Execution hits the node's own loopback Ollama endpoint at `http://127.0.0.1:11434`.
- Discovery uses `/api/tags`, `/api/show`, and `/api/ps`.

Relevant quote:

> "The node commands are available by default on macOS, Linux, and Windows node hosts and remain subject to normal node pairing/command policy."

**iOS is not listed as a supported node-local-inference host.**

---

## 3. Gateway / config view of model providers

From `/Users/brettgershon/.openclaw/openclaw.json`, model providers are all HTTP(S)-based OpenAI-compatible endpoints:

| Provider | baseUrl | Notes |
|----------|---------|-------|
| `polly-router` | `http://127.0.0.1:4200/v1` | routing proxy |
| `ollama-7b/32b/72b` | `http://localhost:11434/v1` | local Ollama on gateway host |
| `ollamapro` | `https://ollama.com/v1` | cloud |
| `openrouter` | `https://openrouter.ai/api/v1` | cloud |
| `llamacpp-32b` | `http://127.0.0.1:4210/v1` | local llama.cpp on gateway host |
| `google` | `https://generativelanguage.googleapis.com/v1beta/openai` | cloud |
| `colibri` | `http://127.0.0.1:8000/v1` | local Colibri server |
| `litellm` | `http://127.0.0.1:8001/v1` | local LiteLLM proxy |

**There is no iOS-specific provider type, no "remote node" provider, and no Apple-MLX or CoreML provider in `models.providers`.** All inference routes terminate at a reachable HTTP server.

---

## 4. Minimal integration architectures if a 2B model runs on the phone

Three realistic paths, ordered from simplest to most invasive:

### Path A: Phone exposes an OpenAI-compatible HTTP endpoint (most plausible)

1. Run an iOS app that hosts a small local LLM (e.g., PocketPal, LLM Farm, a custom MLX-Swift app) and exposes an HTTP server on a Tailscale-routable IP or via localhost port-forwarded through a tunnel.
2. Add a new `models.providers.iphone-local` entry in `openclaw.json` pointing at `http://<iphone-tailnet-ip>:<port>/v1`.
3. Add the model alias to `agents.defaults.models` and `modelPolicy.allow`.

**Pros:** fits existing OpenClaw provider model; no node code changes.
**Cons:** iOS background execution kills an HTTP server quickly; app must stay foreground or use background modes; inbound connection to phone is non-trivial over cellular.

### Path B: Extend the iOS OpenClaw node with local-inference commands

1. OpenClaw iOS app would need to bundle an inference runtime (MLX Swift, llama.cpp via Swift, or call an on-device model) and implement `ollama.models`/`ollama.chat`-equivalent commands.
2. Gateway dispatches `node_inference` tool calls to the iPhone the same way it dispatches to the MacBook Pro today.

**Pros:** consistent with existing node-local-inference semantics; works through the existing paired-node WebSocket.
**Cons:** requires changes to the official iOS app (or a custom build); Apple RAM/thermal limits apply; model distribution and quantization must be solved.

### Path C: Agent-initiated short tasks via existing node commands

If the iPhone simply has an LLM app installed but no integration, an agent could not invoke it directly unless the app exposes Shortcuts, a URL scheme, or an MCP server. No such integration exists today.

---

## 5. Blockers

| # | Blocker | Severity |
|---|---------|----------|
| 1 | iOS node does not advertise `local-inference` / Ollama commands; iOS is not a supported node-local-inference host per docs. | Hard |
| 2 | No CoreML / MLX / mobile model provider exists in `models.providers`. | Hard |
| 3 | iOS background execution limits make a persistent on-device HTTP server impractical without app foreground or special background modes. | Hard |
| 4 | Apple platform restrictions on downloading/running unsigned executable models (must go through App Store or TestFlight for a custom app). | Hard |
| 5 | RAM ceiling on iPhone: even a 2B model at 4-bit quant is ~1.2–1.5 GB weights + KV-cache overhead. Fits modern iPhones but not trivial. | Medium |
| 6 | Thermal throttling will reduce sustained inference throughput. | Medium |
| 7 | Battery impact of running an LLM on-device. | Medium |

---

## 6. Security considerations

- Inbound network path to a phone is generally undesirable. Prefer WebSocket-through-Gateway (Path B) over exposing a phone HTTP port (Path A).
- If an HTTP endpoint is exposed, it must be bound to the Tailscale interface, authenticated (not just LAN), and ideally proxied through the Gateway rather than reachable directly from the internet.
- Model files are large binaries; download/update integrity matters.
- On-device inference keeps prompts local, which is a privacy win, but any forwarding to the Gateway reintroduces the usual trust boundary.

---

## 7. Next concrete step

If Brett wants to pursue this, the lowest-friction experiment is **Path A with an existing App-Store LLM app that exposes an API**, or a **custom TestFlight build using MLX Swift** that binds to the existing OpenClaw node WebSocket and implements the `ollama.models`/`ollama.chat` command surface.

Before any build:

1. Confirm whether the official OpenClaw iOS app roadmap includes on-device inference (no public signal found in installed docs).
2. If a custom build is acceptable, scope a minimal Swift test app that:
   - loads a 2B 4-bit quantized model (e.g., Qwen2.5-1.5B / 3B, or SmolLM2 1.7B),
   - exposes an OpenAI-compatible `/v1/chat/completions` endpoint,
   - runs only while foreground or via a background-task mode,
   - and is reachable over Brett's Tailnet.
3. Add the matching provider entry to `openclaw.json` as a proposal (not a direct edit per workspace policy).

---

## 8. Verdict

> **Not possible today with stock OpenClaw + App Store iOS app.**
>
> The iPhone is a paired OpenClaw node for device capabilities (camera, screen, talk, etc.) but **not** an inference node. OpenClaw's only node-local inference path is Ollama on macOS/Linux/Windows.
>
> Achievable with custom work: either an on-phone OpenAI-compatible endpoint wired into `models.providers`, or an extended iOS node that implements the Ollama-style command pair. The former is closer to existing OpenClaw patterns; the latter is architecturally cleaner but requires modifying the iOS node runtime.

