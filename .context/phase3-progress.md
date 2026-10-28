# Phase 3 Progress — Wire Syntaxis to RAG

Status: **complete**  
Date: 2026-09-04  
Agent: direct execution (no delegation)

## 1. Indexer

### Deliverable: `~/.openclaw/skills/knowledge/src/syntaxis_indexer.py`

Created a standalone indexer that:

- Scans `~/.openclaw/workspace/projects/syntaxis/packs/*/pack.json`
- Generates one markdown source file per pack entry under `~/.openclaw/skills/knowledge/syntaxis_packs_src/`
- Writes YAML frontmatter with `title`, `domain` (pack id), `maturity` (pack type), `tags`, and `aliases`
- Pulls descriptions from pack.json when present
- Falls back to regex extraction from shared JS modules for technique entries
- Pulls pattern `description` and full `body` from pattern JSON files
- Builds a dedicated FAISS + SQLite collection named `syntaxis_packs`
- Merges the new collection into `~/.openclaw/skills/knowledge/collections.json` without touching existing collections

### Index stats

```json
{
  "collection": "syntaxis_packs",
  "notes": 20,
  "chunks": 48,
  "vectors": 48,
  "db_path": "/Users/brettgershon/.openclaw/skills/knowledge/syntaxis_packs.db",
  "faiss_path": "/Users/brettgershon/.openclaw/skills/knowledge/syntaxis_packs.faiss"
}
```

Source files generated:

```
syntaxis_packs_src/
├── norns-lua/
│   ├── norns-clock.md
│   ├── norns-engine-interface.md
│   ├── norns-params.md
│   ├── norns-screen.md
│   └── norns-script-lifecycle.md
└── spatial-composition/
    ├── asymmetric-balance.md
    ├── columnar-division.md
    ├── convergent-stream.md
    ├── dominant-void.md
    └── ... (15 total)
```

## 2. Knowledge Skill API verification

Endpoint: `POST http://127.0.0.1:4201/search`

### Spatial-composition query

Request:

```bash
curl -s -X POST http://127.0.0.1:4201/search \
  -H 'Content-Type: application/json' \
  -d '{"query": "spatial composition balance asymmetric", "collection": "syntaxis_packs", "top_k": 5}'
```

Top result:

| Field     | Value                                      |
|-----------|--------------------------------------------|
| title     | Asymmetric Balance                         |
| domain    | spatial-composition                        |
| rel_path  | spatial-composition/asymmetric-balance.md |
| section   | asymmetric-balance                         |
| score     | 0.8492                                     |
| text      | includes full description and metadata     |

Pack metadata is present in existing API fields:

- `domain` → `pack_id`
- `rel_path` stem and `section` → `entry_id`
- `title` → `entry_name`

No API-server changes were required because the frontmatter-driven indexer encodes the metadata directly into fields already returned by `KnowledgeQueryEngine`.

### Pattern-body query

Request:

```bash
curl -s -X POST http://127.0.0.1:4201/search \
  -H 'Content-Type: application/json' \
  -d '{"query": "params add controlspec PSET norns", "collection": "syntaxis_packs", "top_k": 3}'
```

Result: `norns-lua/norns-params` ranked first with a score of `0.8934`, confirming that pattern bodies are indexed and searchable.

## 3. Router upgrade

### Deliverable: `~/.openclaw/workspace/polly-router/src/skillCoverage.ts`

Changes:

- Added `probeSyntaxisPacks(query, config)` that POSTs to the Knowledge Skill `/search` endpoint using the global `fetch()` API.
- Queries the `syntaxis_packs` collection with `top_k: 5`.
- Accepts a match only when the top result score is `>= 0.80`.
- Extracts `pack_id`, `entry_id`, and `entry_name` from the response.
- Builds a `procedure` string containing pack/entry metadata plus the chunk text.
- `probeSkillCoverage()` now tries the pack-aware probe first, then falls back to the original word-overlap skill index.

### Build and restart

