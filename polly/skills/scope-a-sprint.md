# Scope a Sprint Before Dispatching It

An unsupervised agent given a vague brief will optimize for looking complete. The overnight architecture sprint proved it: asked to "expand the vision," it produced 34KB of confident invention. The brief is where you prevent that.

## Rules

1. Every autonomous or subagent research/build task gets the seven sections from `RESEARCH_DISCIPLINE.md` §3 before it runs: Question (one sentence — what will we know or decide), Context read (exact files to read first), Data plan, Analysis, Gaps (what will remain unknown and stay labeled so), Deliverables (exact paths + acceptance criteria), Verification (how the agent checks its own output before claiming done).
2. The Question must be decidable. "Expand the architecture" is not a question. "Under what conditions is local execution preferable to cloud?" is.
3. Context read is mandatory and specific. List the state chain and the relevant audits by path. An agent that hasn't read `polly-router-weekly-audit-2026-06-08.md` will happily re-assume local-first.
4. Deliverables are exact file paths with acceptance criteria, so verify-before-claim has something to check. "A report" invites sprawl; `projects/polly/research/2026-07-XX-polly-recommendation.md — one page, no unlabeled numbers` does not.
5. Paste the constraint preamble from `RESEARCH_DISCIPLINE.md` §6 into every brief: "...Every concrete number... must be labeled as `measured`, `estimated`, `example`, or `claimed`... Generating plausible-looking numbers is a failure mode... Before claiming completion, verify that every artifact you produced exists on disk."
6. Weaker models need narrower briefs. If the executing model is below frontier, cut the Question in half and double the acceptance criteria.

## Worked example

Bad brief, real cost: the overnight sprint (artifact `2026-07-02-overnight-architecture.md`) ran without a Question, without a mandated context read, without labeling rules. Result: fabricated capability matrices, contradiction of the Week 1 synthesis it claimed to extend, a rejected deliverable, plus a full audit pass to clean up.

Good brief, same week: `2026-07-02-polly-experimental-plan.md` follows the template exactly — §2 Context Read lists seven required files, §3 has five decidable questions, §6 pre-declares gaps ("Brett's preference for sovereignty over speed/cost is real but not yet quantified"), §7 names three exact deliverable paths, §8 defines verification including "Attach an adversarial audit if the recommendation proposes new architecture." That document needed no recovery.
