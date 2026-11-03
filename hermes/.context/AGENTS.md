# Hermes Integration Project

## Overview
Integrating Hermes agent (Nous Research) as a local-first agent harness, with OpenClaw as the orchestrator/meta-layer. Building out the harness with local models (Ollama) and Polly-router/Syntaxis as the inference backend.

## Key Paths
- Hermes install: `~/.hermes/hermes-agent`
- Hermes config: `~/.hermes/config.yaml` and `~/.hermes/.env`
- Hermes launcher: `~/.local/bin/hermes`
- Research report: `workspace/reports/hermes-research_2026-08-17.md`
- Install report: `workspace/reports/hermes-install_2026-08-17.md`

## Build Sequence
1. PoC: Hermes + Ollama, one real task with gemma4:31b (DONE - installed, not yet configured)
2. Router integration: Point Hermes at Polly-router as model backend
3. Tool layer: Wire Syntaxis/Polly tools as Hermes custom tools or MCP
4. Incremental capability tests: OpenClaw adds tasks of increasing complexity

## Status
- 2026-08-17: Hermes v0.20.3 installed on Mac Studio. Not yet configured.