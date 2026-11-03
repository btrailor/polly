# Local AI Harness: Research & Recommendation Report

**Date:** 2026-06-28  
**Context:** Subagent research for a local-first AI system where finely tuned directory structures ("file spaces") feed a model harness through context reconstruction. No code built yet.

## Executive Summary

A practical phase-1 architecture is a **local chat/RAG hub centered on Open WebUI**, with **Ollama or llama.cpp** as the on-device inference provider and **a custom lightweight "file-space" context injector** that turns a directory tree into prompt context. For cross-node sync, **Syncthing** provides a proven, TLS-secured, device-whitelisted network of trust; its discovery/relay trade-offs map cleanly to the design.

Recommended starting stack:
- **Inference:** Ollama on Apple Silicon (fastest path to working); keep llama.cpp server as an advanced fallback.
- **Chat/RAG UI:** Open WebUI, configured against the local Ollama/llama.cpp endpoint.
- **Context reconstruction:** A small custom directory-tree → context builder (markdown or structured text), plus Open WebUI Knowledge collections / simple vector store when semantic retrieval is needed.
- **Sync / network-of-trust:** Syncthing, with global discovery and relays disabled or locked to private relays, and folders pinned by device ID.
- **Security posture:** Treat file spaces as untrusted input; validate paths, keep inference on localhost, and encrypt data at rest and in transit.

## 1. Local LLM Runners

| Runner | Pros | Cons | Best For |
|--------|------|------|----------|
| **Ollama** | One-command model pull/run; great macOS/Apple Silicon support; OpenAI-compatible API; Modelfiles for tuning; parallel/concurrent clients supported | Less fine-grained quantization control; hides some llama.cpp knobs | Phase-1 prototype and day-to-day use |
| **llama.cpp (server)** | Maximum control over quantization, context size, batching, Metal/NEON backend; very fast on Apple Silicon | More setup; manual model acquisition and CLI flags | Power users, specific model sizes, benchmarking |
| **LM Studio** | Polished GUI, built-in model search, local server mode | GUI-first, less headless/automation-friendly | Users who prefer a desktop app |
| **LocalAI** | All-in-one API gateway with embeddings, image, audio, TTS, etc. | Heavier, more moving parts, can be overkill for a prototype | Unified API when multiple modalities matter |

**Recommendation:** Start with **Ollama** because it minimizes the time to a working local harness on Apple Silicon. Add **llama.cpp server** later if you need tighter quantization/context tuning.

### Small-model notes on Apple Silicon
- 8 GB unified memory is tight for anything beyond ~3B–7B parameters at reasonable context lengths.
- 16–24 GB RAM (M2/M3 Pro/Max) can comfortably run 8B–13B Q4_K_M / Q5_K_M models and small embedding models.
- Metal backend in llama.cpp/Ollama uses ANE/Metal well; ARM builds are native and fast.
- Good starter models: `llama3.2`, `qwen3`, `phi4`, `mistral-small`, `deepseek-r1` distilled variants. Prefer instruction-tuned models for chat/RAG.

## 2. Context Reconstruction / RAG

The user's concept is "finely tuned directory structures with context reconstruction." This can be layered:

### Layer A: Directory-tree context injection (simplest)
Generate a structured representation of a file space and inject it into the prompt:
```text
FILE SPACE: ~/notes/projects/polly
- README.md (1.2 kB, updated 2026-06-28)
- notes/
  - local-ai-harness-research-2026-06-28.md
  - ...

[selected file contents]
```
This gives the model structure, metadata, and selected content without needing a vector DB.

### Layer B: Semantic retrieval (when needed)
Use a small local embedding model to chunk and index files, then retrieve top-k chunks. Options:
- Open WebUI **Knowledge** collections (built-in RAG pipeline)
- Lightweight vector stores: Chroma, LanceDB, Qdrant (single-binary)
- Custom pipeline with `sentence-transformers`/`fastembed` + FAISS/Annoy

### Layer C: Open WebUI Tools / Functions
Open WebUI supports **Tools** (Python/Valve filters) that can call external code. A tool could:
- Read a directory tree on demand
- Return file contents to the chat
- Reconstruct context before the LLM sees it

This is the cleanest integration path because it lets the directory structure be tuned on disk and fed into the model at chat time.

### Pros/cons
| Approach | Pros | Cons |
|----------|------|------|
| Tree-only context injection | Deterministic, no DB, works with huge context models | Can overflow context window; no semantic search |
| Built-in Open WebUI Knowledge | Easy UI, supports uploads, chunking, embeddings | Less control over directory-tree structure; tied to Open WebUI |
| Custom context builder + vector DB | Most flexible; can tune chunking, metadata, retrieval | More code to maintain |
| Open WebUI Tool | Live, on-demand; can be reused across chats | Requires function/tool plumbing |

