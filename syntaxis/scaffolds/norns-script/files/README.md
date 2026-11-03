# {{PROJECT_NAME}}

A monome norns Lua script generated from the Syntaxis `norns-script` scaffold.

## Structure

- `{{PROJECT_NAME}}.lua` — the main script file with correct norns lifecycle structure
- Engine: `{{ENGINE_NAME}}`
- Params: scale, root, density, randomize trigger
- Screen: basic redraw showing title and density

## Syntaxis integrations

- **Pack:** `norns-lua` (all 5 pattern entries: lifecycle, params, engine, screen, clock)
- **Hooks:** `lua-syntax-check`, `import-resolution-check`
- **Codemap:** disabled (single-file project)
- **Confidence symbols:** 30+ known norns API calls
- **Context budget:** 8000 tokens (3000 packs, 5000 conversation)

## Development

1. Copy this script to your norns (or use norns Coder).
2. Edit `{{PROJECT_NAME}}.lua` to add your logic.
3. The `lua-syntax-check` hook will catch syntax errors on save.
4. The `norns-lua` pattern pack provides DO NOT rules and correct patterns.

## Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `PROJECT_NAME` | `untitled` | Script name (filename + title) |
| `ENGINE_NAME` | `PolyPerc` | norns engine name or `none` |