# DeepSeek CostWise Agent — Specifications

## Project Overview

A CLI-based coding assistant for the DeepSeek API that supports three interaction modes (plan, agent, prompt), built-in cost tracking, prompt caching, and budget monitoring.

---

## Files

### Core (5 files)

| File | Size | What it does |
|------|------|-------------|
| `src/config.py` | 7.4 KB | API config, model settings, pricing table, optimization flags |
| `src/client.py` | 15.3 KB | DeepSeek API client with prompt caching, retry logic, cost calculation |
| `src/agent.py` | 8.5 KB | CodingAgent class with 3 modes, tool filtering, mode switching, conversation history |
| `src/agent_tools.py` | 7.2 KB | 8 tool definitions for file operations (read, write, search, list, delete) |
| `src/main.py` | 8.8 KB | CLI entry point — chat, agent, API server, and batch modes |

### Monitoring (1 file)

| File | Size | What it does |
|------|------|-------------|
| `src/monitor.py` | 17.1 KB | Cost tracker with daily/monthly thresholds, console/email alerts, usage reports |

### Examples (1 file)

| File | Size | What it does |
|------|------|-------------|
| `examples/basic_usage.py` | 13.5 KB | 8 usage examples — chat, code review, data analysis, caching demo, batch processing |

### Deployment (3 files)

| File | What it does |
|------|-------------|
| `Dockerfile` | Container image for the API server |
| `docker-compose.yml` | Multi-service setup (API + monitor) |
| `.gitignore` | Excludes secrets, logs, and generated files |

### Documentation (3 files)

| File | Size | What it covers |
|------|------|---------------|
| `README.md` | ~14 KB | Quick start, usage modes, configuration, troubleshooting |
| `SETUP_GUIDE.md` | ~14 KB | Step-by-step setup, account creation, config options |
| `DEPLOYMENT.md` | ~11 KB | Production deployment, security, monitoring, scaling |

### Config (1 file)

| File | What it does |
|------|-------------|
| `.env.example` | Template for all environment variables used across the project |

---

## Modes

The agent has three modes that control which file operations are allowed.

| Mode | Read | Write | Edit | Delete | Search | Use case |
|------|------|-------|------|--------|--------|----------|
| **plan** | yes | no | no | no | yes | Code review, security audit, architecture analysis |
| **agent** | yes | yes | yes | yes | yes | Implementation, refactoring, debugging |
| **prompt** | yes | yes | yes | yes | yes | Following explicit user instructions step by step |

**Plan mode** restricts the agent to read-only tools: `read_file`, `list_files`, `search_in_files`, `get_file_info`. Write, edit, create, and delete operations are disabled.

You can switch modes at runtime with `/mode plan|agent|prompt` without restarting the session.

---

## Cost Tracking

Every API call is logged to a local SQLite database (`deepseek_costs.db`) with token counts, cache status, latency, and cost.

```bash
python -m src.monitor
```

- Per-request cost in USD
- Daily and monthly totals with user-defined thresholds
- Auto-generated alerts when thresholds are exceeded
- Console output by default, optional email notifications

The cost calculation accounts for DeepSeek's cached-input discount — uncached tokens are charged at full rate, cached tokens at the reduced rate.

---

## Prompt Caching

The client supports DeepSeek's built-in prompt caching. When the same system prompt is reused within the cache TTL (default: 5 minutes), the cached portion is billed at ~10% of the normal input rate.

- Default cache TTL: 5 minutes (configurable in `src/config.py`)
- Cache hit rate typically 40-60% for repeated queries with the same system prompt
- No additional setup required — the client tracks cache status automatically

---

## CLI Reference

```
python -m src.main [mode] [task]

Modes:
  (none)               Interactive chat
  --server             Flask API server on port 5000
  --batch              Process sample queries
  --agent [TASK]       Coding assistant (full access)
  --plan [TASK]        Read-only code analysis
  --prompt [TASK]      Follow instructions directly
  --help               Show this page
```

Interactive commands (agent modes):
```
/mode plan|agent|prompt   Switch modes
/history                  Show conversation
/reset                    Clear conversation
/exit                     Quit
```

---

## Environment Variables

| Variable | Default | Required | Purpose |
|----------|---------|----------|---------|
| `DEEPSEEK_API_KEY` | — | yes | DeepSeek API key |
| `AGENT_TARGET_DIR` | current dir | no | Project directory for file operations |
| `AGENT_WORKSPACE` | ./workspace | no | Sandbox directory for agent operations |
| `AGENT_MAX_FILE_KB` | 100 | no | Max file size the agent can read (KB) |
| `AGENT_MAX_TURNS` | 10 | no | Max tool-calling turns per task |
| `DAILY_COST_ALERT` | — | no | Daily spending threshold (USD) |
| `MONTHLY_COST_ALERT` | — | no | Monthly spending threshold (USD) |
| `ALERT_EMAIL` | — | no | Recipient for cost alert emails |
| `SMTP_SERVER` | — | no | SMTP server for email alerts |
| `SMTP_PORT` | 587 | no | SMTP port |
| `SMTP_USERNAME` | — | no | SMTP login |
| `SMTP_PASSWORD` | — | no | SMTP password |

---

## Dependencies

Python 3.8+ with these packages:

```
requests
flask
gunicorn
python-dotenv
```

All other modules used (sqlite3, json, pathlib, smtplib, etc.) are part of the Python standard library.

---

## Estimated Costs

At 700 requests/day with prompt caching enabled:

| | Without caching | With caching |
|--|----------------|--------------|
| Monthly | $25-30 | $20-25 |

Prompt caching accounts for the majority of savings. Additional reduction comes from output token capping and batching similar queries.

---

## What You Get

- A Python client for the DeepSeek API with prompt caching and cost tracking
- A coding agent with three modes (plan/agent/prompt) for different workflows
- Read-only plan mode for safe code review without write access
- Per-request cost logging to SQLite with daily/monthly budget monitoring
- A CLI that works in four ways: interactive chat, coding agent, API server, batch processing
- Docker setup for the API server with optional monitoring container
- Documentation covering setup, configuration, deployment, and integration
- Example code for Discord bots, Streamlit apps, and Flask integrations
