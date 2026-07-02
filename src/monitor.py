#!/usr/bin/env python
"""
DeepSeek CostWise Agent - Cost Monitoring & Alerting
Tracks daily/monthly spending and sends alerts if thresholds exceeded
"""

import json
import sqlite3
import os
from datetime import datetime, timedelta
from pathlib import Path
from dataclasses import dataclass
from typing import Dict, List, Optional

# ═══════════════════════════════════════════════════════════════
# CONFIGURATION
# ═══════════════════════════════════════════════════════════════

DAILY_ALERT_THRESHOLD = float(os.getenv("DAILY_COST_ALERT", "1.0"))
MONTHLY_ALERT_THRESHOLD = float(os.getenv("MONTHLY_COST_ALERT", "30.0"))
COST_DB = "deepseek_costs.db"
ALERT_FILE = "deepseek_alerts.json"

# ═══════════════════════════════════════════════════════════════
# DATA STRUCTURES
# ═══════════════════════════════════════════════════════════════

@dataclass
class DailyMetrics:
    """Daily usage metrics"""
    date: str
    requests: int
    total_cost: float
    cached_hits: int
    avg_latency_ms: float
    
    def to_dict(self) -> Dict:
        return {
            "date": self.date,
            "requests": self.requests,
            "total_cost": self.total_cost,
            "cached_hits": self.cached_hits,
            "avg_latency_ms": self.avg_latency_ms,
        }

@dataclass
class Alert:
    """Cost alert"""
    timestamp: str
    alert_type: str  # "daily" or "monthly"
    threshold: float
    actual_cost: float
    message: str
    severity: str  # "warning" or "critical"

# ═══════════════════════════════════════════════════════════════
# COST TRACKER
# ═══════════════════════════════════════════════════════════════

