# Fallbacks Hide Failure — Measure First Attempt

Any system with retry/fallback chains will report near-100% success while rotting underneath. The number that matters is first-attempt success, and the second number is chain depth.

## Rules

1. When assessing reliability of anything with fallbacks (router, provider chain, cron with retries), report first-attempt success rate and fallback-depth distribution, never completion rate alone.
2. Compute error rate as `errors / (requests + errors)` — errors can exceed requests when one request burns multiple providers.
3. A provider/dependency that fails identically N times in a row is dead, not flaky. After 3 consecutive auth failures (401), remove it from the chain until fixed; after 5 consecutive rate-limits (429), skip it for a cooldown. Do not let the chain keep paying the latency tax.
4. Check that request shape matches provider limits before blaming the provider: if 99% of requests exceed a provider's size gate, the routing config is wrong, not the provider.
5. Latency of the fallback path is user-facing cost. A "successful" request that walked 5 providers in 95 seconds is a failure by any honest measure. Alert on chain depth > 2.

## Worked example

`polly-router-weekly-audit-2026-06-08.md`: "The router achieves 100% completion rate through aggressive fallback chaining, but the 46.9% first-attempt failure rate indicates severe provider chain instability." On June 8 alone: 91 errors in 35 requests — 2.6 errors per request. DeepSeek had failed with 401 twenty-one consecutive times and was still in the chain ("DeepSeek is completely non-functional — remove from chain or fix API key"). The audit's worst-case trace: budget-skip Groq → budget-skip Cerebras → Google 503 → DeepSeek 401 → OpenRouter 429 → Mistral 429 → local Ollama success after 95,025ms. And the shape mismatch: "99.4% of completions had requestChars > 50K" against Groq/Cerebras gates of 28–30K — the router was systematically offering requests to providers that could not take them. None of this was visible in the completion rate.
