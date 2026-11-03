'use strict';

// {{PROJECT_NAME}}
// {{PROJECT_DESCRIPTION}}
//
// Generated from the Syntaxis nodejs-generic scaffold.

/**
 * Main entry point.
 * @param {string[]} args - Command-line arguments (excluding node and script path).
 */
// eslint-disable-next-line no-unused-vars
function main(args = []) {
  // eslint-disable-next-line no-console
  console.log('{{PROJECT_NAME}} starting...');
  // Your code here
  return 0;
}

if (require.main === module) {
  const args = process.argv.slice(2);
  const code = main(args);
  process.exit(code ?? 0);
}

module.exports = { main };