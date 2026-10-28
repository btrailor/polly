---
title: "Polly-Router Agent Test Queries"
created: 2026-05-09
updated: 2026-05-09
domain: sigils
stage: knowledge
tags:
  - polly
  - testing
  - agents
  - routing
status: active
---

# Polly-Router Agent Test Queries

One test query per polly-router agent. Goal: manually verify each agent receives its task, responds coherently, and routes correctly (local for vault-relevant, cloud for heavy/absent).

**How to test:** Send each query to the named agent via the OpenClaw UI or ask Soul to delegate it. Check that:
1. The agent responds coherently (task received ✅)
2. The routing matches expectation (check polly-router /log endpoint)
3. No gateway lockup

---

## Vault-Primary Agents (expect local routing — DIRECT)

### the-cartographer
> "What domains exist in my vault and which one has the most documents?"

### the-archivist
> "Find all notes in the vault tagged with 'polly' and list their titles."

### the-generalist
> "Give me a brief summary of what's in the 01-Sigils domain of the vault."

---

## Infrastructure / Code Agents (expect local routing when vault-relevant, cloud otherwise)

### qa-engineer
> "What testing invariants does the polly-router contract translation module enforce? List them."

### api-tester
> "Design a test plan for the polly-router /v1/chat/completions endpoint covering happy path, provider failure, and vault probe timeout."

### performance-tester
> "What are the response time targets for polly-router's local vs cloud dispatch paths?"

### the-janitor
> "Find any stale config entries or dead references in the polly-router config that should be cleaned up."

---

## Operations / Coordination Agents (expect local or cloud depending on complexity)

### team-lead
> "We're shipping polly-router v1.0 next week. What's the checklist before we can call it production-ready?"

### release-captain
> "Draft a release checklist for polly-router, covering tests, docs, config validation, and rollback plan."

### ops-coordinator
> "What services need to be running for polly-router to function correctly, and how do we verify each one?"

### the-scheduler
> "Set up a weekly reminder to check polly-router logs for unusual routing patterns every Monday at 9am."

### retro-facilitator
> "Facilitate a brief retrospective on the polly-router build. What went well, what didn't, what would we do differently?"

---

## Research / Strategy / Thinking Agents (expect cloud routing — HEAVY or ABSENT)

### the-experimentalist
> "Design an experiment to measure whether polly-router's local routing actually saves meaningful cost compared to always routing cloud."

### the-mirror
> "I've been working on polly-router for two weeks and I'm not sure if I'm over-engineering it. Reflect that back to me."

### the-ambient-agent
> "What's the ambient state of the polly-router project right now — what's resolved, what's open, what's uncertain?"

---

## Creative / Editorial Agents (expect cloud — ABSENT or HEAVY)

### the-editor
> "Edit this for clarity: 'The contract translation module performs a designed rewrite of the agent's contract with the model when routing local, ensuring tool schema coherence and identity preservation.'"

### copywriter
> "Write a one-paragraph description of polly-router for a technical README aimed at developers who use OpenClaw."

---

## Product / Growth Agents (expect cloud)

### growth-hacker
> "If polly-router were a product, what would the north star metric be and how would you measure it?"

### brand-strategist
> "What kind of project is polly-router and how would you position it if it were open source?"

### social-media-manager
> "Write a tweet thread (3 tweets) announcing that polly-router successfully routed a local AI agent to read a vault document without a gateway lockup."

---

## UX / Design Agents (expect cloud)

### ux-designer
> "Design the mental model a developer should have of polly-router — what metaphor best describes what it does?"

### ux-researcher
> "What questions would you ask Brett in a user interview to understand whether polly-router is solving the right problem?"

---

## Domain-Specific Life / Work Agents (expect cloud — ABSENT)

### data-analyst
> "The polly-router log shows 80% of requests routing to ollama/qwen2.5-coder:32b. Is this healthy or a signal to investigate?"

### legal-advisor
> "Are there any licensing considerations for shipping polly-router as open source, given it integrates with GitHub Copilot APIs?"

### finance-guide
> "Estimate the monthly cost savings of routing 80% of agent requests to local Ollama vs cloud APIs, assuming 1000 requests/day at $0.003/1k tokens average."

### career-coach
> "I've spent two weeks deep in infrastructure work (polly-router). How do I make sure this kind of work is visible and valued?"

### money-coach
> "Should I pay for a premium cloud AI subscription or invest in better local hardware for running Ollama? Walk me through the tradeoff."

### accountability-coach
> "I said I'd finish polly-router in 3 days. It took 2 weeks. Help me understand what happened and how to estimate better next time."

### wellness-guide
> "I've been heads-down in code for 12 hours. What's one thing I should do right now?"

### fitness-coach
> "Design a 20-minute desk workout I can do between polly-router debugging sessions."

### chef
> "I've been at my desk all day. What's a quick, high-protein meal I can make in under 15 minutes with pantry staples?"

### travel-planner
> "Plan a 3-day working trip to New York where I can attend 2-3 AI meetups and still get focused coding time."

### personal-shopper
> "I need a better monitor for multi-window development work. What should I be looking for and what's a reasonable budget?"

### parenting-coach
> "I work from home and my kid keeps interrupting deep work sessions. What's a practical system that respects both their needs and mine?"

### image-creator
> "Create a visual concept for a diagram showing how polly-router routes requests: vault probe → complexity classification → local vs cloud decision."

### video-creator
> "Outline a 2-minute explainer video script for polly-router aimed at developers."

### podcast-producer
> "Design a 20-minute podcast episode structure for an interview about building local AI routing infrastructure."

### audio-producer
> "Suggest a background music palette for a focus work session — I'm doing deep infrastructure debugging."

### music-producer
> "What genre or sonic texture would you use to score a montage of someone building a routing system for AI agents?"

---

## Results Tracking

| Agent | Query sent | Routed | Provider | Result | Notes |
|-------|-----------|--------|---------|--------|-------|
| the-cartographer | | | | | |
| the-archivist | | | | | |
| the-generalist | | | | | |
| qa-engineer | | | | | |
| api-tester | | | | | |
| performance-tester | | | | | |
| the-janitor | | | | | |
| team-lead | | | | | |
| release-captain | | | | | |
| ops-coordinator | | | | | |
| the-scheduler | | | | | |
| retro-facilitator | | | | | |
| the-experimentalist | | | | | |
| the-mirror | | | | | |
| the-ambient-agent | | | | | |
| the-editor | | | | | |
| copywriter | | | | | |
| growth-hacker | | | | | |
| brand-strategist | | | | | |
| social-media-manager | | | | | |
| ux-designer | | | | | |
| ux-researcher | | | | | |
| data-analyst | | | | | |
| legal-advisor | | | | | |
| finance-guide | | | | | |
| career-coach | | | | | |
| money-coach | | | | | |
| accountability-coach | | | | | |
| wellness-guide | | | | | |
| fitness-coach | | | | | |
| chef | | | | | |
| travel-planner | | | | | |
| personal-shopper | | | | | |
| parenting-coach | | | | | |
| image-creator | | | | | |
| video-creator | | | | | |
| podcast-producer | | | | | |
| audio-producer | | | | | |
| music-producer | | | | | |
