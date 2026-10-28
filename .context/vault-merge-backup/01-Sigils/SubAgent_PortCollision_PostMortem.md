---

title: Sub-Agent Tool-Surface & Port Collision Post-Mortem
date: 2026-05-11
category: Infrastructure
tags: [subagents, polly-router, debugging, timeouts, tool-surface]
bloomed: 2026-05-11
stage: human
---

# Sub-Agent Tool-Surface & Port Collision Post-Mortem

**Symptom**: Sub-agents experiencing "Ghost Successes" (0 tokens), 90s timeouts, and "Leaked JSON" (raw tool calls returned as text).

## 🔍 The Root Cause
The `polly-router` (responsible for tool contract translation and mapping) failed to bind to **Port 4200** due to a zombie `node` process occupying the port. This broke the communication loop between the sub-agent runtime and the tool-mapping layer.

### Failure Mode Mapping
- **Ghost Successes**: The request for a tool never reached the router; the runtime interpreted the lack of error/output as a successful but empty completion.
- **Hard Timeouts**: Sub-agents hung while waiting for a response from the unreachable router until hitting the $\approx 90\text{s}$ runtime ceiling.
- **Leaked JSON**: Tool calls were not intercepted by the router and were instead returned as raw text to the main session.

## 🛠️ The Solution
1. **Identify the zombie process**: `lsof -i :4200`
2. **Terminate the process**: `kill -9 <PID>`
3. **Restart the Gateway/Router**: `openclaw gateway restart`

## 🎓 Operational Lessons
- **Symptom vs. Cause**: These behaviors can mimic "model failure" or "infrastructure collapse," but are actually network-level collisions.
- **Verification**: A simple `web_fetch` test on a reliable model (e.g., Gemma4) is the fastest way to verify the tool-loop is healthy.
- **Surgical Prompting**: When the router is unstable, explicit "Do not use tools; provide only text" instructions can bypass the tool-call loop and ensure reasoning tasks complete.
