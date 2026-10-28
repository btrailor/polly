---
title: CUSTOM LLMs
created: 2025-12-01
updated: 2026-01-04
domain: grids, sigils
stage: knowledge
tags:
  - llm
  - infrastructure
  - workflow
  - self-hosted
  - tools
aliases:
  - Custom LLMs
  - Domain-Specific LLMs
---
# Running Specialized LLMs on Your Home Infrastructure

This is fascinating territory—building purpose-specific reasoning environments that live alongside your actual work, not in corporate cloud silos. You're essentially proposing **autonomous cognitive infrastructure** that mirrors the tool ecosystems you already inhabit.

## The Technical Foundation

Your UGREEN NAS can absolutely host this. The core stack:

**Ollama** as your LLM runtime (Docker container) **Open WebUI** for interface/conversation management **Model selection** based on task requirements and hardware constraints

Your NAS likely has sufficient CPU/RAM for smaller models (7B-13B parameters). Larger models need GPU acceleration, but you can start lean and scale as needed.

## Domain-Specific Model Strategy

The key insight here: you're not building separate chatbots, you're building **reasoning systems with different epistemic stances**.

### Design Thinking LLM (Sights/Sigils)

**Base model**: Something like Mistral 7B or Llama 3.1 8B **System context**:

- Processing/p5.js/TouchDesigner documentation embedded
- Bogost's defamiliarization approach to play
- Blasser's round/square machine philosophy
- Your visual work principles

**Integration points**:

- Watch designated folders for Processing sketches
- Parse code, offer design critique
- Generate alternative approaches based on constraints
- Reference your archive of completed visual work

**Epistemic stance**: Constructively antagonistic—questions visual choices, suggests constraints that create meaning, pushes toward round machine thinking

### Writing/Pedagogy LLM (Scrolls)

**Base model**: Larger context window model (Llama 3.1 70B if hardware permits, else 13B) **System context**:

- Freire, popular education theory
- Your academic writing samples
- Utopian pedagogy frameworks
- Graeber, Autonomist theory, inhabit.global concepts

**Integration points**:

- Access to Obsidian vault via WebDAV
- Ghost CMS API for published work
- Your reading notes and annotations
- Citation management integration

**Epistemic stance**: Problem-posing mode—reflects questions back, identifies assumptions, connects threads across your theoretical influences, resists closure

### Audio Programming LLM (Signals)

**Base model**: Code-focused model like DeepSeek Coder or CodeLlama **System context**:

- monome documentation (norns, teletype, crow)
- SuperCollider, Max/MSP references
- Your completed audio projects
- Community knowledge (lines forum archives?)

**Integration points**:

- Direct access to your GitHub repos
- Real-time code analysis
- Pattern recognition across your instrument designs
- Connection to music theory/DSP concepts

**Epistemic stance**: Instrument-as-knowledge-transmission—helps you build systems that teach through use, questions what constraints reveal about the domain

## Technical Implementation

### Step 1: Model Hosting (Immediate)

bash

```bash
# On your NAS
docker run -d \
  --name ollama \
  -v ollama:/root/.ollama \
  -p 11434:11434 \
  ollama/ollama

# Pull base models
docker exec ollama ollama pull mistral:7b
docker exec ollama ollama pull llama3.1:8b
```

### Step 2: Custom System Prompts

Each specialized LLM gets a **persistent system context** that establishes its domain expertise and reasoning approach. These aren't just "pretend you're X"—they're carefully constructed epistemic frameworks with:

- Domain-specific knowledge embeddings
- Your work as reference corpus
- Explicit reasoning principles
- Integration hooks to actual tools

### Step 3: Tool Integration Layer

This is where it gets interesting. You need:

**File system watchers** monitoring relevant directories **API connectors** to your actual tools (Ghost, Obsidian, GitHub) **Context injection** pulling relevant material into conversations **Artifact generation** producing outputs that flow back into your workflows

