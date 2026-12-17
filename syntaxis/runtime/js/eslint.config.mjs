// ESLint flat config for the Syntaxis runtime.
//
// The shared pre-validation hook (js-lint-check.sh) falls back to a
// generated temp config when a project has no config of its own. That
// fallback assumes ES modules and browser globals, so it reports
// `__dirname` as undefined in these CommonJS files even though Node
// defines it at runtime. Supplying a real project config makes the hook
// check these files the way they actually run.

export default [
  {
    files: ["**/*.js", "**/*.cjs"],
    languageOptions: {
      sourceType: "commonjs",
      ecmaVersion: 2022,
      globals: {
        __dirname: "readonly",
        __filename: "readonly",
        console: "readonly",
        module: "writable",
        exports: "writable",
        require: "readonly",
        process: "readonly",
        Buffer: "readonly",
        globalThis: "readonly",
      },
    },
    rules: {
      "no-unused-vars": "error",
      "no-undef": "error",
      "no-console": "warn",
      semi: "error",
      "no-extra-semi": "error",
    },
  },
];
