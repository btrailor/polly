"""Fix the A/B's context window: the pack did not fit.

MEASURED 2026-11-03. The runner hardcoded `num_ctx: 8192`, but the
creative-prose pack injects 41,425 chars ≈ 10,356 tokens, plus the
prompt and the response budget. So the REQUEST was larger than the
context the runner asked for.

Two consequences, and the second is the serious one:

  1. The long prompts hung. An ESTABLISHED connection with the ollama
     runner at 0% CPU, nothing arriving. Fixed separately with a request
     timeout.

  2. THE MEASUREMENT WAS WRONG. When the prompt exceeds the context,
     ollama truncates -- and it truncates from the FRONT, which is
     where the PACK is. So on the prompts that did run, the model may
     have been shown a pack with its opening sections cut off. Every
     earlier A/B result was taken under a context that silently did not
     hold the whole pack.

The model supports 32768 (qwen2.context_length), so the runner was
asking for a quarter of what it could have had.

The fix:
  - num_ctx becomes a CLI flag (--num-ctx), defaulting to 32768
  - the runner MEASURES the injection and refuses to run if the pack
    plus the prompt plus the response budget does not fit the context,
    rather than silently truncating
  - the report states the context window used

A silent truncation is worse than a failure, because it produces a
number that looks like a measurement and is not.
"""
from pathlib import Path

p = Path('/Users/brettgershon/.openclaw/workspace/projects/syntaxis/scripts/run-ab-validation.js')
s = p.read_text()

# 1. num_ctx as a flag.
old = """      options: {
        temperature: options.temperature || 0.7,
        num_ctx: options.num_ctx || 8192,"""
new = """      options: {
        temperature: options.temperature || 0.7,
        num_ctx: options.num_ctx || NUM_CTX,"""
assert old in s, 'options anchor'
s = s.replace(old, new, 1)

# 2. The constant.
old = """const REQUEST_TIMEOUT_MS = parseInt(getArg('timeout-ms', '600000'), 10) || 600000;"""
new = """const REQUEST_TIMEOUT_MS = parseInt(getArg('timeout-ms', '600000'), 10) || 600000;

// Context window.
//
// Measured 2026-11-03: this was hardcoded at 8192, but the
// creative-prose pack injects 41,425 chars (~10,356 tokens). A request
// larger than the context is TRUNCATED by ollama -- from the FRONT,
// which is where the pack sits. So the model was not always seeing the
// whole pack, and the A/B was measuring a truncated pack without
// saying so.
//
// The model supports 32768 (qwen2.context_length), so the runner was
// asking for a quarter of what it could have had.
const NUM_CTX = parseInt(getArg('num-ctx', '32768'), 10) || 32768;"""
assert old in s, 'timeout anchor'
s = s.replace(old, new, 1)

# 3. Use it at both call sites.
s = s.replace(
    "await ollamaChat(MODEL, messagesA, { temperature: 0.7, num_ctx: 8192, seed: 42, numPredict: cap });",
    "await ollamaChat(MODEL, messagesA, { temperature: 0.7, num_ctx: NUM_CTX, seed: 42, numPredict: cap });")
s = s.replace(
    "await ollamaChat(MODEL, messagesB, { temperature: 0.7, num_ctx: 8192, seed: 42, numPredict: cap });",
    "await ollamaChat(MODEL, messagesB, { temperature: 0.7, num_ctx: NUM_CTX, seed: 42, numPredict: cap });")

# 4. Refuse to run when the pack does not fit.
old = """    const doNots = extractDoNots(injected);
    console.log(`Extracted ${doNots.length} DO NOT rules from pack`);"""
new = """    const doNots = extractDoNots(injected);
    console.log(`Extracted ${doNots.length} DO NOT rules from pack`);

    // GUARD: the pack must fit in the context, with room for the prompt
    // and the response. Otherwise ollama truncates from the front --
    // which is where the pack is -- and the run measures a truncated
    // pack without saying so. A silent truncation is worse than a
    // failure, because it produces a number that looks like a
    // measurement and is not.
    {
      const packTokens = Math.ceil(packChars / 4);
      const longestPrompt = PROMPTS.reduce((m, p) => Math.max(m, (p.prompt || '').length), 0);
      const promptTokens = Math.ceil(longestPrompt / 4);
      const maxCap = PROMPTS.reduce((m, p) => Math.max(m, p.numPredict || NUM_PREDICT || 0), 0);
      const needed = packTokens + promptTokens + maxCap + 64; // 64 = chat overhead
      console.log(`Context: ${NUM_CTX} tokens (pack ~${packTokens} + prompt ~${promptTokens} + response ~${maxCap})`);
      if (needed > NUM_CTX) {
        console.error('');
        console.error(`  ERROR: the pack does not fit the context.`);
        console.error(`    need ~${needed} tokens, have ${NUM_CTX}.`);
        console.error(`    Raise --num-ctx (the model supports up to 32768) or shorten the pack.`);
        console.error('    Running anyway would TRUNCATE THE PACK FROM THE FRONT and');
        console.error('    silently measure a partial pack.');
        process.exit(2);
      }
    }"""
assert old in s, 'donot anchor'
s = s.replace(old, new, 1)

# 5. State the context in the report.
old = "  **Method:** Direct API calls to /api/chat, identical seed (42), temperature (0.7), num_ctx (8192). Run A injects pack"
new = "  **Method:** Direct API calls to /api/chat, identical seed (42), temperature (0.7), num_ctx (${NUM_CTX}). Run A injects pack"
assert old in s, 'method anchor'
s = s.replace(old, new, 1)

p.write_text(s)
print('  num_ctx is now a flag, and the runner refuses a pack that does not fit')
