# {{PROJECT_NAME}}

{{PROJECT_DESCRIPTION}}

Generated from the Syntaxis `nodejs-generic` scaffold.

## Structure

```
{{PROJECT_NAME}}/
├── package.json           # project metadata, scripts
├── eslint.config.mjs      # ESLint flat config
├── .prettierrc            # Prettier config
├── .gitignore
├── src/
│   └── index.js           # main entry point
├── test/
│   └── index.test.js      # test suite (Node.js built-in runner)
└── README.md
```

## Syntaxis integrations

- **Packs:** none (generic project)
- **Hooks:** `js-lint-check` (blocking), `import-resolution-check` (blocking), `format-check` (non-blocking), `statement-detection-check` (non-blocking)
- **Codemap:** enabled (multi-file JS project)
- **Confidence symbols:** 25+ known Node.js API calls and built-in modules
- **Context budget:** 10000 tokens (0 packs, 1500 codemap, 8500 conversation)

## Usage

```bash
# Install dependencies
npm install

# Run
npm start

# Test
npm test

# Lint
npm run lint

# Format
npm run format
```

## Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `PROJECT_NAME` | `my-project` | npm package name (kebab-case) |
| `PROJECT_DESCRIPTION` | `A Node.js project` | One-line description |