class CostTracker:
    """Track costs and generate alerts using SQLite"""
    
    def __init__(self, db_path: str = COST_DB):
        self.db_path = db_path
        self.alert_file = ALERT_FILE
        self.db_conn = sqlite3.connect(db_path)
        self.db_conn.row_factory = sqlite3.Row
        self._init_db()
        self.alerts = self._load_alerts()
    
    def _init_db(self):
        """Initialize SQLite database"""
        self.db_conn.execute("""
            CREATE TABLE IF NOT EXISTS usage_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                input_tokens INTEGER DEFAULT 0,
                output_tokens INTEGER DEFAULT 0,
                cached_input_tokens INTEGER DEFAULT 0,
                is_cached_hit INTEGER DEFAULT 0,
                cost REAL DEFAULT 0.0,
                latency_ms REAL DEFAULT 0.0
            )
        """)
        self.db_conn.commit()
    
    def _load_alerts(self) -> List[Dict]:
        """Load alerts from file"""
        if Path(self.alert_file).exists():
            with open(self.alert_file, 'r') as f:
                return json.load(f)
        return []
    
    def _save_alerts(self):
        """Save alerts"""
        with open(self.alert_file, 'w') as f:
            json.dump(self.alerts, f, indent=2)
    
    def get_daily_cost(self, date: Optional[str] = None) -> float:
        """Get total cost for a specific day using SQL aggregation"""
        if date is None:
            date = datetime.now().strftime("%Y-%m-%d")
        
        row = self.db_conn.execute(
            "SELECT COALESCE(SUM(cost), 0) as total FROM usage_logs WHERE timestamp >= ? AND timestamp < ?",
            (f"{date}T00:00:00", f"{date}T23:59:59")
        ).fetchone()
        return row["total"]
    
    def get_monthly_cost(self, year_month: Optional[str] = None) -> float:
        """Get total cost for a specific month using SQL aggregation"""
        if year_month is None:
            year_month = datetime.now().strftime("%Y-%m")
        
        row = self.db_conn.execute(
            "SELECT COALESCE(SUM(cost), 0) as total FROM usage_logs WHERE timestamp LIKE ?",
            (f"{year_month}%",)
        ).fetchone()
        return row["total"]
    
    def get_daily_requests(self, date: Optional[str] = None) -> int:
        """Count requests for a specific day"""
        if date is None:
            date = datetime.now().strftime("%Y-%m-%d")
        
        row = self.db_conn.execute(
            "SELECT COUNT(*) as count FROM usage_logs WHERE timestamp >= ? AND timestamp < ?",
            (f"{date}T00:00:00", f"{date}T23:59:59")
        ).fetchone()
        return row["count"]
    
    def get_monthly_requests(self, year_month: Optional[str] = None) -> int:
        """Count requests for a specific month"""
        if year_month is None:
            year_month = datetime.now().strftime("%Y-%m")
        
        row = self.db_conn.execute(
            "SELECT COUNT(*) as count FROM usage_logs WHERE timestamp LIKE ?",
            (f"{year_month}%",)
        ).fetchone()
        return row["count"]
    
    def check_daily_threshold(self) -> Optional[Alert]:
        """Check if daily cost exceeds threshold"""
        today = datetime.now().strftime("%Y-%m-%d")
        daily_cost = self.get_daily_cost(today)
        
        if daily_cost > DAILY_ALERT_THRESHOLD:
            severity = "critical" if daily_cost > DAILY_ALERT_THRESHOLD * 2 else "warning"
            alert = Alert(
                timestamp=datetime.now().isoformat(),
                alert_type="daily",
                threshold=DAILY_ALERT_THRESHOLD,
                actual_cost=daily_cost,
                message=f"Daily cost ${daily_cost:.2f} exceeds threshold ${DAILY_ALERT_THRESHOLD:.2f}",
                severity=severity,
            )
            return alert
        
        return None
    
    def check_monthly_threshold(self) -> Optional[Alert]:
        """Check if monthly cost exceeds threshold"""
        year_month = datetime.now().strftime("%Y-%m")
        monthly_cost = self.get_monthly_cost(year_month)
        
        if monthly_cost > MONTHLY_ALERT_THRESHOLD:
            severity = "critical" if monthly_cost > MONTHLY_ALERT_THRESHOLD * 2 else "warning"
            alert = Alert(
                timestamp=datetime.now().isoformat(),
                alert_type="monthly",
                threshold=MONTHLY_ALERT_THRESHOLD,
                actual_cost=monthly_cost,
                message=f"Monthly cost ${monthly_cost:.2f} exceeds threshold ${MONTHLY_ALERT_THRESHOLD:.2f}",
                severity=severity,
            )
            return alert
        
        return None
    
    def log_alert(self, alert: Alert):
        """Log an alert"""
        self.alerts.append({
            "timestamp": alert.timestamp,
            "type": alert.alert_type,
            "severity": alert.severity,
            "threshold": alert.threshold,
            "actual_cost": alert.actual_cost,
            "message": alert.message,
        })
        self._save_alerts()
    
    def get_statistics(self) -> Dict:
        """Get comprehensive statistics using SQL aggregation"""
        today = datetime.now().strftime("%Y-%m-%d")
        this_month = datetime.now().strftime("%Y-%m")
        
        daily_cost = self.get_daily_cost(today)
        monthly_cost = self.get_monthly_cost(this_month)
        daily_requests = self.get_daily_requests(today)
        monthly_requests = self.get_monthly_requests(this_month)
        
        # Projection
        if daily_requests > 0:
            daily_projection = daily_cost * (700 / daily_requests) if daily_requests < 700 else daily_cost
        else:
            daily_projection = 0
        
        monthly_projection = monthly_cost * (30 / (monthly_requests / 700)) if monthly_requests > 0 else 0
        
        return {
            "today": {
                "date": today,
                "requests": daily_requests,
                "cost": f"${daily_cost:.2f}",
                "threshold": f"${DAILY_ALERT_THRESHOLD:.2f}",
                "status": "🔴 OVER" if daily_cost > DAILY_ALERT_THRESHOLD else "🟢 OK",
            },
            "this_month": {
                "month": this_month,
                "requests": monthly_requests,
                "cost": f"${monthly_cost:.2f}",
                "threshold": f"${MONTHLY_ALERT_THRESHOLD:.2f}",
                "status": "🔴 OVER" if monthly_cost > MONTHLY_ALERT_THRESHOLD else "🟢 OK",
            },
            "projections": {
                "daily_at_700req": f"${daily_projection:.2f}",
                "monthly_at_700req": f"${monthly_projection:.2f}",
                "monthly_budget": f"${MONTHLY_ALERT_THRESHOLD:.2f}",
            },
            "budget_remaining": f"${max(0, MONTHLY_ALERT_THRESHOLD - monthly_cost):.2f}",
        }
    
    def print_report(self):
        """Print formatted cost report"""
        stats = self.get_statistics()
        
        print("\n" + "="*70)
        print("💰 DeepSeek CostWise Agent - Cost Monitoring Report")
        print("="*70)
        
        # Today
        today = stats["today"]
        print(f"\n📅 Today ({today['date']})")
        print(f"   Requests:  {today['requests']}")
        print(f"   Cost:      {today['cost']}/{today['threshold']} {today['status']}")
        
        # This Month
        month = stats["this_month"]
        print(f"\n📊 This Month ({month['month']})")
        print(f"   Requests:  {month['requests']}")
        print(f"   Cost:      {month['cost']}/{month['threshold']} {month['status']}")
        
        # Projections
        proj = stats["projections"]
        print(f"\n📈 Projections (if 700 req/day)")
        print(f"   Daily:     {proj['daily_at_700req']}")
        print(f"   Monthly:   {proj['monthly_at_700req']}")
        print(f"   Budget:    {proj['monthly_budget']}")
        
        # Budget remaining
        print(f"\n💳 Budget Remaining: {stats['budget_remaining']}/month")
        
        print("="*70 + "\n")

