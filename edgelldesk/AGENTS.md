# EdgeLLM — Agent Assignments

## Core Team

| Agent | Role | Responsibility |
|---|---|---|
| **the-researcher** | Principal Investigator | Literature scans, arXiv monitoring, tracking state-of-the-art. Updates RESEARCH_BACKLOG.md weekly. |
| **ai-expert** | Technical Advisor | Architecture decisions, model selection, backend evaluation. Reviews experiment designs. |
| **infra-eng** | Build Engineer | Benchmark harness, automation scripts, Docker/CI setup. Maintains reproducibility. |
| **performance-tester** | Measurement Lead | Runs benchmarks, collects data, produces performance reports. Owns metrics rigor. |
| **Experiment Runner** *(project discipline)* | Experiment Executor | Executes experiments per EXPERIMENTAL_DISCIPLINE.md. Any project agent may run experiments under that protocol. Logs results, flags anomalies. |
| **data-analyst** | Results Analyst | Statistical analysis of benchmark data, visualization, trend detection. |
| **backend-arch** | Integration Advisor | How experiments plug into existing tools (Ollama, llama.cpp, MLX). Patch reviews. |
| **devops-engineer** | CI/Automation | Cron jobs, scheduled benchmark runs, alerting on regressions. |

## Advisory

| Agent | Role | Responsibility |
|---|---|---|
| **the-contrarian** | Sanity Checker | Challenges assumptions, asks "why are we doing this?" monthly. |
| **the-cartographer** | Knowledge Archivist | Ensures findings get promoted to vault (05-Grids/ or 20-Active/). |
| **the-janitor** | Maintenance | Stale-project detection, file cleanup, backlog pruning. |

## Cadence

| Ritual | Frequency | Owner | Output |
|---|---|---|---|
| Literature Scan | Weekly (Tue) | the-researcher | 3–5 new papers/tools added to RESEARCH_BACKLOG |
| Benchmark Run | Weekly (Fri) | performance-tester | Updated numbers in BENCHMARKS.md |
| Experiment Review | Bi-weekly | ai-expert + experiment owner | Decision on each active experiment: adopt/reject/iterate |
| Project Health Check | Monthly | the-janitor | `.context/STATE.md` update, stale-flag check |
| Community Report | Quarterly | the-writer | Published findings to vault/blog |
