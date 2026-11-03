# {{PROJECT_NAME}}

A design engine project generated from the Syntaxis `design-engine` scaffold.

## Structure

```
{{PROJECT_NAME}}/
├── package.json          # project metadata
├── config.json           # canvas, output, and Syntaxis config
├── src/
│   ├── engine.js         # main engine entry point
│   ├── canvas.js         # canvas abstraction (drawRect, drawCircle, etc.)
│   ├── output.js         # PNG/SVG export
│   └── textures.js       # texture loading and management
└── README.md
```

## Syntaxis integrations

- **Pack:** `spatial-composition` (all technique entries)
- **Hooks:** `js-lint-check` (blocking), `format-check` (non-blocking)
- **Codemap:** enabled (multi-file JS project)
- **Confidence symbols:** 20+ known design engine API calls
- **Context budget:** 12000 tokens (2000 packs, 1500 codemap, 8500 conversation)

## Usage

```bash
# Install dependencies (if any)
npm install

# Run the engine
npm start

# Render and export
npm run render
npm run export
```

## Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `PROJECT_NAME` | `design-engine` | Project name |
| `CANVAS_WIDTH` | `1200` | Default canvas width |
| `CANVAS_HEIGHT` | `1600` | Default canvas height |