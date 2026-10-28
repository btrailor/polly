---
title: "How to Download Monome Norns Studies as Markdown from GitHub"
created: 2026-04-30
updated: 2026-04-30
domain: sigils
stage: knowledge
tags:
  - norns
  - documentation
  - corpus
  - bash
  - sop
  - github
aliases:
  - "norns studies download"
  - "monome docs corpus"
---

# How to Download Monome Norns Studies as Markdown from GitHub

*The norns studies are maintained as markdown source in the monome/docs GitHub repository. Fetching from raw GitHub gives clean markdown directly, bypassing any HTML conversion step.*

## The correct source path

The docs repo uses a nested structure. The working base URL for raw norns study markdown is:

```
https://raw.githubusercontent.com/monome/docs/main/docs/norns/
```

Note: earlier paths like `/main/norns/` return 404s — the `/docs/` subfolder is required.

## Script: fetch all numbered studies

```bash
mkdir -p ~/norns-studies
cd ~/norns-studies

BASE_URL="https://raw.githubusercontent.com/monome/docs/main/docs/norns"

for i in {0..7}; do
  echo "Fetching study-$i..."
  curl -s "${BASE_URL}/study-$i.md" -o "study-$i.md"

  # Verify we got real markdown, not a 404 page
  if [ -s "study-$i.md" ] && head -1 "study-$i.md" | grep -q "^#"; then
    echo "✓ Got study-$i.md ($(wc -l < study-$i.md) lines)"
  else
    echo "✗ Study $i not found or empty"
    rm "study-$i.md" 2>/dev/null
  fi

  sleep 0.5
done

ls -lh *.md
```

## If the numbered studies don't cover all content

The full docs repo may include additional study material, supplements, and reference pages. To browse all norns docs:

```bash
# Clone the full docs repo and work locally
git clone https://github.com/monome/docs.git
ls docs/docs/norns/
```

This gives access to everything including community-contributed studies, the grid/arc integration docs, and softcut reference.

## Verification

After downloading, spot-check file sizes — studies 0-7 are typically 100–500 lines each. A very small file (under 10 lines) usually means a 404 page was captured instead of content.

```bash
wc -l study-*.md | sort -n
```

## Connection

Downloaded studies feed into the [[Audio Visual Programming Curriculum]] corpus and are the primary reference for [[Two Tangles]] and [[Double Knot]] development.

*Domain: [[00_Sigils Hub]]*
