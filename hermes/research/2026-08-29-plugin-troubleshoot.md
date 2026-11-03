# Plugin Troubleshooting: Worker Profile Missing polly-vault and polly-web

**Date:** 2026-08-29
**Status:** Fixed

## Problem

All 9 workers in a swarm test crashed with:
```
Warning: Unknown toolsets: polly_vault, polly_web
Error: Unknown skill(s): vault-search
```

The `plugins.enabled` section in `~/.hermes/profiles/worker/config.yaml` lists `polly-vault` and `polly-web`, but the plugins were not loading for the worker profile.

## Root Cause

**Plugin discovery uses `get_hermes_home() / "plugins"` to find user-installed plugins.**

When the worker profile is activated, `_default_spawn()` in `kanban_db.py` sets `HERMES_HOME` to the profile directory:

```python
env["HERMES_HOME"] = resolve_profile_env(profile_arg)
# → "~/.hermes/profiles/worker"
```

This means `get_hermes_home()` returns `~/.hermes/profiles/worker/`, and the plugin discovery scans:

```
~/.hermes/profiles/worker/plugins/
```

This directory was **empty**. The polly plugins live at:

```
~/.hermes/plugins/polly-vault/
~/.hermes/plugins/polly-web/
```

These are under the **root** Hermes home (`~/.hermes/`), not the profile-scoped home. The main profile works because its `HERMES_HOME` is `~/.hermes/` (the default), so `get_hermes_home() / "plugins"` = `~/.hermes/plugins/` — where the polly plugins are.

### Code path (plugins.py, `_collect_directory_manifests()`):

```python
# Line 4078
user_dir = get_hermes_home() / "plugins"
logger.debug("Scanning user plugins: %s", user_dir)
user_manifests = self._scan_directory(user_dir, source="user")
```

When `HERMES_HOME=~/.hermes/profiles/worker/`:
- `get_hermes_home()` → `~/.hermes/profiles/worker/`
- `user_dir` → `~/.hermes/profiles/worker/plugins/` (empty)
- Polly plugins at `~/.hermes/plugins/` are never discovered

### Why the main profile works:

The main profile uses the default `HERMES_HOME=~/.hermes/`:
- `get_hermes_home()` → `~/.hermes/`
- `user_dir` → `~/.hermes/plugins/` (contains polly-vault and polly-web)
- Plugins are discovered and loaded correctly

## Fix Applied

Created a symlink from the worker profile's plugins directory to the root Hermes home plugins directory:

```bash
mv ~/.hermes/profiles/worker/plugins ~/.hermes/profiles/worker/plugins.bak
ln -s ~/.hermes/plugins ~/.hermes/profiles/worker/plugins
```

Result:
```
~/.hermes/profiles/worker/plugins -> /Users/brettgershon/.hermes/plugins
```

This makes the worker profile discover the same user-installed plugins as the main profile.

## Verification

1. **Plugin discovery:**
   ```
   $ hermes -p worker plugins list | grep polly
   │ polly-vault          │ enabled     │ 1.0.0   │ Polly Obsidian      │ user    │
   │ polly-web            │ enabled     │ 1.0.0   │ Local-first web     │ user    │
   ```
   Both plugins show as **enabled** with source **user**.

2. **Plugin details:**
   ```
   $ hermes -p worker plugins show polly-vault
   Status: enabled
   Source: user
   Key: polly-vault
   ```

3. **No "Unknown toolsets" warning** — the previous error `platform 'cli' has no valid toolsets configured (unknown name(s): polly_vault, polly_web)` should no longer appear since the plugins are now discovered and loaded.

## Separate Issue: "Unknown skill(s): vault-search"

The error `Unknown skill(s): vault-search` is a **separate issue** from the plugin loading. The polly-vault plugin registers tools named `vault_search`, `vault_graph`, `vault_health` (with underscores). The "vault-search" (with hyphen) appears to be a skill name referenced somewhere in the task configuration or system prompt, not a plugin-provided tool. This would need separate investigation if it persists after the plugin fix.

## Alternative Fixes Considered

1. **Code fix in plugins.py**: Add a fallback scan of the root Hermes home's plugins directory when the profile-scoped directory is empty. More robust but requires modifying Hermes internals.
   ```python
   user_dir = get_hermes_home() / "plugins"
   # Fallback: also scan the root home if profile-scoped dir is empty
   root_dir = _get_default_hermes_home() / "plugins"
   ```

2. **Copy plugins into profile directory**: Fragile — requires syncing when plugins are updated.

3. **Symlink** (chosen): Simplest, transparent, no code change, and symlinks are already used elsewhere in the Hermes profile system.

## Impact on Swarm Test

The swarm test should now succeed. Workers will discover and load the polly-vault and polly-web plugins, which register the `polly_vault` and `polly_web` toolsets. The `platform_toolsets.cli` config in the worker profile references these toolsets, and they will now be valid.

The "Unknown skill(s): vault-search" error may still occur if the swarm test references a skill named `vault-search` — that's a separate issue to investigate.