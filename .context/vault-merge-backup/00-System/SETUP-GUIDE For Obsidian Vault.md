---
title: SETUP-GUIDE
created: 2025-12-18
updated: 2025-12-18
domain: grids
stage: knowledge
tags:
  - automation
  - code
  - color
  - design
  - git
  - grids
  - infrastructure
  - llm
  - performance
  - project
  - reference
  - systems-thinking
  - tools
  - visual
  - web-dev
  - workflow
---
# Obsidian Vault Setup Guide

This vault mirrors your website philosophy: giving shape to ideas before they're realized, creating an archive, and being "under development" as the goal.

---

## Quick Start

### 1. Move the Vault

This vault is currently at `/home/claude/brett-obsidian-vault`

**Option A: Move to your preferred location**
```bash
mv /home/claude/brett-obsidian-vault ~/Documents/Brett-Vault
```

**Option B: Copy to your NAS via WebDAV**
```bash
# Mount your NAS WebDAV first, then:
cp -r /home/claude/brett-obsidian-vault /Volumes/your-nas/Obsidian/
```

### 2. Open in Obsidian

1. Launch Obsidian
2. Click "Open folder as vault"
3. Navigate to where you moved the vault
4. Open it

---

## Required Plugins

Install these community plugins (Settings → Community Plugins → Browse):

### Essential
1. **Dataview** - Powers all the dynamic queries
2. **Templater** - Advanced template system
3. **Calendar** - Visual daily note access
4. **Periodic Notes** - Daily/weekly note automation

### Configuration Already Complete
All plugin settings are pre-configured in `.obsidian/plugins/` directories. Just install the plugins and they'll work.

---

## Connecting to Supernote

### WebDAV Setup (Already Configured)

Your NAS WebDAV is at your UGREEN NAS IP. To sync with Supernote:

1. **On Supernote**: Settings → ServerLink → Add WebDAV
   - Use your NAS WebDAV credentials
   - Point to `/Obsidian/brett-obsidian-vault/`

2. **Daily Workflow**:
   - Morning: Create daily note in Obsidian, export PDF to NAS
   - Day: Access on Supernote for portable reference
   - Evening: Sync handwritten notes back to Obsidian

### PDF Export Plugin

Install "Better Export PDF" community plugin for clean PDF export of daily briefings.

---

## Using the System

### Daily Practice

**Morning (5-10 min)**:
1. Open Obsidian
2. Click calendar icon, create today's note (auto-templates)
3. Fill in "Today's Focus" section
4. Review active projects dashboard
5. Export to PDF for Supernote (optional)

**Throughout Day**:
- Quick capture in "Capture" section
- Note connections between domains
- Plant seeds in "Seeds Planted"

**Evening (5-10 min)**:
- Fill in "Progress" for each domain
- Reflect on what worked/didn't
- Orient for tomorrow (not a task list!)

### Weekly Practice

**End of Week (20-30 min)**:
1. Create weekly review note
2. Check in with each domain
3. Review mental model applications
4. Identify maturity shifts in projects
5. Plan what wants attention next week

### Project Management

**Starting a New Project**:
1. Create note in `30-Ideas` (use Project Template)
2. Set maturity to `seed` 🌱
3. Fill in Vision section
4. Don't worry about complete details yet

**Evolving a Project**:
1. Move from `30-Ideas` → `20-Active` when you start work
2. Update maturity as it progresses:
   - `sprouting` 🌿 - First experiments
   - `growing` 🌳 - Active development
   - `bearing` 🍎 - Released/published
   - `evolving` 🔄 - Maintained/iterated
3. Update regularly (maturity, next actions, dev log)

**Completing a Project**:
1. Add `completed: YYYY-MM-DD` to frontmatter
2. Add brief `summary` of what was accomplished
3. Move from `20-Active` → `10-Archive`
4. Celebrate!

---

## Navigation

### Main Entry Points

- **HOME.md** - Your dashboard, start here
- **Domain Hubs** - Sigils, Sound, Scrolls, Sights, Glyphs
- **Active Projects** - See all work in progress
- **Ideas** - The seed bank
- **Archive** - Completed work

### Keyboard Shortcuts

