# Task: System Analysis Part 1 — RAG Systems & Indexes

Analyze the current state of all RAG/indexing systems in the Polly ecology. Focus on **ACTUAL integration points vs aspirational ones**. Produce the analysis as `~/.openclaw/workspace/main/.context/system-analysis-part1.md`.

## Systems to analyze

### 1. Knowledge Skill (Agent RAG)
- Read skill definition: `~/.agents/skills/knowledge/SKILL.md`
- Read implementation files: `~/.openclaw/skills/knowledge/src/vault_crawler.py`, `~/.openclaw/skills/knowledge/src/api_server.py`, `~/.openclaw/skills/knowledge/src/knowledge_indexer.py`
- Read config: `~/.openclaw/skills/knowledge/collections.json`
- Note API server port (4201), indexed directory (`~/.openclaw/workspace/vault`), stats (67 notes, 751 chunks)
- Summarize: index type, embedding model, query interface, runtime status

### 2. Agent-Only Vault
- Directory: `~/.openclaw/workspace/vault/`
- Read `~/.openclaw/workspace/vault/_inventory.md` and `~/.openclaw/workspace/vault/_structure-audit.md`
- Describe categories of content and how agents consume it

### 3. Loom (Ebook RAG)
- Read state: `~/.openclaw/workspace/projects/the-loom/.context/STATE.md`
- Inspect index: `~/.openclaw/workspace/projects/the-loom/index/loom-rag.db` (593MB, 69K chunks, 314 books) — confirm size/counts if possible via SQLite
- Read scripts: `~/.openclaw/workspace/projects/the-loom/scripts/incisive.py` and `~/.openclaw/workspace/projects/the-loom/scripts/query.py`
- Summarize query interface and how it differs from Knowledge Skill
- Address the **KEY QUESTION**: Should the Loom's 69K-chunk ebook index be federated with the Knowledge Skill? What are the risks (e.g., dilution of agent-instruction queries) and benefits (e.g., agents accessing manuals)?

### 4. Bloom Pipeline (Disabled)
- Read script: `~/.openclaw/workspace/scripts/crons/bloom-captured.sh`
- Determine: What was bloom supposed to do? What went wrong (overwrote good FAISS index with junk)? What is salvageable?
- Note LaunchAgent was unloaded on 2026-09-01

### 5. Human Vault Connection
- The human vault at `/Volumes/polly-workspace/vault/` is NO LONGER indexed by the Knowledge Skill
- How does human knowledge connect to the agent ecology now? Is there a bridge? Document the gap.

## Deliverable

Write a single markdown file to:

`~/.openclaw/workspace/main/.context/system-analysis-part1.md`

Include exactly these sections:

1. **System inventory table** — columns: System, Status, Index type, Size, API endpoint
2. **Real integration map** — which systems actually talk to which (not aspirational). Use a list or diagram.
3. **The ebook library question** — should Loom's 69K-chunk ebook index be federated with the Knowledge Skill? Risks and benefits.
4. **Bloom pipeline salvage assessment** — what it was, what failed, what can be reused.
5. **The human vault gap** — how human knowledge reaches agents now, or doesn't.

Be factual. Quote file paths and key configs. If a system is broken, disabled, or aspirational, say so explicitly. Do not invent integration points you cannot verify from the files.

When done, reply with a concise summary of what you found and the path to the file you wrote.
