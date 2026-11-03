# Workboard Comment — Card c2935590-7553-4d34-a59a-e1c3ce4a5b0d

**Date:** 2026-06-27  
**Agent:** the-cartographer (subagent)  
**Run:** 9762A2C3-9300-49EE-97D8-BAD66A5EBCC1  

## Summary

Transformed `workspace/REGISTRY.md` into a canonical, queryable agent registry and updated `workspace/AGENTS.md` to route agents to it.

### Additions to REGISTRY.md
- One entry per configured agent (~45 rows grouped by domain: Personal / Coaching, Creative, Technical, Meta / Operational, Personal / CEO).
- Fields per entry: `id`, `name`, `directory`, `domain tags`, `status`, `dependencies`, `hardening score`, `hardening checklist`.
- All agents currently marked `active`.
- Hardening scores based on presence of `SOUL.md`, `DOMAIN.md`, `TOOLS.md`, `PROCEDURES.md`, `STATE.md`, plus optional `CATALOG.md` and `CHECKLIST.md`.
- Quick query examples using `rg`/`awk` for lookup by handle, domain tag, dependencies, and lowest-hardened agents.
- Maintenance rules and a legend for checklist keys.

### Additions to AGENTS.md
- Expanded the top-of-file pointer to include status, dependencies, hardening scores, and query examples.
- Added two concrete shell query examples for handle lookup and domain-tag search.

## Files Changed
- `~/.openclaw/workspace/REGISTRY.md`
- `~/.openclaw/workspace/AGENTS.md`

## Next / Open
- The hardening scores are based on expected file presence from the prior manifest; the assigned honing agent for Slice B (`568a8a88`) should verify them against actual workspace contents.
- When new agents are added or retired, update this registry and the grouped tables.
