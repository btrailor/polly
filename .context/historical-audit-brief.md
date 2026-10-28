# Historical Audit Brief

You are The Researcher. Conduct a historical audit of the evolution of Polly's RAG/knowledge architecture from the original Polyrouter specs to the current Syntaxis RAG setup.

Goal: understand WHY specific architectural changes were made — not just what changed, but the reasoning and pressures that drove each shift.

## Sources to investigate (read all)

1. **Polly-Router history**:
   - ~/.openclaw/workspace/vault/architecture/polly-openclaw-guide.md
   - ~/.openclaw/workspace/vault/architecture/polly-orientation-v3.md
   - ~/.openclaw/memory/audits/2026-09-01-router-audit.md

2. **Bloom Pipeline history**:
   - ~/.openclaw/workspace/main/memory/2026-09-01.md
   - ~/.openclaw/workspace/scripts/crons/bloom-captured.sh
   - ~/.openclaw/skills/knowledge/src/vault_crawler.py

3. **Vault architecture evolution**:
   - /Volumes/polly-workspace/vault/VAULT_CONVENTIONS.md
   - Check for ~/.openclaw/workspace/vault/architecture/polly-orientation-v1.md or v2.md

4. **Syntaxis evolution**:
   - ~/.openclaw/workspace/projects/syntaxis/.context/STATE.md
   - ~/.openclaw/workspace/projects/syntaxis/SPEC.md
   - ~/.openclaw/workspace/syntaxis/docs/prompt-architecture-design.md
   - ~/.openclaw/workspace/syntaxis/reports/

5. **Knowledge Skill evolution**:
   - ~/.openclaw/skills/knowledge/src/
   - ~/.openclaw/skills/knowledge/backup_2026-07-04/
   - ~/.agents/skills/knowledge/SKILL.md

6. **Loom evolution**:
   - ~/.openclaw/workspace/projects/the-loom/.context/STATE.md
   - ~/.openclaw/workspace/projects/the-loom/SPEC.md

7. **Session transcripts**: Search for sessions about "Syntaxis", "Bloom", "Polyrouter", "RAG", "vault separation" using memory_search / sessions tools.

## Output

Write a structured historical timeline document at:
~/.openclaw/workspace/main/.context/historical-audit.md

Include:
1. Timeline of architectural decisions — chronological, with dates where available
2. Evolution of each system — Polyrouter → Syntaxis, Bloom → Knowledge Skill, vault split, Loom
3. Why each shift happened — the pressure or failure that drove the change
4. Abandoned structures — Polyrouter specs, early Syntaxis iterations, old Bloom pipeline. What were they supposed to be? Why were they abandoned?
5. Current tensions — where the original vision and current implementation diverge

Return a brief completion summary with the output path and 3–5 key findings.