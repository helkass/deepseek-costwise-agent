# DeepSeek CostWise Agent - Implementation Guide

Set up DeepSeek API for 700 requests/day with prompt caching and cost optimization.

---

## 📋 Table of Contents

1. [Prerequisites](#prerequisites)
2. [Account Setup](#account-setup)
3. [Installation](#installation)
4. [Configuration](#configuration)
5. [Usage](#usage)
6. [Cost Optimization](#cost-optimization)
7. [Monitoring & Alerting](#monitoring--alerting)
8. [Troubleshooting](#troubleshooting)
9. [Production Deployment](#production-deployment)

---

## Prerequisites

- Python 3.8+
- pip or conda
- Terminal/Command line access
- Internet connection
- Email account (for DeepSeek signup)

---

## Account Setup

### Step 1: Create DeepSeek Account

```bash
# 1. Visit https://platform.deepseek.com
# 2. Click "Sign Up"
# 3. Enter email & password
# 4. Verify email
# 5. Login to dashboard
```

### Step 2: Create API Key

```bash
# In dashboard, navigate to:
# Settings → API Keys → Create New Key

# You'll get a key like:
# sk-123abc456def...

# 🔐 IMPORTANT: Save this securely! Don't share it!
```

### Step 3: Add Credits

```bash
# Go to: Settings → Billing
# Click "Top-up Credits"
# Add $10-20 (sufficient for several months at 700 req/day)

# Pricing (as of 2026):
# - Input: $0.435 per 1M tokens
# - Output: $0.87 per 1M tokens
# - With caching: 50% discount on cached input

# For 700 req/day (~21,000/month):
# - Without optimization: $30-40/month
# - With optimization: $20-25/month
```

---

## Installation

### Step 1: Create Project Directory

```bash
mkdir deepseek-costwise-agent
cd deepseek-costwise-agent
```

### Step 2: Create Virtual Environment

```bash
# Using venv (built-in)
python -m venv venv

# Activate it
# On macOS/Linux:
source venv/bin/activate

# On Windows:
venv\Scripts\activate
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt

# This installs:
# - requests (HTTP client)
# - python-dotenv (environment variables)
```

### Step 4: Copy Implementation Files

You should have these files:
```
deepseek-costwise-agent/
├── src/
│   ├── __init__.py          # Package exports
│   ├── agent.py             # CodingAgent with 3 modes
│   ├── agent_tools.py       # Tool definitions & file operations
│   ├── client.py            # Main DeepSeek API client
│   ├── config.py            # Configuration & pricing
│   ├── main.py              # CLI & API server
│   ├── monitor.py           # Cost tracking & alerts
│   └── wsgi.py              # WSGI entry point
├── examples/basic_usage.py  # Examples & tests
├── requirements.txt         # Dependencies
├── .env                     # Environment variables (you create)
├── Dockerfile               # Container setup
├── docker-compose.yml       # Multi-service orchestration
├── SETUP_GUIDE.md           # This file
└── README.md                # Main documentation
```

---

## Configuration

### Step 1: Set Environment Variables

Create `.env` file in project root:

```bash
# .env
DEEPSEEK_API_KEY=sk-your-actual-key-here
```

**Or set system environment variable:**

```bash
# macOS/Linux
export DEEPSEEK_API_KEY="sk-your-actual-key-here"

# Windows (PowerShell)
$env:DEEPSEEK_API_KEY="sk-your-actual-key-here"

# Windows (cmd)
set DEEPSEEK_API_KEY=sk-your-actual-key-here
```

### Step 2: Customize Config (Optional)

Edit `src/config.py` to customize:

```python
# Token limits
MODEL_CONFIG.max_completion_tokens = 8_000  # Reduce to save costs

# Caching
OPTIMIZATION_CONFIG.enable_prompt_caching = True  # keep enabled

# Batching
OPTIMIZATION_CONFIG.enable_batch_processing = True  # For future

# Logging level
LOGGING_CONFIG.log_level = "INFO"  # DEBUG for troubleshooting
```

---

## Usage

### Quick Start (5 minutes)

```python
from src import DeepSeekV4Client
import os

# Set API key
os.environ["DEEPSEEK_API_KEY"] = "sk-your-key"

# Create client
client = DeepSeekV4Client()

# Send message
response = client.chat("Explain quantum computing briefly")

# Check response
if response.success:
    print(response.content)
    print(f"Cost: ${response.tokens.calculate_cost():.4f}")
    print(f"Cached: {response.cached}")
else:
    print(f"Error: {response.error}")
```

### Common Use Cases

#### 1. Simple Chat

```python
response = client.chat(
    user_message="What is Python?",
    max_tokens=300,
)
```

#### 2. Code Review

```python
response = client.code_review("""
def calculate(items):
    total = 0
    for item in items:
        total += item
    return total
""")
```

#### 3. Data Analysis

```python
response = client.analyze_data(
    data_description="Customer purchase history",
    data_sample="UserID, Amount, Date\n1, 100, 2024-01",
)
```

#### 4. Custom System Prompt

```python
custom_prompt = """You are a helpful assistant.
Be concise and accurate."""

response = client.chat(
    user_message="Your question",
    system_prompt=custom_prompt,
    max_tokens=500,
)
```

### Batch Processing Pattern (For Non-Urgent Tasks)

```python
# For tasks that can wait up to 24 hours
# You'd get 50% cost reduction

pending_requests = [
    "Generate report for Q1",
    "Analyze historical data",
    "Create content summary",
]

# Queue them (non-blocking)
for task in pending_requests:
    # Submit to batch API
    # (DeepSeek doesn't have native batch, but you can implement)
    pass
```

---

## Cost Optimization

### 1. Prompt Caching (90% Reduction on Cached)

**How it works:**
- System prompts are static (placed first)
- Cached for 5 minutes
- Reused requests cost 90% less

**Example:**
```python
system_prompt = """You are a code assistant...
[2000+ tokens of static instructions]"""

# Request 1: Full cost = $0.003
response1 = client.chat("How do I read files?", system_prompt)

# Request 2-10 (within 5 min): 90% cheaper!
for i in range(10):
    response = client.chat("How do I write files?", system_prompt)
    # Each call costs ~$0.00003 instead of $0.003!
```

### 2. Output Token Capping

```python
# ❌ Bad: Don't let output ramble
response = client.chat("Write me a blog post", max_tokens=32_000)

# ✅ Good: Cap at realistic amount
response = client.chat("Write me a blog post", max_tokens=2_000)
```

### 3. Batch Processing (50% Reduction)

```python
# Real-time requests (90% of workload)
response = client.chat("Urgent question")  # Full price

# Batch requests (10% of workload)
# Submit to batch API overnight → 50% discount
# (Implement using OpenAI Batch or custom queue)
```

### 4. Request Reduction

```python
# ❌ Bad: Making unnecessary requests
for item in items:
    response = client.chat(f"Analyze {item}")  # 100 requests

# ✅ Good: Batch into single request
all_items = ", ".join(items)
response = client.chat(f"Analyze all: {all_items}")  # 1 request
```

---

## Monitoring & Alerting

### View Usage Statistics

```python
# Get stats
stats = client.get_stats()
print(stats)
# Output:
# {
#   'total_requests': 42,
#   'total_cost': '$0.15',
#   'cache_hits': 23,
#   'cache_hit_rate': '54.8%',
#   'avg_cost_per_request': '$0.0036'
# }
```

### Save Statistics

```python
# Saves to SQLite database (deepseek_costs.db)
client.save_stats()
```

### View Statistics

```python
# Print nice format
stats = client.get_stats()
print(stats)

# Or print directly
client.print_stats()
```

### Daily Budget Monitoring

```bash
python -m src.monitor --monitor
```

This checks daily/monthly thresholds and sends alerts. Configure via `.env`:

```bash
DAILY_COST_ALERT=1.0       # Alert if daily cost > $1
MONTHLY_COST_ALERT=30.0    # Alert if monthly cost > $30
ALERT_EMAIL=you@email.com  # Optional: email for alerts
```

---

## Troubleshooting

### Issue 1: "DEEPSEEK_API_KEY not set"

```bash
# Solution: Set environment variable

# Option 1: Create .env file
echo 'DEEPSEEK_API_KEY=sk-your-key' > .env

# Option 2: Export in shell
export DEEPSEEK_API_KEY="sk-your-key"

# Option 3: Pass directly
client = DeepSeekV4Client(api_key="sk-your-key")
```

### Issue 2: "401 Unauthorized"

```bash
# Problem: Invalid API key

# Solutions:
1. Check key spelling (copy-paste from dashboard)
2. Ensure key hasn't been revoked
3. Create new key in dashboard
4. Check that it's "sk-" not "user-"
```

### Issue 3: "429 Too Many Requests"

```bash
# Problem: Rate limited

# Solutions:
# Client auto-retries with exponential backoff
# But if persistent, space out requests:

import time
for request in requests:
    response = client.chat(request)
    time.sleep(0.5)  # Add delay
```

### Issue 4: "Connection timeout"

```bash
# Problem: Network issue

# Solutions:
1. Check internet connection
2. Try again (might be temporary API issue)
3. Increase timeout in config:

MODEL_CONFIG.timeout_seconds = 120  # Default 60
```

### Issue 5: "Max tokens exceeded"

```bash
# Problem: Output too long

# Solution: Cap output tokens

response = client.chat(
    message,
    max_tokens=500,  # Add this
)
```

---

## Production Deployment

### Checklist

- [ ] API key stored securely (use environment variable, not hardcoded)
- [ ] Error handling implemented
- [ ] Logging enabled
- [ ] Cost monitoring active
- [ ] Rate limiting configured
- [ ] Retry logic tested
- [ ] Tests written
- [ ] Documentation updated

### Secure Deployment

```python
# ❌ DON'T DO THIS
client = DeepSeekV4Client(api_key="sk-123abc...")

# ✅ DO THIS
import os
from dotenv import load_dotenv

load_dotenv()
api_key = os.getenv("DEEPSEEK_API_KEY")
if not api_key:
    raise ValueError("DEEPSEEK_API_KEY environment variable not set")

client = DeepSeekV4Client(api_key=api_key)
```

### Docker Deployment

```dockerfile
# Dockerfile
FROM python:3.9-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

ENV DEEPSEEK_API_KEY=${DEEPSEEK_API_KEY}

CMD ["python", "your_main_script.py"]
```

```bash
# Build
docker build -t deepseek-costwise-agent .

# Run
docker run -e DEEPSEEK_API_KEY=sk-xxx deepseek-costwise-agent
```

### Systemd Service (Linux)

```ini
# /etc/systemd/system/deepseek-costwise-agent.service
[Unit]
Description=DeepSeek CostWise Agent Agent
After=network.target

[Service]
Type=simple
User=nobody
WorkingDirectory=/home/user/deepseek-costwise-agent
Environment="DEEPSEEK_API_KEY=sk-xxx"
ExecStart=/home/user/deepseek-costwise-agent/venv/bin/python -m src.main
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

```bash
# Enable & start
sudo systemctl enable deepseek-costwise-agent
sudo systemctl start deepseek-costwise-agent

# Check status
sudo systemctl status deepseek-costwise-agent

# View logs
sudo journalctl -u deepseek-costwise-agent -f
```

---

## Advanced: Integration Examples

### Integration with Flask Web App

```python
from flask import Flask, request, jsonify
from src import DeepSeekV4Client
import os

app = Flask(__name__)
client = DeepSeekV4Client()

@app.route("/api/chat", methods=["POST"])
def chat():
    data = request.json
    message = data.get("message")
    
    response = client.chat(message)
    
    return jsonify({
        "success": response.success,
        "content": response.content,
        "cost": f"${response.tokens.calculate_cost():.4f}",
    })

if __name__ == "__main__":
    app.run(debug=False)
```

### Integration with Discord Bot

```python
import discord
from discord.ext import commands
from src import DeepSeekV4Client
import os

bot = commands.Bot(command_prefix="!")
client = DeepSeekV4Client()

@bot.command(name="ask")
async def ask(ctx, *, question):
    """Ask DeepSeek a question"""
    async with ctx.typing():
        response = client.chat(question)
        
        if response.success:
            await ctx.send(f"🤖 {response.content[:2000]}")  # Discord 2000 char limit
            await ctx.send(f"💰 Cost: ${response.tokens.calculate_cost():.4f}")
        else:
            await ctx.send(f"❌ Error: {response.error}")

bot.run(os.getenv("DISCORD_TOKEN"))
```

### Integration with Streamlit App

```python
import streamlit as st
from src import DeepSeekV4Client
import os

st.title("🤖 DeepSeek CostWise Agent Chat")

client = DeepSeekV4Client()

if "messages" not in st.session_state:
    st.session_state.messages = []

# Display chat history
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.write(msg["content"])

# Input
if prompt := st.chat_input("Ask anything..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    
    with st.chat_message("assistant"):
        response = client.chat(prompt)
        
        if response.success:
            st.write(response.content)
            st.caption(f"💰 Cost: ${response.tokens.calculate_cost():.4f} | "
                      f"⏱️ {response.latency_ms:.0f}ms | "
                      f"📌 Cached: {response.cached}")
            st.session_state.messages.append({"role": "assistant", "content": response.content})
        else:
            st.error(f"Error: {response.error}")
```

---

## Summary

### Quick Reference

```bash
# Setup (one-time)
python -m venv venv
source venv/bin/activate  # macOS/Linux
pip install -r requirements.txt
echo 'DEEPSEEK_API_KEY=sk-xxx' > .env

# Usage
python -c "
from src import DeepSeekV4Client
import os
os.environ['DEEPSEEK_API_KEY'] = 'sk-xxx'
client = DeepSeekV4Client()
r = client.chat('Hello!')
print(r.content)
"

# Run examples
python examples/basic_usage.py

# Monitor costs
python -c "
from src import DeepSeekV4Client
c = DeepSeekV4Client()
c.print_stats()
"
```

### Monthly Cost Projection (700 req/day)

```
Without optimization:
- Raw API calls: $25-30/month

With optimizations:
- Prompt caching: -50% = $15/month
- Batch API (30%): -50% = $7.50/month
- Output capping: -10% = $6.75/month
- Total: $20-25/month

Monthly budget: $30-40 (safe margin)
```

---

## Support & Resources

- DeepSeek Docs: https://docs.deepseek.com
- API Reference: https://platform.deepseek.com/api-docs
- GitHub Issues: Create issues if you find bugs
- Cost Calculator: Use `client.print_stats()` for current spend

---

## Next Steps

1. Setup account & get API key
2. Install dependencies
3. Run examples
4. Integrate into your application
5. Monitor costs
6. Optimize further based on usage patterns
