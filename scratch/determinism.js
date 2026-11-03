/**
 * Is the A/B deterministic? Same seed + same temperature + same prompt
 * -> same output?
 *
 * If NOT, then every before/after comparison carries run-to-run variance
 * and the 34->19 adverb drop could be noise. This has to be known before
 * any conclusion is drawn.
 */
const http = require('http');

const OLLAMA_HOST = 'localhost';
const OLLAMA_PORT = 11434;

function ollamaChat(model, messages, options = {}) {
  return new Promise((resolve, reject) => {
    const payload = JSON.stringify({
      model,
      messages,
      stream: false,
      options: {
        temperature: options.temperature || 0.7,
        num_ctx: options.num_ctx || 8192,
        seed: options.seed || 42,
      },
    });
    const req = http.request({
      hostname: OLLAMA_HOST,
      port: OLLAMA_PORT,
      path: '/api/chat',
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'Content-Length': Buffer.byteLength(payload) },
      timeout: 300000,
    }, (res) => {
      let data = '';
      res.on('data', (c) => { data += c; });
      res.on('end', () => {
        try { resolve(JSON.parse(data)); } catch (e) { reject(e); }
      });
    });
    req.on('error', reject);
    req.on('timeout', () => { req.destroy(); reject(new Error('timeout')); });
    req.write(payload);
    req.end();
  });
}

async function main() {
  const model = 'qwen2.5-coder:32b';
  const prompt = 'Write a short scene (about 120 words) in which a character discovers something has gone wrong in a place they thought they knew. Keep the point of view consistent.';

  console.log('  same prompt, same seed (42), same temperature (0.7), 4 runs:');
  const seen = new Map();
  for (let i = 1; i <= 4; i++) {
    const t0 = Date.now();
    const r = await ollamaChat(model, [{ role: 'user', content: prompt }], { temperature: 0.7, num_ctx: 8192, seed: 42 });
    const text = (r.message && r.message.content) || '';
    const words = text.split(/\s+/).filter(Boolean).length;
    const hash = text.slice(0, 80);
    if (!seen.has(hash)) seen.set(hash, 0);
    seen.set(hash, seen.get(hash) + 1);
    console.log(`    run ${i}: ${words} words, ${Date.now() - t0}ms, first 50: "${text.slice(0, 50).replace(/\n/g, ' ')}"`);
  }
  console.log(`  distinct outputs: ${seen.size} of 4`);
  console.log('');
  console.log(seen.size === 1
    ? '  => DETERMINISTIC. A before/after comparison is meaningful.'
    : '  => NOT deterministic. Every comparison carries run-to-run variance,');
  if (seen.size !== 1) {
    console.log('     and a single A/B run cannot establish an improvement.');
  }
}

main().catch((e) => { console.error('  ERROR:', e.message); process.exit(1); });
