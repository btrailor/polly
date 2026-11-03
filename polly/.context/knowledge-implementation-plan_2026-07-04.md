# Implementation Plan — Knowledge Skill Collection Split

## Goal
Default agent retrieval targets collection `vault` (primary vault only). The OpenClaw wiki bridge is collection `wiki` and queried only when explicitly requested. Chat-history / memory-bridge vectors are removed from `vault`.

## Code changes

### 1. `~/.openclaw/skills/knowledge/start_knowledge_skill.sh`
- Change `--vault "$VAULT_BRIDGE"` to `--vault-spec "$VAULT_BRIDGE:wiki"` in both the initial-build and watcher invocations.
- Change API server invocation from `--db "$INDEX_DIR/knowledge.db" --faiss "$INDEX_DIR/knowledge.faiss"` to `--db "$INDEX_DIR/vault.db" --faiss "$INDEX_DIR/vault.faiss"` (default collection = vault).

### 2. `~/.openclaw/skills/knowledge/src/knowledge_indexer.py`
- Already supports per-collection output via `get_collection_paths()`. No build logic change is required; only the CLI args need fixing.
- Optional: make `crawl_vault()` accept an `exclude_globs` list so chat/session patterns can be filtered at crawl time.

### 3. `~/.openclaw/skills/knowledge/src/api_server.py`
- Add `--collection` (default `vault`) and load db/faiss as `{collection}.db/.faiss`.
- In `_handle_search()`, accept `collection` in the JSON body. Use a per-collection engine cache so `vault` and `wiki` can both be served.
- If a collection file is missing, return a clear error instead of empty results.

### 4. `~/.openclaw/skills/knowledge/src/query_engine.py`
- Add optional `collection` to `KnowledgeQueryEngine.__init__()` (affects path assembly only if caller passes it).
- No other query logic changes needed.

## Excluding chat transcripts from `vault`
- The current pollution comes from `~/.openclaw/wiki/main` being indexed into `vault`. Once the bridge is moved to collection `wiki`, the primary vault index will contain only `/Volumes/polly-workspace/vault` content.
- No transcript dirs exist under the primary vault, so no additional exclusion is needed unless a future transcript folder is added under the vault root.

## FAISS rebuild procedure
1. Stop the service:
   ```bash
   launchctl unload ~/Library/LaunchAgents/com.polly.knowledge-skill.plist
   ```
2. Snapshot current index:
   ```bash
   cp ~/.openclaw/skills/knowledge/knowledge.db ~/.openclaw/skills/knowledge/backup_2026-07-04/index/
   cp ~/.openclaw/skills/knowledge/knowledge.faiss ~/.openclaw/skills/knowledge/backup_2026-07-04/index/
   ```
3. Run full build:
   ```bash
   cd ~/.openclaw/skills/knowledge/src
   python knowledge_indexer.py \
     --vault-spec "/Volumes/polly-workspace/vault:vault" \
     --vault-spec "/Users/brettgershon/.openclaw/wiki/main:wiki" \
     --output ~/.openclaw/skills/knowledge
   ```
   This creates `vault.db`, `vault.faiss`, `wiki.db`, `wiki.faiss`.
4. Relaunch:
   ```bash
   launchctl load ~/Library/LaunchAgents/com.polly.knowledge-skill.plist
   ```

## Rollback
- Kill new processes.
- Restore `~/.openclaw/skills/knowledge/backup_2026-07-04/index/knowledge.db` and `knowledge.faiss` to `~/.openclaw/skills/knowledge/`.
- Temporarily revert `start_knowledge_skill.sh` to old paths/args.

## Acceptance
Run 5 test queries against `http://127.0.0.1:4201/search` with `"collection": "vault"` and confirm top results come from `/Volumes/polly-workspace/vault` notes, not bridge chat files.
