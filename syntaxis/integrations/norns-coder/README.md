# Norns Coder consumption path for Spatial Composition

Norns Coder can consume the Spatial Composition pack as a deterministic catalog without loading the JavaScript runtime. The recommended path is:

1. Read `spatial-composition-catalog.json` (generated from the pack) for the list of live entries, technique IDs, lineage, and a deterministic sample output at 600×800.
2. Implement the subset of moves you need as Lua drawing routines keyed by `entry.id`.
3. Use `techniqueIds` for strategy-aware dispatch.
4. When the pack grows, regenerate `spatial-composition-catalog.json` and opt into new entries after Brett's review.

## Files

- `README.md` — this document.
- `generate-catalog.js` — Node script that regenerates `spatial-composition-catalog.json` from the live pack.
- `spatial-composition-catalog.json` — flattened, language-agnostic catalog.

## Regenerate the catalog

```bash
cd ~/.openclaw/workspace/projects/syntaxis
node integrations/norns-coder/generate-catalog.js
```

## Example Lua dispatch

```lua
local catalog = json.decode(io.open('integrations/norns-coder/spatial-composition-catalog.json'):read('*a'))

function draw_spatial_composition_move(id, w, h)
  if id == 'asymmetric-balance' then
    -- draw off-center mass + counterweight
  elseif id == 'modular-grid' then
    -- draw grid cells
  else
    -- fallback: draw bounding field
  end
end

-- strategy -> techniqueIds lookup
for _, entry in ipairs(catalog.entries) do
  for _, tid in ipairs(entry.techniqueIds) do
    -- maintain a map of tid -> {entry ids}
  end
end
```

## Notes

- Derived entries (after promotion) appear automatically in the catalog because the runtime reconstructs them from the manifest.
- The catalog only contains metadata and one deterministic sample per entry; it does not contain code.
- Keep this directory in version control so Norns projects can pin a catalog version.
