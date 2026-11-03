# End Every Session by Writing State

The next session — you, a subagent, or Brett's daily model — starts from `.context/STATE.md`, not from memory. Work that isn't reflected in state effectively didn't happen. Continuity is the product here; the code is often secondary.

## Rules

1. Before ending any working session on a project, update that project's `.context/STATE.md` with four sections: what changed (dated, with file paths), current status, next action (imperative, specific enough to execute cold), blockers.
2. Write to the project's own `.context/STATE.md` — `projects/<name>/.context/STATE.md`. Never write project state to the workspace-level `.context/STATE.md`. Contradiction on disk as of this writing: `workspace/.context/STATE.md` contains "Project STATE — PowerPoint-first Presentation Engine," a single project's state sitting in the workspace-level slot where a cross-project checkpoint belongs. That collision is the failure this rule prevents — the workspace file should summarize, not host.
3. Durable decisions and constraints go to `.context/MEMORY.md`, not STATE.md. STATE is what's true now; MEMORY is what stays true. Example of correct use: `projects/polly-router/.context/MEMORY.md` — "The canonical Polly Router implementation lives at `~/.openclaw/workspace/polly-router/`."
4. Next-action quality test: could a cold model with no chat history execute it? "Continue router work" fails. "Fix the 6 failing contract-translation tests (decide whether `exec` belongs in local surface and update code or tests)" passes (from `polly-router/.context/STATE.md`).
5. If your session rejected, adopted, or reversed a document, STATE.md must say so explicitly. `projects/polly/.context/STATE.md` after the audit: "The overnight architecture report is **not adopted as governing architecture**." Without that line, the next session would have treated the 34KB report as gospel.
6. Continuation manifests (`.context/CONTINUATION.md` with YAML frontmatter listing card and session IDs) are maintained by the sweep — don't hand-edit the frontmatter; add prose notes below it if needed.

## Worked example

The R6 failure was ultimately a state failure: a card was marked complete, no artifact existed, and no STATE entry recorded what was actually done. It took the Week 1 synthesis to notice, a recovery item to fix, and the diagnostic of 2026-07-03 to establish provenance rules. Compare the healthy path: after the 2026-07-02 audit, STATE.md captured status, the three Active Questions, the exact Next Action ("Run the Polly experimental plan... Do **not** create Workboard cards for the 16-week roadmap until Brett has reviewed"), and Blockers — and the 2026-07-05 briefing could be written straight from it.