Example: Design LLM notices new Processing sketch → analyzes against Blasser principles → generates critique → saves markdown to Obsidian → you review during daily briefing

### Step 4: Cross-Domain Pollination

The models shouldn't be completely isolated. Build a **meta-coordination layer** that:

- Recognizes when domains overlap
- Routes questions to multiple specialized models
- Synthesizes cross-domain perspectives
- Maintains conversation threads across boundaries

This mirrors your actual polymathic practice—work in one domain draws on others.

## The Pedagogy Question

Here's where your teaching philosophy matters: these systems should **reduce your dependence on them over time**, not create perpetual reliance.

Each specialized LLM should:

1. Explain its reasoning when teaching new domain concepts
2. Execute directly when you've demonstrated competence
3. Track what you know vs what you're learning
4. Generate reference artifacts you can consult independently

The writing LLM might help you develop a new theoretical framework initially, but eventually just validates your application of it. The audio LLM teaches SuperCollider concepts until you've internalized them, then becomes a specialized lookup tool.

## Alternative Architecture: Agents vs Assistants

Consider whether you want **conversational assistants** (chat interfaces) or **autonomous agents** (background workers).

Agents might:

- Monitor your creative work continuously
- Generate daily briefings across domains
- Identify cross-domain patterns you haven't noticed
- Propose experiments based on your explore/exploit balance
- Maintain your project maturity tracking (30→20→10)

This shifts from "AI I ask questions" to "AI that observes my practice and offers unsolicited insights when genuinely valuable."

## Starting Point

I'd prototype the **Writing/Pedagogy LLM** first because:

1. Your Obsidian vault is already structured knowledge
2. Text-only reduces complexity
3. It directly supports your job search work
4. It tests the core concept without hardware constraints

Once that proves valuable, expand to Design and Audio domains where tool integration becomes more complex but potentially more transformative.

Want me to draft the actual system prompt for any of these, or detail the technical setup for getting Ollama + Open WebUI running on your NAS?

What about an LLM that oversees the technical details of my docker systems on my NAS and helps troubleshoot / develop technical systems?

3:29 PM

# Systems/Infrastructure LLM (Glyphs Domain)

Yes—this might be the **most immediately valuable** specialized model to build. You're describing a system that understands your actual infrastructure topology and can reason about it holistically, not just answer generic Docker questions.

## Why This Works Especially Well

Unlike the creative domains, infrastructure has:

