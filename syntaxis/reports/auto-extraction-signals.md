# Auto-Extraction Signal: DO NOT Violation Detection from Session Transcripts

**Created:** 2026-08-09
**Author:** main (subagent)
**Status:** Defined — ready for implementation by The Lexicographer

---

## Signal Definition

### Name
DO NOT Violation Detection

### What it detects
Code in specialist session transcripts that violates an existing DO NOT rule in the injected skills. This is the highest-confidence auto-extraction signal because the DO NOT rules are already curated, and a violation means either:
1. The specialist didn't internalize the rule (skill injection failure)
2. The rule isn't clear enough (skill authoring issue)
3. The rule is correct but the specialist found a novel way to break it (new edge case)

### How it works

1. **Extract code blocks** from the specialist's session transcript (all fenced code blocks in the conversation)
2. **Parse DO NOT rules** from the injected skills (each skill's DO NOT section)
3. **Pattern-match** each DO NOT rule against the code blocks:
   - Simple pattern: search for the API name or construct mentioned in the DO NOT
   - Contextual pattern: check if the code uses the construct in the forbidden way (e.g., calling a callback as a function vs. defining it)
4. **Flag violations** with the matched code location, the DO NOT rule violated, and the skill it came from

### Confidence levels

- **high**: The violation caused a runtime error in the session (correction message or error output confirms it)
- **medium**: The DO NOT pattern matches but no error was observed (might be untested code path)
- **low**: Ambiguous match (could be a different construct with the same name)

### Output format

Each detected violation is appended to the relevant agent's `lexicon-inbox.md` under "Auto-extracted candidates":

```
YYYY-MM-DD | skill-name | DO NOT VIOLATION: [rule text] matched in [session-id] at [code location]. Code: `[snippet]`. Suggested action: [reinforce rule / clarify rule / add new edge case]. | confidence: high|medium|low | source: session-transcript/session-id | scan: YYYY-MM-DD | status: OPEN
```

### What The Lexicographer does with it

1. **high confidence** → fold into the skill's DO NOT list (reinforce with the specific failure example)
2. **medium confidence** → investigate: was the code path actually tested? If yes and no crash, the DO NOT may need refinement. If untested, keep as-is.
3. **low confidence** → mark [REJECTED] with reason (false positive)

---

## Implementation path

This signal can be implemented as a post-session scan script:

```
scripts/scan-do-not-violations.js
  --transcript <path-to-session-transcript>
  --skills <path-to-skills-dir>
  --inbox <path-to-lexicon-inbox.md>
```

The scan script:
1. Reads the session transcript (JSON or markdown)
2. Loads all injected skill files and extracts DO NOT sections
3. For each DO NOT rule, extracts the key API/construct name
4. Searches all code blocks in the transcript for matches
5. Checks if any correction/error messages in the transcript reference the same code location
6. Appends candidates to the inbox

This is **not** a real-time monitor. It runs:
- After a correction cycle completes (triggered by The Lexicographer)
- As part of the weekly growth ritual (Monday review)

---

## Reference

- Design doc: `reports/lexicon-auto-extraction-design_2026-07-19.md`
- Norns specialist inbox (existing example): `~/.openclaw/workspace-norns-specialist/lexicon-inbox.md`
- The Lexicographer skill: `skills/lexicon-development/SKILL.md`