```bash
cd ~/.openclaw/workspace/polly-router
npx tsc
launchctl stop com.brett.polly-router
launchctl start com.brett.polly-router
```

### Router behavior before

`probeSkillCoverage()` only parsed the static `available-skills/SKILL.md` table and scored queries with word-overlap heuristics. It had no awareness of Syntaxis packs.

### Router behavior after

- Pack query: `"asymmetric balance composition"`
  - `hasSkill: true`
  - `skillName: spatial-composition/asymmetric-balance`
  - `score: 85`
  - `procedure` includes the entry description and metadata.
- Unrelated query: `"what is the capital of france"`
  - Pack probe returns `null` (top score below threshold)
  - Falls back to the static skill index; no skill matched for this query, demonstrating the fallback path executes.

## 4. Syntaxis runtime

### Deliverable: `~/.openclaw/workspace/projects/syntaxis/runtime/js/syntaxis-runtime.js`

Added `SyntaxisRuntime.select(query, budget)`:

- Loads the pack
- Scores every non-deprecated entry by query word overlap across `id`, `name`, `description`, and `body`
- Sorts by score descending
- Greedily includes entries until the cumulative text size exceeds `budget`
- Always returns at least the top match even if it alone exceeds budget

Return shape:

```js
{
  query: string,
  budget: number,
  budgetUsed: number,
  total: number,      // total entries that scored > 0
  entries: [
    { id, name, type, description, body?, score, size }
  ]
}
```

### Test: `~/.openclaw/workspace/projects/syntaxis/runtime/js/test_select.js`

Run:

```bash
node ~/.openclaw/workspace/projects/syntaxis/runtime/js/test_select.js
```

Result:

```
query:    asymmetric balance composition
budget:   500
budgetUsed: 155
total matched: 2
returned: 2
Top entry:
  id: asymmetric-balance
  name: Asymmetric Balance
  score: 14
All returned entries:
  - asymmetric-balance (Asymmetric Balance): score=14, size=93
  - C-007-003 (Convergent Composition): score=4, size=62
All assertions passed.
```

## 5. Files changed / created

| Path | Action |
|------|--------|
| `~/.openclaw/skills/knowledge/src/syntaxis_indexer.py` | created |
| `~/.openclaw/skills/knowledge/syntaxis_packs_src/` | created (20 markdown files) |
| `~/.openclaw/skills/knowledge/collections.json` | updated — added `syntaxis_packs` collection and stats |
| `~/.openclaw/workspace/polly-router/src/skillCoverage.ts` | modified — pack-aware semantic probe + fallback |
| `~/.openclaw/workspace/polly-router/dist/skillCoverage.js` | rebuilt via `npx tsc` |
| `~/.openclaw/workspace/projects/syntaxis/runtime/js/syntaxis-runtime.js` | modified — added `select(query, budget)` |
| `~/.openclaw/workspace/projects/syntaxis/runtime/js/test_select.js` | created |
| `~/.openclaw/workspace/main/.context/phase3-progress.md` | created (this file) |

## 6. Issues and limitations

- **NAS unavailable**: `/Volumes/polly-workspace` was not accessed. All work used local files.
- **Knowledge API cache**: After reindexing, the running `com.polly.knowledge-skill` process returned stale results until it was restarted with `launchctl stop/start com.polly.knowledge-skill`.
- **Pack metadata encoding**: pack/entry metadata is surfaced through existing API fields (`domain`, `rel_path`, `title`, `section`) rather than a dedicated `metadata` object. This avoids schema changes and is sufficient for the router and runtime consumers.
- **Threshold tuning**: The semantic pack-match threshold is set to `0.80`. Lower thresholds caused unrelated queries to match pattern bodies (e.g., norns-script-lifecycle). This value may need tuning as more packs are added.
- **Runtime select is local**: `SyntaxisRuntime.select()` currently scores entries locally using word overlap. Future phases could route the query through the Knowledge Skill embedder for semantic ranking, but the local implementation is deterministic and works offline.
