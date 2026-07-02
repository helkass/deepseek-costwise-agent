# Production Deployment Guide - DeepSeek CostWise Agent

Deploying to production environments.

---

## 📋 Pre-Deployment Checklist

- [ ] API key stored securely (environment variable)
- [ ] .env file NOT in version control
- [ ] Requirements.txt up to date
- [ ] Tests pass
- [ ] Cost monitoring configured
- [ ] Alert email configured
- [ ] Backup strategy in place
- [ ] Documentation updated
- [ ] Error logging enabled

---

## 🌍 Deployment Options

### Option 1: Linux Server (Recommended for Cost Control)

**Setup Time:** ~10 minutes  
**Monthly Cost:** ~$5-15 (VPS) + $20-25 (DeepSeek)  
**Best For:** Small to medium deployments

#### Step 1: Provision Server

```bash
# Example: DigitalOcean/Linode $5/month droplet
# Ubuntu 22.04, 1GB RAM, 25GB SSD

# SSH into server
ssh root@your-server-ip
```

#### Step 2: Install Dependencies

```bash
# Update system
apt update && apt upgrade -y

# Install Python
apt install -y python3.9 python3-pip python3-venv git

# Install other tools
apt install -y curl wget htop tmux
```

#### Step 3: Clone Repository

```bash
cd /home
git clone https://github.com/your-username/deepseek-costwise-agent.git
cd deepseek-costwise-agent

# Create virtual environment
python3.9 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

#### Step 4: Configure Environment

```bash
# Create .env file
nano .env

# Add:
DEEPSEEK_API_KEY=sk-your-key-here
FLASK_ENV=production
LOG_LEVEL=INFO
```

#### Step 5: Setup Service

Create systemd service:

```bash
sudo nano /etc/systemd/system/deepseek.service
```

Add:

```ini
[Unit]
Description=DeepSeek CostWise Agent API
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/home/deepseek-costwise-agent
Environment="DEEPSEEK_API_KEY=sk-xxx"
Environment="FLASK_ENV=production"
ExecStart=/home/deepseek-costwise-agent/venv/bin/python -m src.main --server
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
```

Enable and start:

```bash
sudo systemctl daemon-reload
sudo systemctl enable deepseek
sudo systemctl start deepseek
sudo systemctl status deepseek
```

Check logs:

```bash
sudo journalctl -u deepseek -f
```

---

### Option 2: Docker (Easiest for Scaling)

**Setup Time:** ~5 minutes  
**Best For:** Quick deployment, container orchestration

#### Step 1: Install Docker

```bash
# Ubuntu/Debian
curl -fsSL https://get.docker.com -o get-docker.sh
sh get-docker.sh

# Verify
docker --version
docker-compose --version
```

#### Step 2: Deploy

```bash
# Clone repo
git clone https://github.com/your-username/deepseek-costwise-agent.git
cd deepseek-costwise-agent

# Set environment
export DEEPSEEK_API_KEY="sk-your-key-here"

# Run with docker-compose
docker-compose up -d

# Check logs
docker-compose logs -f deepseek-api
```

#### Step 3: Monitor

```bash
# View running containers
docker ps

# Check API health
curl http://localhost:5000/api/health

# View stats
curl http://localhost:5000/api/stats
```

---

### Option 3: Cloud Platforms

#### Heroku (Simple but Expensive)

```bash
# Login
heroku login

# Create app
heroku create your-deepseek-app

# Set environment
heroku config:set DEEPSEEK_API_KEY=sk-xxx

# Deploy
git push heroku main

# View logs
heroku logs -t
```

#### AWS Lambda + API Gateway (Serverless)

```bash
# Install AWS CLI
pip install awscli

# Configure
aws configure

# Package and deploy using Serverless Framework
pip install serverless-python-requirements
serverless deploy
```

#### Google Cloud Run (Simple and Affordable)

```bash
# Install gcloud CLI
curl https://sdk.cloud.google.com | bash

# Configure
gcloud auth login
gcloud config set project your-project-id

