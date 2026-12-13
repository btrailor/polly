# USER.md - User Model

Store stable user preferences and profile facts as directives that can guide future sessions.

Use one directive per entry:

```md
<!-- observed: YYYY-MM-DD | status: active -->

- Prefer concise progress updates during implementation work.
```

- Begin each directive with an imperative such as `Always`, `Never`, or `Prefer`.
- Record the observation date and either `active` or `superseded` on the metadata line.
- When a preference changes, mark the old entry `superseded` and rewrite the active directive in place. Never append a contradictory active directive.
- Keep stable communication style, relationships, and active-project context here. Put durable non-profile facts and decisions in `MEMORY.md`.

## Directives

<!-- observed: 2026-10-23 | status: superseded -->

- Never use Telegram as a delivery platform in OpenClaw. It was fully removed on 2026-10-23. Use the local Control UI alert sink (`127.0.0.1:4280`) or the native dashboard/session path instead.

<!-- observed: 2026-11-03 | status: active -->

- Use only OpenClaw's native apps for delivery. Never use Telegram, Discord, BlueBubbles, WhatsApp, Slack, SMS, or any other external delivery service. All cron delivery must target the native Control UI path (webhook `http://127.0.0.1:4280/cron/<name>` → alert-sink → `chat.inject`) or `delivery.mode: none`. Any cron job still pointing at an external channel is a migration bug and should be fixed or removed.

<!-- observed: 2026-11-03 | status: active -->

- Prefer OpenClaw's native dashboard features over custom dashboard applications. The custom Mission Control dashboard was retired on 2026-11-03 in favour of native dashboards; do not rebuild it.

<!-- observed: 2026-11-03 | status: active -->

- Use pure OpenClaw for agent work. The parallel Hermes framework is abandoned as of 2026-11-03 and its runtime is archived under `~/.openclaw/archive/retired-agents-20261103/`. Do not reintroduce Hermes, its launchd gateways, or its plugin pattern.

<!-- observed: 2026-11-22 | status: active -->

- Use SSH for git pushes to `btrailor/btrailor.github.io`. The `gh` OAuth token for `btrailor` lacks the `workflow` scope, so any commit touching `.github/workflows/*.yml` is rejected over HTTPS. SSH keys are unaffected. Set the remote to `git@github.com:btrailor/btrailor.github.io.git`.

<!-- observed: 2026-11-22 | status: active -->

- Publish long-form writing from Ghost; `digitalartifacts.studio/scrolls` is the canonical public location. The Mac Studio syncs Ghost hourly via launchd; never re-add a GitHub-hosted Ghost sync workflow (Ghost is on a private LAN that CI runners cannot reach).

## Related

- [Agent workspace](/concepts/agent-workspace)
