# iPhone Local 2B LLM Feasibility Report

## Article Summary

XDA article: **"My phone runs a local 2B model that searches the web, and Perplexity feels pointless now"** (Nolen Jonker, 2026-11-02).

The author's actual setup:
- **App:** Noema (iOS-only).
- **Model:** Qwen 3.5 2B at Q4_K_M quantization.
- **Device:** Base iPhone 16 (8 GB RAM).
- **Model size on disk:** ~1.28 GB.
- **Web search:** toggled on in Noema; Noema Search (a SearXNG instance) scrapes top Brave results and feeds the model only short, relevant text passages rather than whole pages.
- **Tools also enabled:** Current Date (to compensate for training cutoff).
- **Reasoning/Thinking:** kept off for this small model to avoid rambling.

Core argument: a 2B model can't memorize much, but with tool-calling web search it can "read" the web on demand, making it adequate for quick lookups without subscriptions or cloud privacy trade-offs. The author treats 2B as the floor for reliable tool calling; Qwen 3.5 0.8B scored 25.3% on the Berkeley Function-Calling Leaderboard vs. 43.6% for the 2B variant.

## Current iOS Local LLM Options (2026)

| App | Platforms | Engine / formats | Standout features | Best for |
|-----|-----------|------------------|-------------------|----------|
| **Noema** | iOS, iPadOS, macOS, visionOS | GGUF, MLX, ExecuTorch, Core ML, Apple Foundation Models | On-device RAG (PDF/EPUB), tool calling, web search via SearXNG, Hugging Face integration, Local API on Mac (OpenAI/Anthropic-compatible endpoints) | Apple-only users wanting a polished local + web-search experience |
| **PocketPal AI** | iOS, Android | llama.cpp (Metal) GGUF | Mobile-first offline inference, background/widge support, Hugging Face models | Simple GGUF on-device chat |
| **LLM Hub / LLM Farm** | iOS, Android | varies | Web search built into chat; cross-platform | Users who want web search in a cross-platform app |
| **SwiftLM** | iOS | mlx-swift | Native Swift MLX app focused on running Qwen3 on iPhone | MLX/Qwen enthusiasts |
| **MLC Chat** | iOS, Android | MLC LLM / TVM | Supports Qwen 3.8 and other models | Flexible on-device model serving |
| **Local LLM (Android)** | Android | Gemma 4 (E2B/E4B) | Web search with confirmation, runs on 6–8 GB RAM phones | Android-only reference |
| **Off Grid** | Android | — | Recommended Android alternative to Noema | Android-only reference |

## Practical Model Sizes for Modern iPhones

Rough practical floor based on the research:
- **2B parameters at Q4_K_M** (~1.0–1.5 GB on disk) is the usable minimum for tool-calling + web search on an 8 GB RAM iPhone.
- **Qwen 1.5B / 1.7B at 4-bit** also runs well on 6 GB RAM iPhones; a good speed/quality balance.
- **Qwen 3 4B** needs ~8 GB RAM devices and is slower but more capable.
- **Gemma 4 E2B/E4B** variants target 6 GB / 8 GB Android RAM; analogous iOS equivalents would be ~2B–4B quants.
- **Quantization:** 4-bit (Q4_K_M / Q4_0) generally preserves reasoning; below ~3 bits knowledge recall can collapse.

Performance expectation (anecdotal/article):
- Qwen 3.5 2B Q4 on iPhone 16: fast enough for quick answers; exact tok/s not stated, but comparable PocketPal reports ~10–15 tok/s for Phi-4 Mini on iPhone 16 Pro.

## Web-Search Integration Mechanisms

Options observed:
1. **Built-in app web search** (Noema, LLM Hub): app handles scraping/retrieval and feeds snippets to the model. Noema uses a self-hosted SearXNG-compatible endpoint.
2. **Tool calling / function calling** by the local model: the app exposes a `web_search` tool; the model decides when to invoke it. This is the key capability that makes tiny models useful.
3. **MCP (Model Context Protocol) servers / skills**: OpenClaw nodes can publish MCP tools; in principle a node could expose a local search tool, but this is a gateway-level integration, not an iOS app-level one.
4. **OpenAI-compatible local API**: Noema Mac supports this; iOS does not appear to expose it due to background/networking restrictions.

## Feasibility Summary

- **On-device local 2B is real and practical** on a base iPhone 16 / 8 GB RAM using apps like Noema.
- **The unlock is not the model size, it's tool-calling web search.** Without web search, a 2B model is forgetful and stale. With web search, it becomes a competent quick-lookup assistant.
- **Privacy/offline benefit:** model runs locally; search still needs network (unless fully offline documents/RAG).
- **Cost:** no subscription for the model; web search via SearXNG/Brave may have rate limits unless self-hosted.
- **Not a replacement for cloud LLMs** on multi-step reasoning or complex tasks.

## Caveats

- App store policies, model availability, and exact quantization names change frequently; verify in the app before downloading large models.
- "Local API" (OpenAI-compatible server) is available on Noema for Mac, not confirmed on iOS, which limits drop-in OpenClaw integration today.
- iOS background execution would likely prevent an always-on local inference server; on-demand invocation via a node command/MCP is more realistic than a persistent HTTP provider.

## Sources

- XDA article (primary source), fetched 2026-11-13.
- Web search results for iOS local LLM apps, Noema docs, mlx-swift/Qwen on iPhone, llama.cpp iOS integration.