# Deploy
gcloud run deploy deepseek-api \
  --source . \
  --set-env-vars DEEPSEEK_API_KEY=sk-xxx \
  --memory 512Mi \
  --timeout 3600 \
  --platform managed
```

---

## 🔒 Security Hardening

### 1. Firewall Configuration

```bash
# UFW (Uncomplicated Firewall)
sudo ufw enable
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow 22/tcp   # SSH
sudo ufw allow 5000/tcp # API
sudo ufw allow 443/tcp  # HTTPS
sudo ufw status
```

### 2. SSL/TLS (HTTPS)

```bash
# Install Certbot
sudo apt install -y certbot python3-certbot-nginx

# Get certificate
sudo certbot certonly --standalone -d your-domain.com

# Auto-renewal
sudo systemctl enable certbot.timer
sudo systemctl start certbot.timer
```

### 3. API Key Management

```bash
# ❌ NEVER hardcode keys
# ✅ Always use environment variables

# Rotate keys periodically (monthly)
# 1. Generate new key in DeepSeek console
# 2. Update environment variable
# 3. Delete old key
```

### 4. Rate Limiting

```python
# Add to main.py or create middleware
from functools import wraps
import time

def rate_limit(requests_per_minute=100):
    """Simple rate limiter"""
    calls = {}
    
    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            client_ip = request.remote_addr
            now = time.time()
            
            if client_ip not in calls:
                calls[client_ip] = []
            
            # Remove old calls
            calls[client_ip] = [t for t in calls[client_ip] if now - t < 60]
            
            if len(calls[client_ip]) >= requests_per_minute:
                return {"error": "Rate limit exceeded"}, 429
            
            calls[client_ip].append(now)
            return f(*args, **kwargs)
        
        return wrapper
    return decorator
```

### 5. Logging & Monitoring

```bash
# Enable detailed logging
export LOG_LEVEL=INFO

# Monitor API logs
tail -f deepseek_api.log

# Monitor system resources
htop

# Monitor disk space
df -h
```

---

## 📊 Performance Tuning

### 1. Worker Processes

For gunicorn (production WSGI):

```bash
pip install gunicorn

# Run with multiple workers
gunicorn -w 4 -b 0.0.0.0:5000 main:app
```

### 2. Caching Optimization

```python
# In src/config.py
OPTIMIZATION_CONFIG.cache_ttl_minutes = 30  # Longer cache
OPTIMIZATION_CONFIG.enable_prompt_caching = True
```

### 3. Database for Metrics (Optional)

```python
# Use PostgreSQL for better metrics storage
# Instead of JSON files

import psycopg2

conn = psycopg2.connect("dbname=deepseek user=postgres")
cur = conn.cursor()

# Store metrics
cur.execute("""
    INSERT INTO metrics (timestamp, cost, requests)
    VALUES (%s, %s, %s)
""", (now, cost, requests))
conn.commit()
```

---

## 🚨 Monitoring & Alerting

### 1. Status Page

```bash
# Monitor service status
systemctl status deepseek

# Or via API
curl http://localhost:5000/api/health
```

### 2. Cost Alerts

```bash
# Run monitor periodically
0 * * * * cd /home/deepseek-costwise-agent && python -m src.monitor --monitor
```

### 3. Error Tracking

```bash
# Use Sentry for error tracking
pip install sentry-sdk

import sentry_sdk
sentry_sdk.init("your-sentry-dsn")
```

### 4. Uptime Monitoring

```bash
# Use UptimeRobot or similar
# Monitor endpoint: http://your-domain.com/api/health
```

---

## 🔄 Backup & Recovery

### 1. Backup Metrics

```bash
# Backup daily
0 2 * * * tar -czf /backups/deepseek-$(date +%Y%m%d).tar.gz \
  /home/deepseek-costwise-agent/deepseek_*.json
```

### 2. Database Backups

```bash
# PostgreSQL backup
pg_dump deepseek > /backups/deepseek-$(date +%Y%m%d).sql

