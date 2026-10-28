---
title: Development Knowledge
created: 2025-12-01
updated: 2026-01-04
domain: sigils
stage: knowledge
tags:
  - code
  - norns
  - supercollider
  - reference
aliases:
  - GitHub Knowledge Guide
  - Code Patterns
---
# Development Knowledge

*Practical map of skills and reusable patterns drawn from the codebase.*

---

## Core Knowledge Domains

### Norns/Monome Ecosystem (Lua + SuperCollider)

Primary creative coding domain for musical instruments. See [[00_Signal Hub]] for the musical side.

**Key Concepts:**
- Lua scripting — the language norns scripts are written in
- [[SuperCollider Engines]] — audio synthesis/processing backends
- Grid integration — communicating with [[monome]] grid controllers
- Screen drawing — norns screen API for visual feedback
- Parameter systems — controllable params in scripts

**Reusable Pattern: Basic Norns Script Structure**
```lua
function init()
  params:add_control("param_name", "Param Label",
    controlspec.new(min, max, 'lin', step, default))
  g = grid.connect()
  g.key = function(x, y, z) grid_key(x, y, z) end
end

function enc(n, d) end
function key(n, z) end
function redraw() end
```

### Web / Infrastructure

- [[POSE Publish System]] — Ghost + Hugo + syndication
- [[UGREEN NAS Home Server]] — Docker, Tailscale, WebDAV
- [[Self Hosted LLM]] — Ollama, Open WebUI

---

## Related

- [[Git & Terminal Mastery]] — version control and shell fundamentals
- [[Programming Wisdom]] — synthesized principles from books
- [[Two Tangles]] — flagship norns project, reference implementation

*Domain: [[00_Sigils Hub]]*
