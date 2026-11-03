# Workboard Pending — Mac RAM Optimizer

> **Note:** The `workboard_board_create` and card-creation tools were not available in this subagent's filtered tool set. This file captures the requested board and card definitions so they can be created by the main agent or when the tool is accessible.

## Board

- **id**: `mac-ram-optimizer`
- **name**: `🧠 Mac RAM Optimizer`
- **description**: Optimize Mac Studio RAM for local AI/OpenClaw workloads; dynamically pivot to normal desktop use safely.
- **status**: active

## Cards

### 1. Define user-mode detection strategy
- **id** (pending assignment): `mac-ram-optimizer-001`
- **title**: Define user-mode detection strategy
- **status**: `todo`
- **priority**: `high`
- **labels**: `design`, `systems`, `detection`
- **description**: Decide how the system distinguishes "AI/OpenClaw workload mode" from "normal at-home desktop mode". Consider active app/frontmost window, CPU/GPU load, Ollama process activity, user schedule, manual toggle, and fallback heuristics. Produce a decision matrix and confidence levels for each signal.

### 2. Baseline RAM measurement & tooling
- **id** (pending assignment): `mac-ram-optimizer-002`
- **title**: Baseline RAM measurement & tooling
- **status**: `todo`
- **priority**: `high`
- **labels**: `observability`, `measurement`, `foundation`
- **description**: Establish repeatable baseline measurements using `vm_stat`, `memory_pressure`, `ps`, and `top`. Create a script that captures memory state before/after mode transitions and stores results in the project ledger. Define the metrics that will trigger optimization actions.

### 3. Ollama/OpenClaw memory tuning runbook
- **id** (pending assignment): `mac-ram-optimizer-003`
- **title**: Ollama/OpenClaw memory tuning runbook
- **status**: `todo`
- **priority**: `high`
- **labels**: `ai`, `ollama`, `openclaw`, `runbook`
- **description**: Document how Ollama and OpenClaw use RAM, which settings control model cache / context window / parallel loads, and what values are appropriate for "AI mode" vs "desktop mode". Produce step-by-step tuning commands and a rollback procedure.

### 4. Automation / trigger implementation
- **id** (pending assignment): `mac-ram-optimizer-004`
- **title**: Automation / trigger implementation
- **status**: `backlog`
- **priority**: `medium`
- **labels**: `automation`, `launchd`, `scripts`
- **description**: Implement the mode-detection trigger and the RAM optimization actions as scripts. Decide whether to use `launchd`, a small daemon, or manual invocation. Ensure the automation is dry-run capable and logs every action.

### 5. Safety / rollback design
- **id** (pending assignment): `mac-ram-optimizer-005`
- **title**: Safety / rollback design
- **status**: `ready`
- **priority**: `high`
- **labels**: `safety`, `rollback`, `design`
- **description**: Define hard safety boundaries: never kill apps with unsaved changes, never evict Ollama models serving active requests, never disable swap entirely, and always keep a one-command rollback. Create an approval gate before enabling any automation.

### 6. Integration test plan
- **id** (pending assignment): `mac-ram-optimizer-006`
- **title**: Integration test plan
- **status**: `backlog`
- **priority**: `medium`
- **labels**: `testing`, `qa`, `integration`
- **description**: Design integration tests that simulate mode switches and verify memory is freed/reclaimed safely. Include tests for false-positive detection, rollback recovery, and no data-loss scenarios. Define pass/fail criteria before production enablement.
