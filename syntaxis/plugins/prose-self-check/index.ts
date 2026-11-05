/**
 * prose-self-check — make the specialist's self-check ENFORCED.
 *
 * THE PROBLEM THIS FIXES (measured 2026-11-03)
 *
 * The creative-prose specialist's AGENTS.md step 3 says to walk every
 * DO NOT list before delivering. The model skipped it. The output broke
 * two rules the pack already states:
 *
 *   "a subtle disruption to what was otherwise perfectly familiar"
 *   "a sign that no one could quite explain"
 *
 * A self-check written in a prompt is something a 32B can skip. It did.
 * And no mechanical check covered those rules at the time, so the
 * mechanical checks reported 0 violations on that output. A human read
 * found 2.
 *
 * So the check has to be OUTSIDE the model. This plugin sits at
 * `before_agent_finalize` -- the point where OpenClaw is about to accept
 * a final answer -- runs the pack's declared checks over that answer, and
 * asks for ONE more model pass if the answer fails.
 *
 * WHY THE HOOK
 *
 * The hook catalog gives three options for intercepting a final answer:
 *
 *   before_agent_reply     -- short-circuit with a synthetic reply
 *   before_agent_finalize  -- inspect the answer, request a revision
 *   before_message_write   -- rewrite the message before it is stored
 *
 * `before_agent_finalize` is the right one: it sees the actual prose
 * (`lastAssistantMessage`), and `action: "revise"` gives the model
 * another chance to fix its own work rather than having the plugin
 * rewrite the prose. The model's own revision is the point -- the
 * specialist knows why it broke a rule, and a plugin rewriting prose
 * produces prose nobody reasoned about.
 *
 * The `retry.maxAttempts` bound matters: without it, a model that
 * cannot satisfy the checks would be asked to revise forever.
 *
 * WHY IT IMPORTS THE RUNNER
 *
 * The first version of this plugin REIMPLEMENTED the checks. That was a
 * trap: two implementations of the same rules, in two languages, that
 * would eventually disagree -- and the disagreement would be silent,
 * because both would look like they were measuring the same thing.
 *
 * So the plugin imports `runCheck` from `ab_check_runner.js`, the same
 * module the A/B uses. Parity is STRUCTURAL, not something a test has
 * to keep proving. The parity test still runs -- it proves the import
 * works and that the plugin's scope logic does not change the verdict --
 * but the risk of drift is now structural rather than procedural.
 *
 * The one thing the plugin adds is SCOPE: it decides which agent's
 * output to check. Everything else is the runner's.
 */

import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";
import { definePluginEntry } from "openclaw/plugin-sdk/plugin-entry";

/** The pack this plugin checks against. */
const PACK_DIR =
  process.env.PROSE_SELF_CHECK_PACK ??
  "/Users/brettgershon/.openclaw/workspace/projects/syntaxis/packs/creative-prose";

const SYNTAXIS_ROOT = path.resolve(PACK_DIR, "../..");

/** Only agents in this list are checked. Empty means "any agent". */
const AGENT_SCOPE = ["creative-prose-specialist"];

/** How many times the model may be asked to revise in one run. */
const MAX_REVISIONS = 2;

const require = createRequire(import.meta.url);

type Check = {
  kind?: string;
  rule?: string;
  ruleId?: string;
  pattern?: string;
  flags?: string;
  limit?: number;
  evidence?: string;
};

type Violation = { ruleId?: string; rule: string; evidence: string; quote?: string };

/**
 * The observation log.
 *
 * THE DELIVERY WIRE. The Lexicographer's correction loop needs to know
 * that a rule broke in real use. Without this, the plugin is a failure
 * DETECTOR with no delivery path: it catches violations, tells the
 * model to fix them, and the signal disappears.
 *
 * So the plugin appends one JSONL line per occurrence -- mechanically,
 * with no editorial judgement. A separate script
 * (scripts/observations_to_inbox.js) groups the observations into
 * corrections and writes them to the specialist's lexicon-inbox, which
 * is where the Lexicographer triages them.
 *
 * The split matters: the plugin observes, the Lexicographer decides.
 */
const OBSERVATION_LOG =
  process.env.PROSE_SELF_CHECK_OBSERVATIONS ??
  path.join(SYNTAXIS_ROOT, "state", "prose-observations.jsonl");

