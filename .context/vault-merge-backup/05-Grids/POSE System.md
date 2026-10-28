---
title: POSE System
created: 2025-11-18
updated: 2025-12-18
domain: grids, sigils
stage: knowledge
tags:
  - project
  - ghost
  - automation
  - webdev
maturity: growing
---
# POSE System (Publish Once Syndicate Everywhere)

**Status**: 🌳 Growing (Active Development)

---

## Vision

Write once in Ghost CMS, automatically syndicate to all platforms. Longform writing stays on the website as canonical source, but gets intelligently summarized and distributed to Instagram, Mastodon, Bluesky, etc.

**Success**: Ghost post published → automatic summaries generated → posted to all platforms with links back to full article. Zero manual copy-paste.

---

## Current State

**Architecture Designed**:
- ✅ Ghost as canonical content source
- ✅ Static site generation for btrailor.github.io
- ✅ Middleware syndication layer (n8n or custom Node.js)
- ✅ LLM summarization strategy (Claude API vs WordHero)

**Decisions Pending**:
- [ ] WordHero API capabilities investigation
- [ ] n8n vs custom Node.js service
- [ ] Platform prioritization order

**Not Started**:
- Ghost installation/configuration
- Webhook setup
- Platform API integrations
- Testing workflow

---

## Next Actions

- [ ] Research WordHero's automation/API features
- [ ] Install Ghost locally or on NAS for testing
- [ ] Map out Ghost webhook → middleware flow
- [ ] Prototype LLM summarization with single article
- [ ] Choose n8n vs custom code based on complexity

---

## Resources

**Technical Stack**:
- Ghost CMS (content management)
- Static site generator (Hugo/11ty/custom)
- n8n or Node.js (middleware)
- Claude API or WordHero (summarization)
- Platform APIs (Instagram, Mastodon, Bluesky)

**Documentation**:
- Ghost webhooks docs
- n8n workflow examples
- Platform API documentation

**Related Projects**:
- [[Website Architecture]] - Where this publishes to
- [[00_Scrolls Hub]] - What gets syndicated
- [[Daily Briefing System]] - Similar automation philosophy

---

## Notes & Development Log

### 2025-12-18 - WordHero Investigation
Need to check if WordHero has API access. Lifetime subscription could save money vs paid LLM APIs, but only if it can be automated.

Framework for evaluation:
1. Does it have API/webhook access?
2. Can it summarize longform → short-form reliably?
3. Is quality good enough for public posts?

If no API: proceed with Claude API (negligible cost ~$1/year)

### 2025-12-17 - Architecture Session
Discussed complete system design. Key insight: Ghost's webhooks can trigger on publish, so middleware can listen and react immediately.

Summarization is critical - I write long, platforms need short. LLM is perfect for this.

### 2025-11-18 - Initial Concept
Want to stop manually posting everywhere. Write once, appear everywhere. POSE philosophy.

---

## Mental Models Applied

✅ **Finite vs Infinite Games**
- Building infrastructure for continuous content flow
- Not a one-time setup, but evolving publication system
- Infinite game: sustainable writing practice

✅ **Reverse Engineering**  
- Started with outcome: content on all platforms
- Worked back: need summaries, need automation, need canonical source
- Ghost emerged as optimal canonical source

✅ **Systems Theory**
- Ghost + middleware + platforms = emergent reach
- Feedback: audience engagement influences what gets amplified
- Boundaries: what stays longform vs what gets syndicated

- [ ] Explore vs Exploit - Still exploring tools/approaches

---

## Cross-Domain Connections

**Sigils** (Code):
- Webhook handling, API integration skills
- Node.js/automation development
- Could build custom middleware service

**Sound** (Audio):
- Could extend to podcast syndication later
- Hermetic Frequencies episode distribution?

**Scrolls** (Writing):
- Removes friction from writing→publishing
- Enables focus on longform quality
- Process documentation becomes content itself

**Sights** (Visual):
- Could extend to image optimization/distribution
- Social media image generation from content

**Glyphs** (Systems):
- Core organizational infrastructure
- Automation principles applicable elsewhere
- Documentation of system = teachable pattern

---

Back to: [[00_Grids Hub]] | [[00_Scrolls Hub]] | [[Active Projects]]