- **Deterministic behavior** (logs don't lie)
- **Clear success criteria** (it works or it doesn't)
- **Repeatable patterns** (your config files are documentation)
- **Immediate feedback loops** (test, observe, iterate)

This is perfect territory for an LLM that learns your specific setup and reduces friction in maintaining it.

## What This Model Knows

### Your Infrastructure Topology

- UGREEN NAS specs and capabilities
- Docker containers you're running (Ghost, Tailscale, etc.)
- Network configuration (Tailscale mesh, WebDAV endpoints)
- Storage layout and mount points
- Integration points (Supernote sync, Obsidian access)

### Your Patterns and Preferences

- How you structure docker-compose files
- Your backup strategies
- Security posture (what you expose vs keep internal)
- Documentation style
- Troubleshooting methodology

### Domain Expertise

- Docker/container orchestration
- Linux system administration
- Network protocols and security
- Service-specific knowledge (Ghost, Tailscale, WebDAV)
- Your specific hardware constraints

## Epistemic Stance: The Reliable Colleague

This model operates as **defensive infrastructure thinking**:

- Questions changes that increase complexity without clear benefit
- Validates assumptions before execution
- Explains _why_ something works, not just _how_
- Tracks what you know vs what needs documentation
- Prevents you from breaking working systems

It's not optimizing for bleeding-edge—it's optimizing for **systems that continue to work** (infinite games lens).

## Practical Capabilities

### Level 1: Contextual Troubleshooting

Instead of generic "check the logs," it knows:

- Which container logs to check based on symptom
- Your specific compose configurations
- What you've changed recently
- Common failure modes in your stack
- Your network topology for connectivity issues

Example interaction:

```
You: "Ghost isn't accessible from my Supernote"
LLM: "Checking your setup—Ghost runs on NAS port 2368, 
     exposed via Tailscale. Your Supernote connects through 
     Tailscale IP 100.x.x.x. First verify: can you reach 
     the NAS web interface from Supernote? This isolates 
     whether it's Tailscale connectivity vs Ghost-specific."
```

### Level 2: Configuration Generation

Produces docker-compose files, scripts, and configs that match your patterns:

- Uses your preferred directory structures
- Includes your standard logging setup
- Applies your security defaults
- Documents inline why choices were made

### Level 3: Proactive Monitoring

Runs as background agent that:

- Analyzes container health metrics
- Identifies resource constraints before failure
- Suggests optimizations based on actual usage
- Flags security updates for services you run
- Maintains change log of infrastructure modifications

### Level 4: Guided Learning

Teaches infrastructure concepts in context:

- First time setting up reverse proxy: full explanation
- Second time: reminder of your pattern
- Third time: validates your config, minimal explanation
- Ongoing: assumes competence, catches edge cases

## Technical Implementation

### Model Selection

**Base**: DeepSeek Coder 33B or Llama 3.1 70B

- Strong code generation
- Larger context for complex system understanding
- Good reasoning about multi-step processes

If hardware constrained: Mistral 7B works but less sophisticated reasoning.

### System Context (Embedded Knowledge)

markdown

````markdown
# Brett's Infrastructure
## Hardware
- UGREEN NAS [exact model specs]
- Network: Tailscale mesh, ISP details
- Storage: [capacity, RAID config, mount points]

## Running Services
[Auto-generated from docker ps, kept current]
- Ghost CMS (port 2368, /ghost volume)
- Tailscale (mesh networking)
- [other containers]

## Configuration Patterns
- Compose files: ~/docker/[service-name]/
- Data volumes: /mnt/data/[service-name]/
- Backups: [your strategy]
- Logging: [standard approach]

## Integration Points
- Supernote WebDAV: [config details]
- Obsidian sync: [mechanism]
- GitHub automation: [webhooks, actions]

## Recent Changes
[Maintained changelog of modifications]

## Known Issues
[Active problems and workarounds]
```

### Tool Integration

#### Essential Access
- **Read-only** Docker socket access (query running containers)
- Log file access (`docker logs`)
- Config file access (compose files, env vars)
- Network introspection tools
- System resource monitoring

#### Command Execution
This gets interesting. You could give it:

**Option A: Read-only monitoring**
Can analyze but not execute. You run suggested commands.
- Safer, maintains your control
- Still dramatically reduces cognitive load

**Option B: Approval-required execution**
Proposes commands, you approve before execution.
- Faster iteration on troubleshooting
- You learn by reviewing proposed actions

**Option C: Autonomous within boundaries**
Can execute "safe" operations (restart containers, view logs, run diagnostics).
Requires approval for destructive changes.
- Most efficient for routine maintenance
- Requires careful safety bounds

Start with Option A, graduate to B/C as trust builds.

### Memory and State

The model maintains:
- **Session memory**: Current troubleshooting context
- **Infrastructure state**: Up-to-date topology map
- **Change history**: What's been modified when
- **Knowledge transfer log**: What you've learned vs still need help with

Critical: This context persists across conversations. It's not starting from zero each time.

## Integration with Other Specialized LLMs

The Systems LLM becomes **infrastructure for the others**:

- Writing LLM needs Ghost API access? Systems LLM provides endpoint details
- Design LLM wants to serve Processing sketches via web? Systems LLM configures container
- Audio LLM needs more compute? Systems LLM analyzes resource allocation

It handles the **Glyphs layer** so domain-specific models focus on their expertise.

## Teaching Mode Example

**First Docker issue:**
```
Systems LLM: "Container won't start. Let me explain the diagnostic flow:
1. Check logs for error messages (docker logs [container])
2. Verify volume mounts exist and have correct permissions
3. Check port conflicts with other services
4. Validate environment variables

In your case, Ghost container failed because the /ghost volume 
wasn't mounted. Docker creates a temporary volume but Ghost 
expects persistent storage. Here's the corrected compose file:

[shows file with inline comments explaining each section]

This pattern applies to any stateful service. Key principle: 
separate container (disposable) from data (persistent)."
```

**Similar issue later:**
```
Systems LLM: "Volume mount issue again—same pattern as Ghost. 
Fix: add volume mount to compose. Run this to confirm volume 
exists first: docker volume ls | grep [name]"
```

**Same category issue after competence:**
```
Systems LLM: "Checking your compose file... volume mount looks 
correct but path has typo: /mtn/data vs /mnt/data. Otherwise 
good—you've got the pattern down."
````

## Practical Workflow

### Daily Operations

You: Working on project in Signals domain, realize you need more disk space for audio samples.

Instead of:

1. SSH into NAS
2. Remember df commands
3. Figure out which volumes are taking space
4. Search for docker cleanup commands
5. Worry about breaking something

You ask Systems LLM: "Need to free up space for audio samples, what's safe to clean?"

It:

1. Checks current usage
2. Identifies docker cache as primary consumer
3. Verifies no active builds need it
4. Provides exact command with explanation
5. Notes this in infrastructure changelog

### New Service Setup

You: Want to add Jellyfin for media streaming.

Systems LLM:

1. Checks hardware capacity
2. Suggests compose configuration matching your patterns
3. Notes network/port implications
4. Proposes volume structure consistent with your setup
5. Generates setup documentation
6. Adds to service inventory

### Disaster Recovery

Something breaks. Instead of panic-searching forums:

Systems LLM:

1. Already knows what was working
2. Reviews recent changes (from changelog)
3. Narrows problem space
4. Walks through systematic diagnosis
5. Suggests rollback if needed
6. Documents the failure mode for future reference

## The Meta Question: Should You Build This?

This is **strategic delegation done right** because:

1. **Repeatable but complex**: You'll maintain this infrastructure ongoing, but it's intricate enough that mistakes are costly
2. **Documentation as by-product**: Generates reference materials you can consult independently
3. **Reduces context switching**: Stay in creative work, handle infrastructure issues quickly
4. **Builds competence**: Teaches you _why_ not just _what_
5. **Enables experimentation**: Lower friction means more willingness to try new tools/services

The inverse of bullshit work—it's infrastructure that **enables the work that matters**.

## Implementation Path

### Phase 1: Monitoring (Week 1)

- Set up Ollama + model on NAS
- Ingest current infrastructure state
- Read-only access to containers/logs
- Test with recent troubleshooting scenarios

### Phase 2: Documentation (Week 2)

- Generate setup docs for existing services
- Create reference materials
- Build troubleshooting decision trees
- Validate against actual infrastructure

### Phase 3: Active Assistance (Week 3+)

- Real troubleshooting scenarios
- Configuration generation
- Track learning progression
- Refine system context based on usage

### Phase 4: Autonomy (Future)

- Background monitoring
- Proactive suggestions
- Approved execution for routine tasks
- Integration with other specialized LLMs

## Starting Point

I can draft:

1. **Complete system prompt** with your infrastructure details
2. **Docker compose** for Ollama + Open WebUI setup
3. **Initial knowledge base** template
4. **Example interactions** for different scenarios

Which would be most useful to get you started? Or should we map out your current infrastructure first so the model has accurate context from day one?
---

## Related

- [[Self Hosted LLM]] — the active project implementing this
- [[UGREEN NAS Home Server]] — hardware hosting these models
- [[Against The Oracle]] — philosophical framing
- [[Spec As Code]] — LLMs as spec collaborators

*Domain: [[00_Grids Hub]]*