# ═══════════════════════════════════════════════════════════════
# NOTIFICATION SYSTEM (Extensible)
# ═══════════════════════════════════════════════════════════════

class NotificationSystem:
    """Send alerts via different channels"""
    
    @staticmethod
    def console_alert(alert: Alert):
        """Print alert to console"""
        emoji = "🔴" if alert.severity == "critical" else "⚠️"
        print(f"\n{emoji} ALERT: {alert.message}")
        print(f"   Type: {alert.alert_type.upper()}")
        print(f"   Severity: {alert.severity.upper()}")
        print(f"   Threshold: ${alert.threshold:.2f}")
        print(f"   Actual: ${alert.actual_cost:.2f}\n")
    
    @staticmethod
    def email_alert(alert: Alert, recipient: str):
        """Send alert via email (requires SMTP config)"""
        import smtplib
        from email.mime.text import MIMEText
        from email.mime.multipart import MIMEMultipart
        
        smtp_server = os.getenv("SMTP_SERVER")
        smtp_port = int(os.getenv("SMTP_PORT", "587"))
        smtp_user = os.getenv("SMTP_USERNAME")
        smtp_pass = os.getenv("SMTP_PASSWORD")
        
        if not all([smtp_server, smtp_user, smtp_pass]):
            print("⚠️ SMTP config not set. Email alert skipped.")
            return
        
        try:
            # Create message
            msg = MIMEMultipart()
            msg["From"] = smtp_user
            msg["To"] = recipient
            msg["Subject"] = f"🔴 DeepSeek Cost Alert - {alert.alert_type.upper()}"
            
            body = f"""
DeepSeek CostWise Agent - Cost Alert

Alert Type: {alert.alert_type.upper()}
Severity: {alert.severity.upper()}
Timestamp: {alert.timestamp}

Message: {alert.message}
Threshold: ${alert.threshold:.2f}
Actual Cost: ${alert.actual_cost:.2f}

Action: Review your API usage and consider optimizing queries.

---
This is an automated alert from your DeepSeek monitoring system.
            """
            
            msg.attach(MIMEText(body, "plain"))
            
            # Send
            with smtplib.SMTP(smtp_server, smtp_port) as server:
                server.starttls()
                server.login(smtp_user, smtp_pass)
                server.send_message(msg)
            
            print(f"✅ Email alert sent to {recipient}")
        
        except Exception as e:
            print(f"❌ Email alert failed: {str(e)}")
    
    @staticmethod
    def slack_alert(alert: Alert, webhook_url: str):
        """Send alert via Slack webhook"""
        import requests
        
        color = "danger" if alert.severity == "critical" else "warning"
        
        payload = {
            "attachments": [
                {
                    "color": color,
                    "title": f"🔴 DeepSeek Cost Alert - {alert.alert_type.upper()}",
                    "text": alert.message,
                    "fields": [
                        {
                            "title": "Type",
                            "value": alert.alert_type.upper(),
                            "short": True,
                        },
                        {
                            "title": "Severity",
                            "value": alert.severity.upper(),
                            "short": True,
                        },
                        {
                            "title": "Threshold",
                            "value": f"${alert.threshold:.2f}",
                            "short": True,
                        },
                        {
                            "title": "Actual Cost",
                            "value": f"${alert.actual_cost:.2f}",
                            "short": True,
                        },
                    ],
                    "ts": int(datetime.now().timestamp()),
                }
            ]
        }
        
        try:
            response = requests.post(webhook_url, json=payload)
            if response.status_code == 200:
                print("✅ Slack alert sent")
            else:
                print(f"❌ Slack alert failed: {response.status_code}")
        except Exception as e:
            print(f"❌ Slack alert error: {str(e)}")

