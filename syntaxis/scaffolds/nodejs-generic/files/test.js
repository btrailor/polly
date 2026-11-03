'use strict';

// Test suite for {{PROJECT_NAME}}
// Generated from the Syntaxis nodejs-generic scaffold.
// Uses Node.js built-in test runner (node:test).

const { describe, it } = require('node:test');
const assert = require('node:assert');
const { main } = require('../src/index');

describe('{{PROJECT_NAME}}', () => {
  it('main() should return 0 by default', () => {
    const result = main([]);
    assert.strictEqual(result, 0);
  });

  it('main() should accept args', () => {
    const result = main(['--flag', 'value']);
    assert.strictEqual(result, 0);
  });
});