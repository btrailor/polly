#!/usr/bin/env python3
"""
Merge agent-only vault back into the unified human vault on NAS.
Uses vault-merge-manifest.json for per-note status and destination.
- Adds/updates `stage: agent` frontmatter on all merged notes.
- Adds `stage: human` to existing human notes only if they lack a stage field.
- Replaces originals where PARTIAL/ALREADY_CONVERTED and a human original exists.
- Skips DUPLICATE.
- Moves meta files (_inventory.md, _structure-audit.md) to 00-System/.
"""

import json
import re
import shutil
import sys
from datetime import datetime
from pathlib import Path

AGENT_VAULT = Path("/Users/brettgershon/.openclaw/workspace/vault").resolve()
HUMAN_VAULT = Path("/Volumes/polly-workspace/vault").resolve()
BACKUP_DIR = Path("/Users/brettgershon/.openclaw/workspace/main/.context/vault-merge-backup").resolve()
REPORT_DIR = Path("/Users/brettgershon/.openclaw/workspace/main/.context").resolve()
MANIFEST_PATH = REPORT_DIR / "vault-merge-manifest.json"

# Destination overrides by agent filename (lowercase).
NOTE_DIR_OVERRIDES = {
    "pocket-bloom-pipeline.md": "00-System",
    "obsidian-vault-setup-guide.md": "00-System",
    "retire-qmd-decision.md": "00-System/decisions",
    "state-of-play-2025.md": "00-System",
    "audio-visual-creative-coding.md": "01-Sigils",
    "development-knowledge.md": "01-Sigils",
    "git-terminal-mastery.md": "01-Sigils",
    "programming-wisdom.md": "01-Sigils",
    "spec-driven-llm-development.md": "01-Sigils",
    "syntaxis-lexicon-frontier-patterns.md": "01-Sigils",
    "deterministic-vs-probabilistic-layers.md": "01-Sigils",
    "spec-as-code.md": "01-Sigils",
    "polly-agent-environmental-awareness.md": "01-Sigils",
    "polly-openclaw-guide.md": "01-Sigils",
    "polly-per-agent-prompt-scoping.md": "01-Sigils",
    "polly-personas-skill-orchestrators.md": "01-Sigils",
    "polly-router-boundary-redesign-design.md": "01-Sigils",
    "polly-router-boundary-redesign-lessons.md": "01-Sigils",
    "polly-router-boundary-redesign-proposal.md": "01-Sigils",
    "polly-router-boundary-redesign-tasks.md": "01-Sigils",
    "polly-router-build-log.md": "01-Sigils",
    "polly-router-coach-failure-fix.md": "01-Sigils",
    "polly-router-contract-translation.md": "01-Sigils",
    "polly-router-intelligent-routing-spec.md": "01-Sigils",
    "polly-router-protocol-bridge.md": "01-Sigils",
    "polly-router-score-gap-routing.md": "01-Sigils",
    "polly-router-strategic-intentions.md": "01-Sigils",
    "polly-router-test-queries.md": "01-Sigils",
    "polly-memory-architecture.md": "01-Sigils",
    "polly-orientation-v3.md": "05-Grids",
    "polly-vision-five-workstreams.md": "05-Grids",
    "subagent-port-collision-postmortem.md": "01-Sigils",
    "subagent-task-injection-finding.md": "01-Sigils",
    "aleph-bees-1.0.md": "02-Signals",
    "aleph-codebase-guide.md": "02-Signals",
    "bees-mixer-app-aleph-grid-128.md": "02-Signals",
    "ciat-lonbarde-component-reference.md": "02-Signals",
    "double-knot-ciat-lonbarde.md": "02-Signals",
    "norns-script-catalogue.md": "02-Signals",
    "teaching-ai-obsolescence-guide.md": "03-Scrolls",
    "website-architecture-pose.md": "03-Scrolls",
    "web-design-principles.md": "04-Glyphs",
}

CONTENT_DIR_MAP = {
    "architecture": "05-Grids",
    "hardware": "02-Signals",
    "principles": "01-Sigils",
    "reference": "05-Grids",
    "runbooks": "05-Grids",
    "workflows": "05-Grids",
}


def parse_frontmatter(raw):
    if raw.startswith("---"):
        parts = raw.split("---", 2)
        if len(parts) >= 3:
            return parts[1], parts[2]
    return "", raw


def set_stage(raw, stage_value):
    fm_text, body = parse_frontmatter(raw)
    if re.search(r"^stage:\s*", fm_text, flags=re.MULTILINE):
        fm_text = re.sub(r"^(stage:\s*).*?$", rf"\1{stage_value}", fm_text, flags=re.MULTILINE)
    else:
        fm_text = fm_text.rstrip() + f"\nstage: {stage_value}"
    return f"---\n{fm_text}\n---{body}"


def add_stage_if_missing(raw, stage_value):
    fm_text, body = parse_frontmatter(raw)
    if not fm_text:
        return f"---\nstage: {stage_value}\n---\n{raw}"
    if re.search(r"^stage:\s*", fm_text, flags=re.MULTILINE):
        return raw
    fm_text = fm_text.rstrip() + f"\nstage: {stage_value}"
    return f"---\n{fm_text}\n---{body}"


def decide_dest_dir(agent_path, human_original_rel):
    override = NOTE_DIR_OVERRIDES.get(agent_path.name.lower())
    if override:
        return override
    if human_original_rel:
        return str(Path(human_original_rel).parent)
    return CONTENT_DIR_MAP.get(agent_path.parent.name, "05-Grids")


