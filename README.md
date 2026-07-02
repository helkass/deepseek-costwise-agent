# 🤖 DeepSeek Coding Agent

<div align="center">

[![Python](https://img.shields.io/badge/Python-3.8%2B-3776AB?logo=python&logoColor=white)](https://python.org)
[![License](https://img.shields.io/badge/License-MIT-green)](LICENSE)
[![DeepSeek](https://img.shields.io/badge/DeepSeek-V4-blue)](https://platform.deepseek.com)

**Coding assistant with 3 modes: Plan (read-only) · Agent (full access) · Prompt (directive)**

*Prompt caching, cost tracking, monitoring — built in.*

</div>

---

> **⭐ Star this repo if you find it useful!**

---

### Why this project?

| Problem | Solution |
|---------|----------|
| Analysis or execution? Pick the wrong one and you might break something | **3 modes**: `--plan` (read-only, safe) / `--agent` (full access) / `--prompt` (directive) |
| API bills add up fast | **Prompt caching** cuts input costs by ~50%, plus cost monitoring with budget alerts |
| Worried an AI agent will wreck your codebase | **Plan mode locks write/delete** — it can only read and analyze |
| No idea how much each request costs | **Per-request tracking** logged to a local SQLite database |
| Don't want to spend hours setting things up | **Single CLI** — chat, agent, API server, and batch modes in one command |

---

### 🎬 Quick Demo

```bash
# Read-only code review (safe for any project)
python -m src.main --plan "Review src/client.py for security issues"

# Full coding assistant
python -m src.main --agent "Refactor this function to use async/await"
```

---

## 🎯 Quick Start (5 Minutes)

### 1. Prerequisites
- Python 3.8+
- pip
- DeepSeek account with API key

### 2. Setup

```bash
# Clone or create project directory
mkdir deepseek-costwise-agent && cd deepseek-costwise-agent

# Create virtual environment
python -m venv venv

# Activate virtual environment
# macOS/Linux:
source venv/bin/activate
# Windows:
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy environment template
cp .env.example .env

# Edit .env with your API key
# Edit .env and replace: sk-your-actual-key-here
```

### 3. First Run

```bash
# Interactive chat mode
python -m src.main
```

---

## 📁 Project Structure

```
deepseek-costwise-agent/
│
├── src/
│   ├── __init__.py           # Package exports
│   ├── agent.py              # CodingAgent with plan/agent/prompt modes
│   ├── agent_tools.py        # Tool definitions and file operations
│   ├── client.py             # Main API client (with caching)
│   ├── config.py             # Configuration & settings
│   ├── main.py               # CLI interface (interactive + server + agent modes)
│   ├── monitor.py            # Cost monitoring & alerts
│   └── wsgi.py               # WSGI entry point
│
├── examples/basic_usage.py         # Usage examples
│
├── requirements.txt             # Python dependencies
├── .env.example                 # Environment template
├── .env                         # Your API key (DON'T COMMIT!)
│
├── SETUP_GUIDE.md              # Detailed setup instructions
├── README.md                   # This file
│
├── deepseek_costs.db           # Cost tracking database (auto-generated, SQLite)
├── deepseek_alerts.json        # Alert history (auto-generated)
├── deepseek_api.log            # API logs (auto-generated)
│
└── venv/                       # Virtual environment (git ignored)
```

---

## 🔑 API Key Setup

### Get Your API Key

1. Visit: https://platform.deepseek.com
2. Sign up or login
3. Go to: **Settings → API Keys**
4. Click: **Create New Key**
5. Copy the key (starts with `sk-`)

### Add to .env

Create `.env` file:

```bash
# .env
DEEPSEEK_API_KEY=sk-your-actual-key-here
```

Or use command line:

```bash
# macOS/Linux
export DEEPSEEK_API_KEY="sk-your-key-here"

# Windows PowerShell
$env:DEEPSEEK_API_KEY="sk-your-key-here"

# Windows cmd
set DEEPSEEK_API_KEY=sk-your-key-here
```

---

## 💰 Add Credits to Your Account

1. Go to: https://platform.deepseek.com/account/billing
2. Click: **Top-up Credits**
3. Add: $10-20 (sufficient for months at 700 req/day)

**Cost estimate for your usage (700 req/day):**
- Without optimization: $25-30/month
- **With optimization: $20-25/month** ✅

---

## 🚀 Usage Modes

### Mode 1: Coding Agent (with File Tools)

An intelligent coding assistant that can read, write, and search files. Supports three sub-modes:

```bash
# Agent mode (default) - Full read/write/edit access
python -m src.main --agent
python -m src.main --agent "Refactor main.py to use async"

# Plan mode - Read-only code analysis (safe for audits)
python -m src.main --plan
python -m src.main --plan "Review src/client.py for bugs"

# Prompt mode - Follow user instructions directly
python -m src.main --prompt
python -m src.main --prompt "Add error handling to all API calls"
```

#### Agent Modes Comparison

| Mode | Baca File | Tulis/Edit | Cari | Hapus | Cocok Untuk |
|------|-----------|------------|------|-------|-------------|
| **plan** | ✅ | ❌ | ✅ | ❌ | Review code, audit, arsitektur planning |
| **agent** | ✅ | ✅ | ✅ | ✅ | Implementasi, refactor, debugging |
| **prompt** | ✅ | ✅ | ✅ | ✅ | Task spesifik sesuai instruksi user |

#### Plan Mode (Read-Only)

```bash
# Interactive plan mode
python -m src.main --plan

# Single-shot plan analysis
python -m src.main --plan "Audit security issues in src/client.py"
```

Plan mode only exposes **read-only tools**:
- `read_file` — read file contents
- `list_files` — list directory contents
- `search_in_files` — search for patterns
- `get_file_info` — get file metadata

Write, edit, delete, and create operations are disabled — safe for exploration.

#### Agent Mode (Full Access)

```bash
# Interactive agent
python -m src.main --agent

# Single-shot task
python -m src.main --agent "Create a new module src/parser.py"
```

Agent mode exposes **all 8 tools**:
- All plan mode tools (read-only)
- `write_file` — write/edit files
- `create_directory` — create directories
- `delete_file` — delete files
- `get_project_structure` — view full project tree

#### Prompt Mode (Direct Instructions)

```bash
python -m src.main --prompt "Refactor all sync HTTP calls to use aiohttp"
```

Prompt mode follows user instructions step by step with all tools available.

#### Interactive Commands

While in any agent mode, use these commands:

```
/mode plan|agent|prompt   - Switch modes mid-session
/history                  - Show conversation history
/reset                    - Reset conversation
/exit or Ctrl+C           - Exit
```

Example session switching modes:

```
You: /mode plan
🔄 Switched to 📋 Plan mode

You: /mode agent
🔄 Switched to 🤖 Agent mode
```

#### Using CodingAgent in Python

```python
from src import CodingAgent, DeepSeekV4Client

client = DeepSeekV4Client()

# Agent mode (full access)
agent = CodingAgent(client, mode="agent")
result = agent.run("Refactor this function to use async/await")
print(result)

# Plan mode (read-only analysis)
planner = CodingAgent(client, mode="plan")
analysis = planner.run("Review src/main.py for security issues")
print(analysis)

# Switch modes mid-session
agent.reset(mode="plan")  # Changed to read-only mode
analysis = agent.run("What does this function do?")
```

### Mode 2: Interactive Chat

```bash
python -m src.main
```

Features:
- Real-time responses
- Automatic prompt caching
- Cost tracking per message
- Commands: `stats`, `cost`, `exit`

Example session:
```
You: Explain machine learning
🤖 DeepSeek: Machine learning is...
   [⚪ Full | $0.0012 | 245ms]

You: stats
📊 Current Usage:
  total_requests: 5
  total_cost: $0.0145
  cache_hit_rate: 40.0%
  ...

You: exit
Goodbye! 👋
```

### Mode 3: API Server

```bash
python -m src.main --server
```

Features:
- RESTful API endpoints
- Runs on http://localhost:5000
- Perfect for integrations

**Endpoints:**

```bash
# Send message
curl -X POST http://localhost:5000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"message":"Hello"}'

# Get statistics
curl http://localhost:5000/api/stats

# Health check
curl http://localhost:5000/api/health
```

### Mode 4: Batch Processing

```bash
python -m src.main --batch
```

Features:
- Process multiple queries at once
- Useful for non-interactive workloads
- Cost summary

### Mode 5: Run Examples

```bash
python -m examples.basic_usage
```

Shows 8 different usage patterns with explanations.

---

## 🔧 Configuration

### Agent Settings

Environment variables:

| Variable | Default | Description |
|----------|---------|-------------|
| `AGENT_TARGET_DIR` | current dir | Project directory for file operations |
| `AGENT_MAX_FILE_KB` | 100 | Max file size (KB) the agent can read |
| `AGENT_MAX_TURNS` | 10 | Max tool-calling turns per round |

### Important Settings (in `src/config.py`)

```python
# Max output tokens (control costs)
MODEL_CONFIG.max_completion_tokens = 8_000

# Temperature (0.0 = deterministic, 1.0 = random)
MODEL_CONFIG.temperature = 0.7

# Enable prompt caching (recommended: True)
OPTIMIZATION_CONFIG.enable_prompt_caching = True

# Cache timeout (how long to keep cached prompts)
OPTIMIZATION_CONFIG.cache_ttl_minutes = 5

# Cost tracking
OPTIMIZATION_CONFIG.track_costs = True
```

### Customize for Your Needs

```python
# Reduce max tokens to save costs
MODEL_CONFIG.max_completion_tokens = 2_000

# More deterministic responses
MODEL_CONFIG.temperature = 0.3

# Longer cache retention
OPTIMIZATION_CONFIG.cache_ttl_minutes = 30
```

---

## 💡 Usage Examples

### Simple Chat

```python
from src import DeepSeekV4Client

client = DeepSeekV4Client()

response = client.chat("What is Python?")
print(response.content)
print(f"Cost: ${response.tokens.calculate_cost():.4f}")
```

### Code Review

```python
response = client.code_review("""
def calculate(items):
    total = 0
    for item in items:
        total += item
    return total
""")
print(response.content)
```

### Custom System Prompt

```python
system_prompt = """You are a Python expert.
Provide code solutions with explanations."""

response = client.chat(
    "How to read a JSON file?",
    system_prompt=system_prompt,
)
print(response.content)
```

### Batch Multiple Requests

```python
questions = [
    "What is AI?",
    "Explain neural networks",
    "How does deep learning work?",
]

for question in questions:
    response = client.chat(question)
    print(f"Q: {question}")
    print(f"A: {response.content}\n")
```

---

## 📊 Cost Monitoring

### View Current Costs

```bash
# Print report
python -m src.monitor

# Or with full details
python -m src.monitor --report
```

**Output:**
```
══════════════════════════════════════════════════════════
💰 DeepSeek CostWise Agent - Cost Monitoring Report
══════════════════════════════════════════════════════════

📅 Today (2024-07-02)
   Requests:  142
   Cost:      $0.18/$1.00 🟢 OK

📊 This Month (2024-07)
   Requests:  4,284
   Cost:      $5.42/$30.00 🟢 OK

📈 Projections (if 700 req/day)
   Daily:     $0.58
   Monthly:   $17.40
   Budget:    $30.00

💳 Budget Remaining: $24.58/month

══════════════════════════════════════════════════════════
```

### Set Up Alerts

Edit `.env`:

```bash
DAILY_COST_ALERT=1.0          # Alert if daily cost > $1
MONTHLY_COST_ALERT=30.0       # Alert if monthly cost > $30
ALERT_EMAIL=your-email@example.com
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your-email@gmail.com
SMTP_PASSWORD=your-app-password
```

Run monitoring:

```bash
python -m src.monitor --monitor
```

---

## 🔐 Security Best Practices

### ❌ DON'T DO THIS

```python
# Never hardcode API key
client = DeepSeekV4Client(api_key="sk-123abc...")

# Never commit .env to git
# Never share API key
```

### ✅ DO THIS

```python
# Use environment variables
import os
os.environ["DEEPSEEK_API_KEY"] = "sk-..."

# Or load from .env
from dotenv import load_dotenv
load_dotenv()

# Use in code
client = DeepSeekV4Client()  # Auto-loads from env
```

### .gitignore Setup

```bash
# Create or update .gitignore
echo ".env" >> .gitignore
echo "*.log" >> .gitignore
echo "deepseek_*.json" >> .gitignore
echo "venv/" >> .gitignore
```

---

## 🐳 Docker Deployment

### Build Docker Image

```bash
docker build -t deepseek-costwise-agent .
```

### Run with Docker

```bash
docker run \
  -e DEEPSEEK_API_KEY=sk-xxx \
  -p 5000:5000 \
  deepseek-costwise-agent
```

### Docker Compose (Optional)

```yaml
# docker-compose.yml
version: '3'
services:
  deepseek:
    build: .
    environment:
      DEEPSEEK_API_KEY: ${DEEPSEEK_API_KEY}
      FLASK_ENV: production
    ports:
      - "5000:5000"
    volumes:
      - ./deepseek_costs.db:/app/deepseek_costs.db
```

Run:
```bash
docker-compose up
```

---

## 🌐 Web Integration Examples

### Flask Web App

See `src/main.py` for `/api/chat` endpoint example.

Quick Flask app:
```bash
python -m src.main --server
```

Then access at: http://localhost:5000/api/chat

### Discord Bot

```python
# bot.py
import discord
from discord.ext import commands
from src import DeepSeekV4Client

bot = commands.Bot(command_prefix="!")
client = DeepSeekV4Client()

@bot.command(name="ask")
async def ask(ctx, *, question):
    response = client.chat(question)
    await ctx.send(response.content[:2000])

bot.run("your-token")
```

### Streamlit App

```python
# app.py
import streamlit as st
from src import DeepSeekV4Client

st.title("DeepSeek Chat")
client = DeepSeekV4Client()

prompt = st.text_input("Ask anything:")
if prompt:
    response = client.chat(prompt)
    st.write(response.content)
    st.info(f"Cost: ${response.tokens.calculate_cost():.4f}")
```

Run:
```bash
streamlit run app.py
```

---

## 🔍 Troubleshooting

### Error: "DEEPSEEK_API_KEY not set"

**Fix:**
```bash
# Set environment variable
export DEEPSEEK_API_KEY="sk-your-key"

# Or create .env file
echo "DEEPSEEK_API_KEY=sk-your-key" > .env
```

### Error: "Invalid mode '...'"

**Fix:** Use valid mode names: `plan`, `agent`, or `prompt`.
```bash
# ✅ Correct
python -m src.main --plan
python -m src.main --agent
python -m src.main --prompt

# ❌ Wrong
python -m src.main --audit
```

### Error: "401 Unauthorized"

**Fix:**
- Check API key is correct
- Verify key hasn't been revoked
- Create new key in dashboard

### Error: "Rate limited (429)"

**Fix:**
- Client automatically retries with backoff
- Add delays between requests if persistent
- Contact DeepSeek support if recurring

### Error: "Connection timeout"

**Fix:**
- Check internet connection
- Increase timeout: `MODEL_CONFIG.timeout_seconds = 120`
- Try again (might be temporary API issue)

### Low cache hit rate

**Fix:**
- Ensure system prompts are static (no variables)
- Keep system prompts same for related requests
- Check `enable_prompt_caching = True` in config

### High costs

**Fix:**
- Check `max_completion_tokens` (reduce if too high)
- Enable prompt caching (should be on by default)
- Batch similar requests together
- Review logs: `tail -f deepseek_api.log`

---

## 📈 Performance Optimization Tips

### 1. Prompt Caching (90% Savings on Cached)

```python
# Static system prompt (cached)
SYSTEM_PROMPT = """You are a helpful assistant..."""

# Multiple requests reuse cache
for query in queries:
    response = client.chat(query, system_prompt=SYSTEM_PROMPT)
    # First call: $0.003
    # Subsequent calls within 5min: $0.00003 (90% cheaper!)
```

### 2. Batch Similar Queries

```python
# ❌ Bad: 10 separate requests
for item in items:
    client.chat(f"Analyze {item}")

# ✅ Good: 1 request with all items
items_str = ", ".join(items)
client.chat(f"Analyze all: {items_str}")
```

### 3. Output Token Capping

```python
# ✅ Cap output to realistic amount
response = client.chat(query, max_tokens=500)

# ❌ Don't allow unlimited output
response = client.chat(query, max_tokens=32000)
```

### 4. Request Deduplication

```python
# Cache responses locally for duplicate queries
from functools import lru_cache

@lru_cache(maxsize=100)
def get_answer(question: str):
    response = client.chat(question)
    return response.content
```

---

## 📚 API Reference

### DeepSeekV4Client Methods

```python
# Main method
client.chat(
    user_message: str,
    system_prompt: Optional[str] = None,
    max_tokens: Optional[int] = None,
    temperature: Optional[float] = None,
    use_cache: bool = True,
) -> ApiResponse

# Convenience methods
client.code_review(code: str, language: str = "python") -> ApiResponse
client.analyze_data(data_description: str, data_sample: str) -> ApiResponse

# Monitoring
client.get_stats() -> Dict
client.print_stats()
client.save_stats(tokens_usage: Optional[TokenUsage] = None, latency_ms: float = 0.0)
```

### CodingAgent Methods

```python
agent = CodingAgent(
    client: DeepSeekV4Client,
    mode: str = "agent",       # "plan", "agent", or "prompt"
    max_turns: Optional[int] = None,
)

# Run a task
result: str = agent.run(task: str)

# Reset conversation (optionally switch mode)
agent.reset(mode: Optional[str] = None)

# Get tools available for current mode
tools: List[Dict] = agent.get_available_tools()

# Print conversation history
agent.print_conversation()
```

### ApiResponse Object

```python
response.success: bool              # Request succeeded
response.content: str               # Response text
response.error: Optional[str]       # Error message
response.tokens: TokenUsage         # Token info
response.latency_ms: float          # Response time
response.cached: bool               # Was response cached
```

### TokenUsage Object

```python
tokens.input_tokens: int            # Tokens in prompt
tokens.output_tokens: int           # Tokens in response
tokens.cached_input_tokens: int     # Cached tokens saved
tokens.is_cached_hit: bool          # Was cache used
tokens.calculate_cost() -> float    # Cost in USD
```

---

## Next Steps

1. Set up your API key
2. Try `python -m src.main` for interactive chat
3. Use `python -m src.main --agent` for the coding assistant
4. Use `python -m src.main --plan` for read-only code review
5. Check costs with `python -m src.monitor`
6. Integrate into your own application
7. Set up cost alerts if needed
8. Deploy with Docker when you're ready

---

## 📞 Support & Resources

- **DeepSeek Docs:** https://docs.deepseek.com
- **API Console:** https://platform.deepseek.com
- **Issue Tracker:** Create GitHub issues
- **Email Support:** support@deepseek.com

---

## 📄 License

This implementation is provided as-is for use with DeepSeek API.

---

## 💰 Cost Summary

**For 700 requests/day:**

| Metric | Value |
|--------|-------|
| Daily Requests | 700 |
| Monthly Requests | 21,000 |
| **With Optimization** | **~$20-25/month** |
| Without Optimization | ~$25-30/month |
| Cache Hit Rate | 40-60% |

Optimization comes from prompt caching (biggest win), batch processing, and output capping.

---

## Getting Started

```bash
python -m src.main
```

---

**Last updated:** July 2024
