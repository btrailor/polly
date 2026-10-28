---
title: Git & Terminal Mastery
created: 2025-12-01
updated: 2026-01-04
domain: sigils
stage: knowledge
tags:
  - code
  - git
  - terminal
  - reference
aliases:
  - Git Workflow
  - Terminal Basics
---
# Git & Terminal Mastery

*Version control and command line fluency — the foundation everything else runs on.*

---

## Terminal Essentials

```bash
# Navigation
pwd / ls -la / cd / cd ~ / cd -

# File operations  
mkdir / cp / mv / rm -rf / touch

# Search
grep -r "pattern" . / find . -name "*.md"

# Process
ps aux / kill / top
```

## Git Workflow

```bash
git init / git clone <url>
git add . / git commit -m "message"
git push origin main / git pull
git branch feature / git checkout feature
git merge / git rebase
git log --oneline / git diff
git stash / git stash pop
```

## Common Patterns

**New project:**
```bash
mkdir project && cd project
git init
echo "# Project" > README.md
git add . && git commit -m "init"
gh repo create project --public --push
```

**Daily workflow:**
```bash
git pull           # sync
# ...work...
git add -p         # stage selectively
git commit -m ""   # commit
git push           # sync back
```

---

## Related

- [[Development Knowledge]] — norns/SC specific patterns
- [[Apple Shortcuts and Automations]] — git via Shortcuts
- [[Spec As Code]] — git as part of spec-driven workflow

*Domain: [[00_Sigils Hub]]*