/**
 * The offending text, so a correction can quote it.
 *
 * MEASURED 2026-11-04: the check runner returns a GENERIC evidence
 * string ("emotional adverb attached to a dialogue tag") -- not the
 * matched span. The inbox format requires "Quote the offending
 * sentence", and a correction that cannot be turned into a rule is not a
 * correction. So the span is extracted here, from the same pattern the
 * runner used.
 *
 * The extraction lives in scripts/sentence_span.js, shared with the
 * test that exercises the delivery wire. Two copies would drift, and a
 * drift here means the corrections the Lexicographer triages quote the
 * wrong text.
 *
 * The first version of this computed the sentence end as an offset INTO
 * the text after the match and then used it as an offset FROM the match,
 * which truncated every quote to a fragment ("She s"). Fixed there.
 */
function matchedSpan(check: any, text: string): string | undefined {
  try {
    const mod = require(path.join(SYNTAXIS_ROOT, "scripts", "sentence_span.js"));
    return mod.quoteFor(check, text);
  } catch {
    return undefined;
  }
}

/**
 * Append one observation. Never throws: a failure to record must not
 * stop the enforcement path, because enforcement is the important half.
 *
 * DEDUPE, because the hook can be REGISTERED MORE THAN ONCE.
 *
 * MEASURED 2026-11-04: one turn produced THREE observations for the same
 * violation. The gateway applied the plugin lifecycle twice in quick
 * succession ("plugin metadata changed with identical config; applying
 * plugin lifecycle", then "config source revision 7 accepted"), so more
 * than one handler was registered, and each wrote the same observation.
 * The records differed only in which context fields were populated --
 * the signature of an older build still registered alongside a newer one.
 *
 * That matters because the recurrence count is derived from the number
 * of observations. A duplicated observation inflates the count, and a
 * rule seen TWICE would look like a PATTERN when it was seen once.
 *
 * So the write is keyed: an observation with the same rule, the same
 * quote, and the same session within a short window is the SAME
 * occurrence recorded twice, and is written once. The dedupe is on the
 * WRITE side rather than at the read side, because the write side is
 * where the duplication happens -- and a duplicate that was never
 * written cannot inflate anything.
 */
function recordObservation(violation: Violation, check: any, event: any, ctx: any) {
  try {
    const sessionKey = ctx?.sessionKey ?? event?.sessionKey ?? null;
    const sessionId = event?.sessionId ?? ctx?.sessionId ?? null;
    const turnId = event?.turnId ?? null;
    const quote = violation.quote ?? "";
    const ruleId = violation.ruleId ?? check?.ruleId ?? null;
    const turn = turnId || sessionId || sessionKey || "";

    // Dedupe key: the rule, the offending text, and the TURN.
    //
    // The turn, not the session: one session produces many turns, so
    // keying on the session would collapse two DIFFERENT occurrences of
    // the same rule into one, making a pattern look like an anecdote.
    // The turn is identified by turnId when the host provides one, and
    // by sessionId otherwise.
    const key = `${ruleId ?? ""}|${quote}|${turn}`;

    // Read the tail of the log and look for the key. The log is
    // append-only and small; reading the last N lines is enough
    // because the duplicates arrive within milliseconds of each other.
    if (fs.existsSync(OBSERVATION_LOG)) {
      const tail = fs.readFileSync(OBSERVATION_LOG, "utf8").trim().split("\n").slice(-40);
      for (const line of tail) {
        if (!line.trim()) continue;
        try {
          const o = JSON.parse(line);
          const oTurn = o.turnId || o.sessionId || o.sessionKey || "";
          const oKey = `${o.ruleId ?? ""}|${o.quote ?? ""}|${oTurn}`;
          if (oKey === key) return;   // already recorded
        } catch { /* ignore an unparseable line */ }
      }
    }

    const obs = {
      at: new Date().toISOString(),
      kind: "prose-check-violation",
      ruleId,
      rule: violation.rule ?? null,
      evidence: violation.evidence ?? null,
      quote: quote || null,
      agent: ctx?.agentId ?? event?.agentId ?? agentFromSessionKey(ctx?.sessionKey) ?? null,
      sessionKey,
      sessionId,
      runId: event?.runId ?? ctx?.runId ?? null,
      turnId,
      pack: path.basename(PACK_DIR),
      checkKind: check?.kind ?? null,
    };
    fs.mkdirSync(path.dirname(OBSERVATION_LOG), { recursive: true });
    fs.appendFileSync(OBSERVATION_LOG, JSON.stringify(obs) + "\n", "utf8");
  } catch (e) {
    // Swallowed on purpose. If the observation cannot be written, the
    // revision request must still go out.
  }
}

