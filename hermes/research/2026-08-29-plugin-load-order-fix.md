# Plugin Load-Order Fix — 2026-08-29

## Root Cause Confirmed

**File:** `~/.hermes/hermes-agent/cli.py`, line ~5142 (AIAgent `__init__`)

**Sequence of events:**

1. CLI starts in `hermes_cli/main.py` line 11659 — calls `start_background_plugin_discovery()` which launches a daemon thread to discover plugins (~150ms).
2. CLI continues setup, eventually constructing an `AIAgent` instance.
3. In `AIAgent.__init__` (cli.py:5142), toolset validation runs:
   ```python
   invalid = [t for t in toolsets if not validate_toolset(t) and t not in mcp_names]
   ```
4. `validate_toolset()` (toolsets.py:974) checks:
   - Static `TOOLSETS` dict — doesn't contain `polly_vault`/`polly_web`
   - `_get_plugin_toolset_names()` — queries the **live** tool registry, but the background discovery thread hasn't finished yet, so the registry is empty
   - `_get_registry_toolset_aliases()` — also empty for same reason
5. Result: `polly_vault` and `polly_web` are flagged as "Unknown toolsets" ❌

**Key finding:** `validate_toolset()` already has the right checks — it queries the live registry for plugin toolsets. The problem is purely a race condition: the background discovery thread hasn't completed by the time validation runs.

**Cache mechanism exists:** `hermes_cli/plugins.py` has `get_plugin_toolset_keys_nowait()` which:
- Returns live registry keys if discovery is complete
- Falls back to a persisted cache (`~/.hermes/cache/plugin_toolset_keys.json`) if discovery is still running
- Blocks on `discover_plugins()` if neither is available

The cache file (`plugin_toolset_keys.json`) correctly contains `["a2a", "polly_vault", "polly_web", "spotify"]` from the previous launch.

## Fix Applied

**Approach:** Option C — add cached plugin toolset keys as a fallback in the validation block.

**File modified:** `~/.hermes/hermes-agent/cli.py`

**Diff:**
```diff
--- a/cli.py
+++ b/cli.py
@@ -5138,6 +5138,13 @@
             # live registry aliases (registered during discover_mcp_tools),
             # but discovery hasn't run yet at this point, so exclude them.
             mcp_names = set((CLI_CONFIG.get("mcp_servers") or {}).keys())
+            # Plugin toolsets may not be registered yet (background discovery
+            # may still be running). Fall back to the persisted cache from the
+            # previous launch so plugin-provided toolsets aren't flagged invalid.
+            try:
+                from hermes_cli.plugins import get_plugin_toolset_keys_nowait
+                cached_plugin_ts = get_plugin_toolset_keys_nowait()
+            except Exception:
+                cached_plugin_ts = set()
-            invalid = [t for t in toolsets if not validate_toolset(t) and t not in mcp_names]
+            invalid = [
+                t for t in toolsets
+                if not validate_toolset(t) and t not in mcp_names and t not in cached_plugin_ts
+            ]
             if invalid:
                 self._console_print(f"[bold red]Warning: Unknown toolsets: {', '.join(invalid)}[/]")
```

**Backup:** `~/.hermes/hermes-agent/cli.py.bak.20260829`

**Why this approach:**
- **Option A (move validation after plugin load):** Rejected — plugin discovery runs in a background daemon thread and the AIAgent `__init__` is on the synchronous startup path. Moving validation later would require restructuring the init sequence.
- **Option B (make validate_toolset query plugin manager):** Rejected — `validate_toolset()` already queries the live registry via `_get_plugin_toolset_names()`. The problem is timing, not missing logic.
- **Option C (add cache fallback in validation block):** ✅ Chosen — minimal, targeted, uses existing infrastructure (`get_plugin_toolset_keys_nowait()` and the persisted cache). Self-healing: once discovery completes, the live registry takes over. On first launch (no cache), it falls through to `discover_plugins()` which is correct behavior.

## Verification

**Simulated test (registry empty scenario):**
```python
cached_plugin_ts = get_plugin_toolset_keys_nowait()
# Returns: {'polly_web', 'a2a', 'polly_vault', 'spotify'}

toolsets = ['polly_vault', 'polly_web']
invalid = [t for t in toolsets if not validate_toolset(t) and t not in mcp_names and t not in cached_plugin_ts]
# Result: [] — no invalid toolsets ✅
```

**Live `hermes chat` test:** Could not be completed — the `hermes chat -q "echo test"` command was killed (likely OOM or timeout in the subagent environment). This should be re-tested on the Mac node directly.

**Logic verification:** The fix adds `t not in cached_plugin_ts` as an additional condition before flagging a toolset as invalid. Since `get_plugin_toolset_keys_nowait()` returns the persisted cache from the previous launch when discovery is still running, `polly_vault` and `polly_web` will be recognized even when the live registry is empty.

## Swarm Test Readiness

The fix should allow the swarm test to be re-run with plugins loaded. The "Unknown toolsets: polly_vault, polly_web" warning should no longer appear. However, the live `hermes chat` test should be run on the Mac node to confirm:

```bash
/opt/homebrew/bin/hermes -p worker chat -q "echo test" 2>&1 | head -20
```

If the warning is gone, the swarm test can proceed.