# Restore
psql deepseek < /backups/deepseek-20240702.sql
```

### 3. Recovery Plan

```
1. Stop service
   sudo systemctl stop deepseek

2. Restore files
   tar -xzf /backups/deepseek-20240702.tar.gz

3. Restart service
   sudo systemctl start deepseek

4. Verify health
   curl http://localhost:5000/api/health
```

---

## 📈 Scaling Strategy

### For Increasing Load (>700 req/day)

**Option 1: Horizontal Scaling (Multiple Servers)**

```bash
# Load balancer (nginx)
upstream deepseek_backends {
    server api1.example.com:5000;
    server api2.example.com:5000;
    server api3.example.com:5000;
}

server {
    listen 80;
    location /api {
        proxy_pass http://deepseek_backends;
    }
}
```

**Option 2: Kubernetes**

```yaml
# deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: deepseek-api
spec:
  replicas: 3
  selector:
    matchLabels:
      app: deepseek
  template:
    metadata:
      labels:
        app: deepseek
    spec:
      containers:
      - name: deepseek
        image: deepseek-api:latest
        env:
        - name: DEEPSEEK_API_KEY
          valueFrom:
            secretKeyRef:
              name: deepseek-secret
              key: api-key
        ports:
        - containerPort: 5000
```

**Option 3: Batch Processing**

```python
# For non-urgent requests
# Submit to batch API for 50% cost savings
# Process overnight with lower priority
```

---

## 🧪 Testing

### Unit Tests

```python
# test_deepseek.py
import unittest
from src import DeepSeekV4Client

class TestDeepSeekClient(unittest.TestCase):
    def setUp(self):
        self.client = DeepSeekV4Client()
    
    def test_simple_chat(self):
        response = self.client.chat("Hello")
        self.assertTrue(response.success)
        self.assertIsNotNone(response.content)
    
    def test_code_review(self):
        response = self.client.code_review("print('hello')")
        self.assertTrue(response.success)
    
    def test_cost_calculation(self):
        response = self.client.chat("Test")
        cost = response.tokens.calculate_cost()
        self.assertGreater(cost, 0)

if __name__ == '__main__':
    unittest.main()
```

Run tests:

```bash
python -m pytest test_deepseek.py -v
```

---

## 📝 Maintenance Schedule

| Task | Frequency | Command |
|------|-----------|---------|
| Check logs | Daily | `journalctl -u deepseek -n 50` |
| Monitor costs | Daily | `python -m src.monitor` |
| Update dependencies | Weekly | `pip install --upgrade -r requirements.txt` |
| Backup metrics | Weekly | `tar -cz deepseek_*.json` |
| Rotate API key | Monthly | Update in DeepSeek console |
| Security updates | As needed | `apt update && apt upgrade` |
| Capacity review | Monthly | Check CPU/memory/disk usage |

---

## 🆘 Troubleshooting

### API Not Responding

```bash
# Check service status
systemctl status deepseek

# Restart service
systemctl restart deepseek

# Check logs
journalctl -u deepseek -n 100 -f
```

### High Memory Usage

```bash
# Check process memory
ps aux | grep python

# Limit memory in service file
MemoryLimit=512M
MemoryMax=1G
```

### API Key Expired

```bash
# Create new key in DeepSeek console
# Update environment variable
export DEEPSEEK_API_KEY="sk-new-key"

# Restart service
systemctl restart deepseek
```

---

## 📞 Support

- **DeepSeek Docs:** https://docs.deepseek.com
- **Status Page:** Check API status at platform.deepseek.com
- **Contact:** support@deepseek.com

---

## Deployment Summary

**Recommended Stack:**
- Linux server (VPS, ~$5-10/month)
- Docker for containerization
- Systemd for service management
- Cost monitoring with alerts
- Backup strategy in place
- SSL/TLS for security

**Total Cost Estimate:**
- VPS: $5-15/month
- DeepSeek API: $20-25/month
- **Total: $25-40/month**

**This setup handles 700+ requests/day reliably! 🚀**

---

**Last Updated:** July 2024
