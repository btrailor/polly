# Workboard Setup Notes for Aleph Bees

## Finding Workboard
The active vault is `/Volumes/polly-workspace/vault` (open in Obsidian). The `obsidian-local-rest-api` plugin is installed and configured (port 27124, secure-only, API key known). The `workboard` plugin is **not installed** and is not in `community-plugins.json`.

I do not have a filesystem `workboard` CLI or MCP skill available, and `obsidian` CLI commands appear to focus on notes, tasks, and properties rather than board creation.

## Approach
To create a Workboard board and cards, I will first confirm whether the `workboard` plugin can be installed/enabled via the Obsidian Local REST API (by creating a board file in its known JSON format). If not, I will create the canonical board/card structure as Markdown files in the workspace `.context/` directory and, where possible, as Obsidian canvas/note files in the vault so the work is durable and discoverable.

## Fallback board spec
- **Board name**: `aleph-bees`
- **Display name**: Aleph Bees
- **Description**: Embedded firmware / monome Aleph CDC+scene project reset focused on substrate stability before any new features.
- **Icon**: 🐝
- **Color**: amber
- **Cards**:
  1. Parent: Aleph Bees Reset — Phase A: Boring Substrate (orchestration)
  2. Move canonical repos out of iCloud; purge sync artifacts
  3. Rescue / re-pin dangling `develop` libavr32 submodule
  4. Align branch model: `develop` (next) + stable release branch
  5. Deduplicate makefile and transport source copies
  6. Add `DEBUG_SCENE` build flag; strip hot-path prints from baseline
  7. Prove fresh-clone Docker build and test-scene load
  8. Placeholder: Phases B–E (Features, Scene Migration, Upstream Convergence, Hardening)
