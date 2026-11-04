#!/usr/bin/env node
'use strict';

/**
 * Exercise the plugin's handler directly.
 *
 * The plugin is installed and enabled, but the hook did not fire on the
 * live run. Two candidate causes:
 *   1. the plugin module failed to load (the `openclaw` package was not
 *      resolvable from the plugin's directory) -- FIXED with a
 *      node_modules symlink
 *   2. the handler returns the wrong shape, so the harness ignores it
 *
 * This invokes the registered handler with a synthetic event, so cause
 * (2) is settled without another live run.
 */

const path = require('path');
const fs = require('fs');

let PASS = 0;
let FAIL = 0;
function check(name, condition, detail = '') {
  if (condition) { PASS++; console.log(`  [PASS] ${name}`); }
  else { FAIL++; console.log(`  [FAIL] ${name}${detail ? ' — ' + detail : ''}`); }
}

const PLUGIN = path.join(__dirname, '..', 'plugins', 'prose-self-check', 'index.ts');

console.log('=== the plugin module loads and registers a handler ===');
(async () => {
  let mod;
  try {
    mod = await import(PLUGIN);
  } catch (e) {
    check('the plugin module loads', false, e.message.split('\n')[0]);
    process.exit(1);
  }
  check('the plugin module loads', true);
  check('it exports a default plugin entry', !!mod.default && mod.default.id === 'prose-self-check');

  let registered = null;
  const api = {
    on(name, handler, opts) {
      registered = { name, handler, opts };
    },
  };
  mod.default.register(api);
  check('register() attaches a handler', !!registered);
  check('the handler is on before_agent_finalize',
    registered && registered.name === 'before_agent_finalize',
    registered ? registered.name : 'none');

  console.log('');
  console.log('=== the handler returns the right shape ===');
  const ctx = { agentId: 'creative-prose-specialist' };

  // The specialist's live output, which FAILS the explain-subtext check.
  const proseFile = path.join(__dirname, '..', 'reports', 'specialist-outputs',
    'scene-return-2026-11-03.txt');
  const prose = fs.readFileSync(proseFile, 'utf8');

  const result = await registered.handler({ lastAssistantMessage: prose }, ctx);
  check('a failing draft produces a result', !!result);
  check('the action is "revise"', result && result.action === 'revise',
    result ? result.action : 'none');
  check('the reason names the violated rules',
    result && /violates/i.test(result.reason) && /explain the subtext/i.test(result.reason),
    result ? result.reason.slice(0, 120) : '');
  check('the reason includes the evidence',
    result && /evidence:/i.test(result.reason));
  check('the revision is bounded',
    result && result.retry && result.retry.maxAttempts >= 1 && result.retry.maxAttempts <= 3,
    result && result.retry ? String(result.retry.maxAttempts) : 'none');
  check('the idempotency key is stable',
    result && result.retry && typeof result.retry.idempotencyKey === 'string');

  console.log('');
  console.log('=== a CLEAN draft produces nothing ===');
  const clean = 'She set the cup down too hard. The clock ticked on the mantel. ' +
    'Outside, the rain started, and she did not look up.';
  const cleanResult = await registered.handler({ lastAssistantMessage: clean }, ctx);
  check('a clean draft produces no revision',
    cleanResult === undefined || cleanResult === null,
    cleanResult ? JSON.stringify(cleanResult).slice(0, 120) : '');

  console.log('');
  console.log('=== the scope check does not bail when the agent is unknown ===');
  {
    // THE BUG THIS PINS: the first version computed
    //   ctx?.agentId ?? event?.agentId ?? ""
    // and "" is not in AGENT_SCOPE, so the handler returned early and
    // NEVER CHECKED ANYTHING. It looked correct -- enabled, registered
    // -- while measuring nothing.
    //
    // So an unknown agent must be CHECKED, not skipped.
    const noAgent = await registered.handler({ lastAssistantMessage: prose }, {});
    check('an unknown agent IS checked (not silently skipped)',
      noAgent !== undefined && noAgent !== null,
      'the handler bailed because it could not identify the agent');
    check('the unknown-agent check finds the violation',
      noAgent && noAgent.action === 'revise');

    // The session key is the reliable fallback.
    const viaSessionKey = await registered.handler(
      { lastAssistantMessage: prose },
      { sessionKey: 'agent:creative-prose-specialist:main' });
    check('the agent id is recovered from the session key',
      viaSessionKey !== undefined && viaSessionKey !== null,
      'the session key fallback did not identify the agent');
  }

  console.log('');
  console.log('=== the LENGTH target is read from the prompt ===');
  {
    // MEASURED 2026-11-03: the specialist's first live output ran 462
    // words against the ~300 asked for. The pack says nothing about
    // length, so only the hook can catch it -- it sees both the prompt
    // and the answer.
    const longProse = Array.from({ length: 460 }, (_, i) => `word${i}`).join(' ');
    const prompt = { role: 'user', content: 'Write a scene (about 300 words) in which...' };

    const over = await registered.handler(
      { lastAssistantMessage: longProse, messages: [prompt] }, ctx);
    check('an overlong draft requests a revision',
      over !== undefined && over !== null);
    check('the reason names the word target',
      over && /about 300 words/i.test(over.reason),
      over ? over.reason.slice(0, 120) : '');

    const onTarget = Array.from({ length: 300 }, (_, i) => `word${i}`).join(' ');
    const ok = await registered.handler(
      { lastAssistantMessage: onTarget, messages: [prompt] }, ctx);
    check('a draft at the target requests nothing',
      ok === undefined || ok === null,
      ok ? JSON.stringify(ok).slice(0, 100) : '');

    // "About N words" is approximate, so a small overrun must not fire.
    const slightlyOver = Array.from({ length: 340 }, (_, i) => `word${i}`).join(' ');
    const slight = await registered.handler(
      { lastAssistantMessage: slightlyOver, messages: [prompt] }, ctx);
    check('a small overrun is within tolerance and requests nothing',
      slight === undefined || slight === null,
      'the tolerance band is too tight');

    // No target in the prompt -> no length check.
    const noTarget = await registered.handler(
      { lastAssistantMessage: longProse, messages: [{ role: 'user', content: 'write something' }] },
      ctx);
    check('with no word target there is no length check',
      noTarget === undefined || noTarget === null);

    // THE STALE TARGET BUG. The session history holds every earlier
    // prompt, so the hook must take the LATEST one. The first version
    // scanned forward and took the first match, so asking for 250 after
    // an earlier 300 made it enforce the stale 300.
    const stale = await registered.handler(
      {
        lastAssistantMessage: Array.from({ length: 250 }, (_, i) => `w${i}`).join(' '),
        messages: [
          { role: 'user', content: 'Write a scene (about 300 words) ...' },
          { role: 'assistant', content: 'earlier answer' },
          { role: 'user', content: 'Write a scene (about 250 words) ...' },
        ],
      },
      ctx);
    // 250 words is fine against a 250 target; against a stale 300 it
    // would be 50 under, which is inside the 75-word tolerance too --
    // so use a case that separates them: 200 words.
    const stale200 = await registered.handler(
      {
        lastAssistantMessage: Array.from({ length: 200 }, (_, i) => `w${i}`).join(' '),
        messages: [
          { role: 'user', content: 'Write a scene (about 300 words) ...' },
          { role: 'assistant', content: 'earlier answer' },
          { role: 'user', content: 'Write a scene (about 250 words) ...' },
        ],
      },
      ctx);
    check('the LATEST prompt\'s target is used, not a stale earlier one',
      stale200 === undefined || stale200 === null,
      'the hook enforced an earlier prompt\'s word target');
    check('a stale-target check that fires would be wrong',
      stale === undefined || stale === null);
  }

  console.log('');
  console.log('=== other agents are out of scope ===');
  const other = await registered.handler({ lastAssistantMessage: prose },
    { agentId: 'some-other-agent' });
  check('a non-scoped agent is not checked',
    other === undefined || other === null);

  console.log('');
  console.log('=== a tool-call blob is not treated as prose ===');
  const blobResult = await registered.handler(
    { lastAssistantMessage: '{"name": "write", "arguments": {"path": "/tmp/x", "content": "a"}}' },
    ctx);
  check('a tool-call blob is not checked as prose',
    blobResult === undefined || blobResult === null);

  console.log('');
  console.log(`passed ${PASS}, failed ${FAIL}`);
  process.exit(FAIL > 0 ? 1 : 0);
})();
