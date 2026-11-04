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

type Violation = { ruleId?: string; rule: string; evidence: string };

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
