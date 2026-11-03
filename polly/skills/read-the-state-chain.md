# Read the State Chain Before Touching Anything

Planning in this workspace means reading the right four files, in order, before your first edit. Documents here disagree with each other and with the disk; you must know which one wins.

## Rules

1. Read in this order before starting work on any project: the project's `.context/STATE.md`, then `.context/CONTINUATION.md`, then the most recent dated file in `research/` (or `notes/`), then any audit companion to that file. Newest audited document wins.
2. Treat specs as aspiration, not fact. `POLLY_META_ASSESSMENT.md` measured the Polly spec at "~90% unimplemented as an iOS app." A spec section describing a component does not mean the component runs.
3. For anything claimed to be running, verify live instead of trusting a doc: `curl http://127.0.0.1:4200/v1/models` (router), `curl http://127.0.0.1:4201/health` (knowledge skill), `launchctl list | grep polly`. Docs about services go stale in weeks — the May meta-assessment said "No FAISS index" existed; the June setup audit shows the Knowledge Skill running on 4201 with 7,378 notes indexed. Both were true when written.
4. If your task contradicts the state chain, stop and surface the contradiction to Brett before proceeding. Do not silently override an established conclusion.
5. If you must depart from a prior conclusion, name it explicitly in your deliverable: quote the prior finding, state your departure, give the reason. A synthesis that silently reverses its sources is a defect.

## Worked example

The overnight architecture report claimed to synthesize the Week 1 research. But `2026-07-01-week1-synthesis.md` had concluded: "A bespoke Polly compression language is not the right starting point" and "R1 can wait until local-model context-length pressure is actually measured." The report made Polly-Σ (exactly that language) a Phase 0 deliverable and a "key architectural decision" — without acknowledging the reversal. Meanwhile `projects/polly/.context/CONTINUATION.md` scoped current work to a single PoC vertical slice; the report delivered a 16-week architecture. The audit's contradiction list (§Contradictions, items 2–4) is what killed the document. Reading two files first would have prevented an entire overnight sprint from being discarded.