- `Cmd/Ctrl + O` - Quick switcher (open any note)
- `Cmd/Ctrl + G` - Jump to heading in current note
- `Cmd/Ctrl + P` - Command palette
- `Cmd/Ctrl + E` - Toggle edit/preview
- `[[` - Create a link

### Using Dataview Queries

All the dynamic lists (like "Recent Activity" on HOME) use Dataview. They auto-update based on:
- File location
- Frontmatter properties (maturity, domain, tags)
- File modification dates

**To make them work**:
- Always use the templates (they add proper frontmatter)
- Update the `maturity` field when projects evolve
- Add `domain` and `tags` consistently

---

## Philosophy & Best Practices

### "Under Development" as Goal

This vault is designed for **continuation, not completion**. It's okay to have:
- Projects that never leave the seed stage
- Multiple things in progress
- Ideas that wait for their season
- Connections that aren't yet clear

### Polymathic Navigation

The five domains (Sigils, Sound, Scrolls, Grids, Glyphs) aren't silos - they're viewpoints. Same project can appear in multiple domains. That's the point.

Use "Cross-Domain Connections" in project notes to track how skills inform each other.

### Mental Models

The four frameworks (Finite/Infinite Games, Reverse Engineering, Systems Theory, Explore/Exploit) are lenses for decision-making. Reference them in:
- Project notes (checkboxes provided)
- Daily reflections
- Weekly reviews

### Maturity Not Pressure

The maturity indicators (🌱🌿🌳🍎🔄) are **descriptive, not prescriptive**. They help you see patterns, not enforce progress.

A seed can stay a seed. A growing project can return to sprouting. That's natural.

---

## Customization

### Adding New Domains

If you discover another major domain:
1. Create `0X-NewDomain/NewDomain Hub.md`
2. Add to HOME.md navigation
3. Update templates to include it
4. Backfill existing projects as needed

### Modifying Templates

Templates are in `00-System/Templates/`. Edit freely to match your workflow.

After editing, Templater will use the new version for all new notes.

### Adjusting Dataview Queries

Example query structure:
```dataview
TABLE maturity, domain, updated
FROM "folder-path"
WHERE condition
SORT field DESC
```

Modify to surface different information.

---

## Integration with Other Systems

### Ghost CMS (POSE System)

Write longform in Obsidian (`03-Scrolls`), then:
1. Export final version
2. Import to Ghost as post
3. POSE system handles syndication
4. Link back from Obsidian note to published URL

### GitHub Projects

For code projects:
1. Document in Obsidian (`01-Sigils`)
2. Develop in VS Code / terminal
3. Link Obsidian note to GitHub repo
4. Use Obsidian for dev log, planning, reflection

### NAS / File Storage

Store project files on NAS, reference paths in Obsidian notes.

Use Obsidian for **thinking about** the work.
Use file system for **artifacts of** the work.

---

## Troubleshooting

### Dataview Queries Not Working

1. Check that Dataview plugin is installed and enabled
2. Verify frontmatter has required fields (maturity, domain, tags)
3. Check file is in correct folder path
4. Enable Dataview debug in plugin settings

### Templates Not Auto-Applying

1. Verify Templater plugin is enabled
2. Check Settings → Templater → Folder Templates
3. Make sure template files exist in `00-System/Templates/`
4. Try manually applying template with Cmd+P → "Templater: Insert Template"

### Periodic Notes Not Creating

1. Check Periodic Notes plugin is enabled
2. Verify settings point to correct folders and templates
3. Calendar plugin enhances this - install if missing
4. Can always create manually in correct folder

### Slow Performance

1. Disable unused community plugins
2. Reduce number of open notes (Cmd+W to close)
3. Consider excluding large attachment folders from search
4. Index builds on first open - give it time

---

## Next Steps

1. **Create your first daily note** - Get a feel for the system
2. **Document one active project** - Use the Two Tangles example as reference
3. **Capture three seed ideas** - Just create quick notes in Ideas folder
4. **Link something** - Connect two notes that relate, see what emerges
5. **Do a weekly review** - Even if it's your first week, try the structure

---

## Remember

This system isn't about becoming organized.
It's about **making space for work to happen across multiple domains**.

The vault is a garden, not a filing cabinet.
Some things grow, some things compost, some things wait.

All of it matters.
All of it is part of the practice.

---

Questions? Adjustments needed? This is your system - modify freely.

[[HOME]]