let cached: { checks: Check[]; stamp: string } | null = null;

/** Load the pack's declared checks. Cached on the file's mtime. */
function loadChecks(): Check[] {
  try {
    const file = path.join(PACK_DIR, "validation.json");
    const stat = fs.statSync(file);
    const stamp = `${stat.mtimeMs}:${stat.size}`;
    if (cached && cached.stamp === stamp) return cached.checks;

    const cfg = JSON.parse(fs.readFileSync(file, "utf8"));
    const checks = Array.isArray(cfg.checks) ? (cfg.checks as Check[]) : [];
    cached = { checks, stamp };
    return checks;
  } catch {
    return [];
  }
}

/**
 * The check implementation, imported from the runner the A/B uses.
 *
 * This is the whole point of the plugin: one implementation of the
 * rules, so the plugin and the A/B cannot drift apart.
 */
function runnerRunCheck(check: any, text: string): any[] {
  try {
    const mod = require(path.join(SYNTAXIS_ROOT, "scripts", "ab_check_runner.js"));
    if (typeof mod?.runCheck !== "function") return [];
    return mod.runCheck(check, text) || [];
  } catch {
    return [];
  }
}

/** Every violation in the text, in the runner's own terms. */
function findViolations(text: string): Violation[] {
  const out: Violation[] = [];
  for (const check of loadChecks()) {
    const violations = runnerRunCheck(check, text);
    for (const v of violations) {
      out.push({
        ruleId: v.ruleId ?? check.ruleId,
        rule: v.rule ?? check.rule ?? check.pattern ?? "(unnamed rule)",
        evidence: v.evidence ?? "",
        // The offending text, extracted here because the runner returns
        // only a generic evidence string. A correction has to quote it.
        quote: matchedSpan(check, text),
      });
    }
  }
  return out;
}

/** The prose is the last assistant message. */
function proseOf(raw: string | undefined): string {
  if (!raw) return "";
  const text = raw.trim();
  // A model that emitted a tool call as text leaves a JSON blob; that is
  // not prose and must not be checked as if it were.
  if (text.startsWith('{"name"')) return "";
  return text;
}

/**
 * The agent id, from a session key like "agent:creative-prose-specialist:main".
 *
 * The session key is the reliable fallback when the hook context does not
 * carry the agent id.
 */
function agentFromSessionKey(sessionKey: string | undefined): string | undefined {
  if (!sessionKey) return undefined;
  const m = /^agent:([^:]+):/.exec(sessionKey);
  return m ? m[1] : undefined;
}

/**
 * The word target the user asked for, read out of the prompt.
 *
 * MEASURED 2026-11-03: the specialist's first live output ran 462 words
 * against the ~300 asked for -- a 54% overrun. The pack says nothing
 * about length, so the pack cannot catch it, and a self-check step in a
 * prompt is something a 32B can skip. The hook can catch it, because the
 * hook sees BOTH the prompt and the answer.
 *
 * The prompt says "about 300 words", so the target is approximate: a
 * tolerance band is applied rather than an exact count. "About" is not a
 * hard limit, and a check that fires on 305 words would push the model
 * into truncating good prose to hit a number.
 */
function requestedWordTarget(messages: unknown[] | undefined): number | undefined {
  if (!Array.isArray(messages)) return undefined;
  // Scan BACKWARDS, and take the LAST prompt that names a target.
  //
  // MEASURED 2026-11-03: the first version scanned forward and returned
  // the FIRST matching prompt. The session history holds every earlier
  // prompt, so asking for "about 250 words" after an earlier
  // "about 300 words" made the hook enforce 300 -- the stale target.
  // The log showed it plainly: "word target 300" on a turn that asked
  // for 250.
  //
  // The latest prompt is the one that governs the current answer.
  for (let i = messages.length - 1; i >= 0; i--) {
    const m = messages[i];
    if (!m) continue;
    const role = (m as any).role;
    if (role !== "user") continue;
    const raw = (m as any).content;
    const text = typeof raw === "string"
      ? raw
      : Array.isArray(raw)
        ? raw.map((p: any) => (typeof p === "string" ? p : p?.text ?? "")).join(" ")
        : "";
    const mm = /\babout\s+(\d{2,4})\s+words?\b/i.exec(text);
    if (mm) return Number(mm[1]);
  }
  return undefined;
}