**Recommendation:** Phase 1 uses a **custom directory-tree context builder** written in Python/Node, invoked as an **Open WebUI Tool**, plus optional **Knowledge collections** for larger corpora. This keeps the "finely tuned directory" as the single source of truth.

## 3. Security Considerations for Cross-Node / Network-of-Trust Sync

Syncthing's model is a good reference:
- **Device-to-device TLS** with certificate pinning (Device ID = SHA-256 fingerprint of cert).
- **Explicit whitelist:** Only listed devices can connect; an attacker cannot join uninvited.
- **Block-level integrity:** Files are split into blocks; SHA-256 hashes verify every block.
- **Discovery trade-off:** Global discovery and public relays make NAT traversal easy but leak Device IDs and IPs to relay/discovery operators. They can be disabled for a private network.
- **Relaying:** End-to-end encrypted even when bouncing through a relay; relay sees traffic volume, not content.

Apply these principles to the AI harness:
1. Bind inference and UI to `localhost` / a private network interface by default.
2. If exposing across nodes, put Open WebUI/Ollama behind a reverse proxy with mTLS or a Wireguard/Tailscale mesh, or use Syncthing only for file sync and keep inference local.
3. Never sync vector DB / index files blindly; rebuild indexes locally from the canonical file space to avoid version skew.
4. Sanitize file paths and contents before injecting into prompts; treat synced data as untrusted.
5. Encrypt the underlying file space at rest (FileVault/APFS encrypted, LUKS, etc.).
6. Keep model weights in a non-synced, local cache; only sync source data and configuration.

**TigerBeetle-style takeaways:** Be explicit about failure modes, prefer correctness over convenience, keep state small and auditable, and make the security model obvious (device IDs, pinned certs, local inference).

## 4. Phase-1 Prototype Plan (no code yet)

### Goals
- Run a local chat interface against a local LLM.
- Feed a user-controlled directory into the chat via context reconstruction.
- Sync the directory to at least one other trusted node securely.

### Week 1–2: Inference + UI
1. Install Ollama on the primary Apple Silicon Mac.
2. Pull a starter model (e.g., `ollama pull llama3.2` or `qwen3:7b`).
3. Run Open WebUI as a container or local install, pointing it at `http://localhost:11434`.
4. Verify chat and Knowledge collection behavior.

### Week 2–3: Context builder
1. Pick one real file space (e.g., `~/notes/projects/polly`).
2. Design a small directory-to-context format: tree header + selected file contents, with size/line limits.
3. Prototype a Python/Node script that:
   - Walks the directory
   - Respects `.gitignore` / an allowlist
   - Produces a markdown or JSON context block
4. Wire it as an Open WebUI Tool so a chat can call `load_file_space(path)`.

### Week 3–4: Sync layer
1. Install Syncthing on the primary Mac and one other trusted node.
2. Disable global discovery and public relays, or run a private relay.
3. Pair devices by Device ID and share only the canonical file-space folder.
4. Test conflict resolution (Syncthing's `.stversions` or ignore patterns).
5. Verify that the context builder on each node produces the same output for the same synced tree.

### Week 5: Hardening + measurement
1. Measure tokens/second and context-window usage with the chosen model.
2. Add basic prompt-injection guardrails in the tool (path validation, file-size caps, blocklist).
3. Document the trust model and backup strategy.
4. Decide whether to add a vector DB in phase 2 based on corpus size and retrieval quality.

## 5. Open Questions

- What is the expected size of a file space? (hundreds of files vs. tens of thousands)
- Is the primary use case chat Q&A, code generation, long-form writing, or multi-modal?
- Which nodes need to run inference vs. only sync data?
- Should context reconstruction be deterministic and versioned, or dynamic per chat?
- Are there existing directory conventions (e.g., Obsidian vault, project wiki, Git repos) that the harness should respect?

## 6. References Consulted

- Open WebUI docs: getting-started, quick-start, provider setup (Ollama, llama.cpp, OpenAI-compatible, vLLM), features/tips, tutorials, Knowledge, Tools, FAQ.
- GitHub: open-webui/oikb README and guide; open-webui discussions on file spaces / directory tree context.
- Ollama: model library, blog posts on parallel requests / concurrency.
- llama.cpp: README, build docs, server docs, performance discussions, Apple Silicon discussions.
- LM Studio docs and LocalAI docs/feature pages (high-level).
- Syncthing docs: FAQ, Security, Relaying, Syncing.
- TigerBeetle: `TIGER_STYLE.md` (security/correctness philosophy).

---

*Saved to:* `.openclaw/tmp/projects/polly/notes/local-ai-harness-research-2026-06-28.md`