def run(dry_run=True):
    if not HUMAN_VAULT.is_dir():
        print(f"ERROR: Human vault not mounted: {HUMAN_VAULT}")
        return 1
    if not MANIFEST_PATH.exists():
        print(f"ERROR: Manifest not found: {MANIFEST_PATH}")
        return 1

    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    report_actions = []
    notes_merged = {"UNIQUE": [], "PARTIAL": [], "ALREADY_CONVERTED": [], "DUPLICATE": [], "UNKNOWN": []}

    for entry in manifest:
        agent_path = AGENT_VAULT / entry["agent_file"]
        status = entry["status"]
        if status == "DUPLICATE":
            notes_merged["DUPLICATE"].append({
                "agent_path": entry["agent_file"],
                "reason": "workspace canonical; skipped",
            })
            continue

        inv_path = entry.get("matched_inventory_path")
        human_original_rel = None
        human_original_path = None
        if inv_path:
            candidate = HUMAN_VAULT / inv_path
            if candidate.exists():
                human_original_path = candidate
                human_original_rel = inv_path

        dest_dir = decide_dest_dir(agent_path, human_original_rel)
        dest_dir_path = HUMAN_VAULT / dest_dir
        dest_path = dest_dir_path / agent_path.name

        action = {
            "agent_path": str(agent_path.relative_to(AGENT_VAULT)),
            "title": entry.get("agent_title", ""),
            "dedup": status,
            "dest_dir": dest_dir,
            "dest_path": str(dest_path.relative_to(HUMAN_VAULT)),
            "replaced_original": human_original_rel,
        }
        notes_merged[status].append(action)

        if dry_run:
            continue

        raw = agent_path.read_text(encoding="utf-8")
        if human_original_path:
            backup_sub = BACKUP_DIR / human_original_path.relative_to(HUMAN_VAULT).parent
            backup_sub.mkdir(parents=True, exist_ok=True)
            backup_path = backup_sub / human_original_path.name
            if backup_path.exists():
                backup_path.unlink()
            shutil.copyfile(human_original_path, backup_path)

        dest_dir_path.mkdir(parents=True, exist_ok=True)
        new_raw = set_stage(raw, "agent")
        dest_path.write_text(new_raw, encoding="utf-8")

        if human_original_path and human_original_path.resolve() != dest_path.resolve() and status in ("PARTIAL", "ALREADY_CONVERTED"):
            try:
                human_original_path.unlink()
                action["removed_original"] = True
            except OSError as e:
                action["unlink_error"] = str(e)
                # Rename to .merged-original so it is no longer indexed as canonical.
                try:
                    renamed = human_original_path.with_suffix(human_original_path.suffix + ".merged-original")
                    human_original_path.rename(renamed)
                    action["renamed_original"] = str(renamed.relative_to(HUMAN_VAULT))
                except OSError as e2:
                    action["rename_error"] = str(e2)

    # Meta files.
    for meta_name in ["_inventory.md", "_structure-audit.md"]:
        meta_path = AGENT_VAULT / meta_name
        if not meta_path.exists():
            continue
        dest_dir_path = HUMAN_VAULT / "00-System"
        dest_path = dest_dir_path / meta_name
        action = {
            "agent_path": str(meta_path.relative_to(AGENT_VAULT)),
            "title": meta_name,
            "dedup": "META",
            "dest_dir": "00-System",
            "dest_path": str(dest_path.relative_to(HUMAN_VAULT)),
        }
        report_actions.append(action)
        if dry_run:
            continue
        dest_dir_path.mkdir(parents=True, exist_ok=True)
        raw = meta_path.read_text(encoding="utf-8")
        new_raw = add_stage_if_missing(raw, "agent")
        dest_path.write_text(new_raw, encoding="utf-8")

    human_stage_additions = []
    if not dry_run:
        for hf in sorted(HUMAN_VAULT.rglob("*.md")):
            if hf.name.startswith("_"):
                continue
            try:
                raw = hf.read_text(encoding="utf-8")
            except Exception:
                continue
            if not raw.startswith("---"):
                new_raw = f"---\nstage: human\n---\n{raw}"
                hf.write_text(new_raw, encoding="utf-8")
                human_stage_additions.append(str(hf.relative_to(HUMAN_VAULT)))
            else:
                fm_text, _ = parse_frontmatter(raw)
                if not re.search(r"^stage:\s*", fm_text, flags=re.MULTILINE):
                    new_raw = add_stage_if_missing(raw, "human")
                    hf.write_text(new_raw, encoding="utf-8")
                    human_stage_additions.append(str(hf.relative_to(HUMAN_VAULT)))

    summary = {
        "dry_run": dry_run,
        "timestamp": datetime.now().isoformat(),
        "agent_vault": str(AGENT_VAULT),
        "human_vault": str(HUMAN_VAULT),
        "counts": {k: len(v) for k, v in notes_merged.items()},
        "notes": notes_merged,
        "meta_actions": report_actions,
        "human_stage_additions_count": len(human_stage_additions),
        "human_stage_additions_sample": human_stage_additions[:20],
    }
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    (REPORT_DIR / "vault-unification-report.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary["counts"], indent=2))
    print(f"Wrote summary to {REPORT_DIR / 'vault-unification-report.json'}")
    return 0


if __name__ == "__main__":
    dry = "--execute" not in sys.argv
    print("DRY RUN" if dry else "EXECUTE")
    sys.exit(run(dry_run=dry))