# ═══════════════════════════════════════════════════════════════
# MAIN MONITORING FUNCTION
# ═══════════════════════════════════════════════════════════════

def monitor():
    """Run cost monitoring"""
    tracker = CostTracker()
    notifier = NotificationSystem()
    
    # Check thresholds
    daily_alert = tracker.check_daily_threshold()
    monthly_alert = tracker.check_monthly_threshold()
    
    # Log alerts
    if daily_alert:
        tracker.log_alert(daily_alert)
        notifier.console_alert(daily_alert)
        
        # Send notifications
        alert_email = os.getenv("ALERT_EMAIL")
        if alert_email:
            notifier.email_alert(daily_alert, alert_email)
    
    if monthly_alert:
        tracker.log_alert(monthly_alert)
        notifier.console_alert(monthly_alert)
        
        # Send notifications
        alert_email = os.getenv("ALERT_EMAIL")
        if alert_email:
            notifier.email_alert(monthly_alert, alert_email)
    
    # Print report
    tracker.print_report()

# ═══════════════════════════════════════════════════════════════
# CLI INTERFACE
# ═══════════════════════════════════════════════════════════════

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        if sys.argv[1] == "--report":
            tracker = CostTracker()
            tracker.print_report()
        elif sys.argv[1] == "--monitor":
            monitor()
        elif sys.argv[1] == "--help":
            print("""
DeepSeek Cost Monitor

Usage: python -m src.monitor [command]

Commands:
  (none)     - Print cost report
  --report   - Print detailed cost report
  --monitor  - Check thresholds and send alerts
  --help     - Show this help

Environment variables:
  DAILY_COST_ALERT=1.0         (daily threshold in USD)
  MONTHLY_COST_ALERT=30.0      (monthly threshold in USD)
  ALERT_EMAIL=...              (email for notifications)
  SLACK_WEBHOOK=...            (Slack webhook URL)

Examples:
  python -m src.monitor --report    # View current costs
  python -m src.monitor --monitor   # Check and alert
            """)
    else:
        tracker = CostTracker()
        tracker.print_report()