/** How far off the word count may be before it is worth a revision. */
const LENGTH_TOLERANCE = 0.25;

export default definePluginEntry({
  id: "prose-self-check",
  name: "Prose Self-Check",
  description:
    "Runs a pack's declared checks over an agent's final prose and asks for a revision when it fails.",
  register(api) {
    const logger = (api as any).logger;

    api.on(
      "before_agent_finalize",
      (event: any, ctx: any) => {
        // SCOPE. The check must not bail when it cannot identify the
        // agent -- it must bail only when it positively identifies an
        // agent that is NOT in scope.
        //
        // The first version did the opposite: `ctx.agentId ??
        // event.agentId ?? ""` produced "" when the agent id was absent,
        // and "" is not in AGENT_SCOPE, so the handler returned early
        // and NEVER CHECKED ANYTHING. It looked correct -- the plugin
        // was enabled, the hook was registered -- while measuring
        // nothing. The same failure class as the phantom check.
        //
        // So: identify the agent from the context, falling back to the
        // session key (which carries the agent id), and treat "cannot
        // tell" as "check it".
        const agentId = ctx?.agentId ?? event?.agentId ?? agentFromSessionKey(ctx?.sessionKey);
        if (agentId && AGENT_SCOPE.length > 0 && !AGENT_SCOPE.includes(agentId)) {
          logger?.debug?.(`prose-self-check: skipping agent ${agentId} (not in scope)`);
          return;
        }

        const text = proseOf(event?.lastAssistantMessage);
        if (!text) return;

        const violations = findViolations(text);

        // LENGTH. The pack says nothing about length, so the pack cannot
        // catch an overrun -- and the specialist's first live output ran
        // 462 words against the ~300 asked for.
        //
        // The hook can, because it sees both the prompt and the answer.
        // "About N words" is approximate, so a tolerance band applies: a
        // check that fired on 305 words would push the model into
        // truncating good prose to hit a number.
        const target = requestedWordTarget(event?.messages);
        if (target) {
          const actual = text.split(/\s+/).filter(Boolean).length;
          const over = actual - target;
          const limit = Math.max(30, Math.round(target * LENGTH_TOLERANCE));
          if (Math.abs(over) > limit) {
            violations.push({
              ruleId: "(length)",
              rule: `The draft must be about ${target} words.`,
              evidence: `${actual} words, ${over > 0 ? "over" : "under"} by ${Math.abs(over)} (tolerance ${limit}).`,
            });
          }
        }

        logger?.info?.(
          `prose-self-check: checked ${text.length} chars from ${agentId ?? "unknown agent"} -> ` +
            `${violations.length} violation(s)` +
            (target ? ` (word target ${target})` : ""),
        );
        if (violations.length === 0) return;

        // DELIVER THE SIGNAL. Record what broke, mechanically, so the
        // Lexicographer's correction loop has an input. Without this the
        // plugin is a detector with no delivery path -- it catches
        // violations, tells the model to fix them, and the signal is
        // gone. The specialist produces prose daily; this is the only
        // way that practice reaches the pack.
        //
        // The length violation is excluded: it is not a rule the pack
        // states, so it is not a correction anyone can fold in.
        for (const v of violations) {
          if (v.ruleId === "(length)") continue;
          recordObservation(v, loadChecks().find((c: any) => c.ruleId === v.ruleId), event, ctx);
        }

        // Bound the revision loop. The host counts attempts by the
        // idempotency key, so the key must be stable for the same rule
        // set.
        const reason =
          `Your draft violates ${violations.length} rule(s) from the prose pack:\n` +
          violations
            .map(
              (v) =>
                `- [${v.ruleId ?? "?"}] ${v.rule}` +
                (v.evidence ? `\n    evidence: ${v.evidence}` : ""),
            )
            .join("\n") +
          `\n\nRewrite the draft so it does not break these rules. Deliver the revised prose only.`;

        return {
          action: "revise",
          reason,
          retry: {
            instruction:
              "Re-check your draft against the listed rules and fix each one. Do not add commentary.",
            idempotencyKey: `prose-self-check:${violations
              .map((v) => v.ruleId ?? v.rule)
              .sort()
              .join(",")}`,
            maxAttempts: MAX_REVISIONS,
          },
        };
      },
    );
  },
});
