"""
DeepSeek CostWise Agent Client - Production Implementation
Includes: Prompt caching, cost tracking, batch processing, error handling
"""

import json
import sqlite3
import time
import logging
from datetime import datetime
from typing import Optional, Dict, List, Any
from dataclasses import dataclass, asdict
import requests
from pathlib import Path

from .config import (
    DEEPSEEK_API_KEY, DEEPSEEK_API_BASE, DEEPSEEK_MODEL,
    MODEL_CONFIG, OPTIMIZATION_CONFIG, PRICING, LOGGING_CONFIG, SYSTEM_PROMPTS
)

# ═══════════════════════════════════════════════════════════════
# LOGGING SETUP (lazy, configurable)
# ═══════════════════════════════════════════════════════════════

_logging_configured = False

def setup_logging(level: Optional[str] = None, log_file: Optional[str] = None):
    """Configure logging for the application. Call once at startup."""
    global _logging_configured
    if _logging_configured:
        return
    level = level or LOGGING_CONFIG.log_level
    log_file = log_file or LOGGING_CONFIG.log_file
    logging.basicConfig(
        level=getattr(logging, level),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file),
            logging.StreamHandler()
        ]
    )
    _logging_configured = True

logger = logging.getLogger(__name__)
logger.addHandler(logging.NullHandler())

# ═══════════════════════════════════════════════════════════════
# DATA CLASSES
# ═══════════════════════════════════════════════════════════════

@dataclass
class TokenUsage:
    """Track token usage and costs"""
    input_tokens: int
    output_tokens: int
    cached_input_tokens: int = 0
    is_cached_hit: bool = False
    
    def calculate_cost(self) -> float:
        """Calculate cost based on token usage"""
        uncached = max(0, self.input_tokens - self.cached_input_tokens)
        input_cost = (uncached * PRICING["input_per_million"]) / 1_000_000
        cached_cost = (self.cached_input_tokens * PRICING["cached_input_per_million"]) / 1_000_000
        output_cost = (self.output_tokens * PRICING["output_per_million"]) / 1_000_000
        return input_cost + cached_cost + output_cost

@dataclass
class ApiResponse:
    """Structured API response"""
    success: bool
    content: Optional[str] = None
    error: Optional[str] = None
    tokens: Optional[TokenUsage] = None
    latency_ms: float = 0.0
    cached: bool = False
    tool_calls: Optional[List[Dict]] = None
    
    def to_dict(self) -> Dict:
        """Convert to dictionary"""
        return {
            "success": self.success,
            "content": self.content,
            "error": self.error,
            "tokens": asdict(self.tokens) if self.tokens else None,
            "latency_ms": self.latency_ms,
            "cached": self.cached,
        }

# ═══════════════════════════════════════════════════════════════
# DEEPSEEK CLIENT
# ═══════════════════════════════════════════════════════════════

class DeepSeekV4Client:
    """
    Production-ready DeepSeek CostWise Agent client with:
    - Prompt caching (90% cost reduction on cached prefixes)
    - Cost tracking
    - Error handling & retries
    - Rate limiting
    - Batch processing support
    """
    
    def __init__(self, api_key: Optional[str] = None):
        """Initialize DeepSeek client"""
        self.api_key = api_key or DEEPSEEK_API_KEY
        self.api_base = DEEPSEEK_API_BASE
        self.model = DEEPSEEK_MODEL
        
        # Cost tracking
        self.total_cost = 0.0
        self.request_count = 0
        self.cache_hits = 0
        
        # Validate API key
        if not self.api_key or self.api_key == "sk-your-key-here":
            raise ValueError("❌ DEEPSEEK_API_KEY not set. Please set environment variable or pass api_key param")
        
        # Connection pooling with requests.Session()
        self.session = requests.Session()
        self.session.headers.update({
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        })
        
        # Configure connection pool defaults
        adapter = requests.adapters.HTTPAdapter(
            pool_connections=10,   # Connections to cache per host
            pool_maxsize=20,       # Max connections in pool
            pool_block=False,      # Don't block when pool is full
        )
        self.session.mount("https://", adapter)
        self.session.mount("http://", adapter)
        
        # SQLite database for metrics
        self.db_path = Path(LOGGING_CONFIG.cost_tracking_file).with_suffix(".db")
        self._init_db()
        self._migrate_legacy_json()
        
        logger.info("✅ DeepSeek CostWise Agent client initialized")
    
    def _init_db(self):
        """Initialize SQLite database and create table if needed"""
        self.db_conn = sqlite3.connect(str(self.db_path))
        self.db_conn.row_factory = sqlite3.Row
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
    
    def _migrate_legacy_json(self):
        """Migrate existing JSON cost data to SQLite"""
        legacy_path = Path("deepseek_costs.json")
        if not legacy_path.exists():
            return
        
        # Check if DB already has data
        count = self.db_conn.execute("SELECT COUNT(*) FROM usage_logs").fetchone()[0]
        if count > 0:
            return  # Already migrated
        
        try:
            with open(legacy_path, 'r', encoding='utf-8', errors='replace') as f:
                data = json.load(f)
            
            for entry in data:
                timestamp = entry.get("timestamp", datetime.now().isoformat())
                stats = entry.get("stats", {})
                tokens = entry.get("tokens", {})
                
                # Extract cost from string like "$12.34"
                cost_str = stats.get("total_cost", "$0")
                cost = float(cost_str.replace("$", ""))
                
                self.db_conn.execute(
                    """INSERT INTO usage_logs 
                       (timestamp, input_tokens, output_tokens, cached_input_tokens, is_cached_hit, cost)
                       VALUES (?, ?, ?, ?, ?, ?)""",
                    (
                        timestamp,
                        tokens.get("input_tokens", 0),
                        tokens.get("output_tokens", 0),
                        tokens.get("cached_input_tokens", 0),
                        1 if tokens.get("is_cached_hit", False) else 0,
                        cost,
                    )
                )
            
            self.db_conn.commit()
            logger.info(f"✅ Migrated {len(data)} legacy entries to SQLite")
        except (json.JSONDecodeError, KeyError) as e:
            logger.warning(f"⚠️ Could not migrate legacy JSON: {e}")
    
    # ═══════════════════════════════════════════════════════════════
    # CORE CHAT METHOD (with prompt caching)
    # ═══════════════════════════════════════════════════════════════
    
    def chat(
        self,
        user_message: str,
        system_prompt: Optional[str] = None,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        use_cache: bool = True,
    ) -> ApiResponse:
        """
        Send message to DeepSeek CostWise Agent with automatic prompt caching
        
        Args:
            user_message: User's query (variable - goes at end for caching)
            system_prompt: System instructions (static - goes at start for caching)
            max_tokens: Max output tokens (default: from config)
            temperature: Sampling temperature (default: from config)
            use_cache: Enable prompt caching (default: True)
        
        Returns:
            ApiResponse with content, tokens, cost, latency
        """
        
        start_time = time.time()
        
        # Use default system prompt if not provided
        if system_prompt is None:
            system_prompt = SYSTEM_PROMPTS["default"]
        
        # Set defaults from config
        max_tokens = max_tokens or MODEL_CONFIG.max_completion_tokens
        temperature = temperature if temperature is not None else MODEL_CONFIG.temperature
        
        # Build messages
        # ⚠️ IMPORTANT: Static content FIRST (system), variable content LAST (user)
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message}
        ]
        
        # Enable prompt caching if configured - add cache_control to system message (static content)
        # ⚠️ Cache is automatic for prompts > 1024 tokens
        if OPTIMIZATION_CONFIG.enable_prompt_caching and use_cache:
            messages[0]["cache_control"] = {"type": "ephemeral"}
        
        # Prepare payload
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        
        # Make API call with retry logic
        response = self._make_request(payload)
        
        # Calculate metrics
        latency_ms = (time.time() - start_time) * 1000
        
        if response["success"]:
            # Extract response
            content = response["content"]
            tokens = response["tokens"]
            
            # Track cost
            cost = tokens.calculate_cost()
            self.total_cost += cost
            self.request_count += 1
            
            # Save to SQLite
            self.save_stats(tokens_usage=tokens, latency_ms=latency_ms)
            
            if response.get("cached"):
                self.cache_hits += 1
            
            logger.info(
                f"✅ Request #{self.request_count} | "
                f"Tokens: {tokens.input_tokens}→{tokens.output_tokens} | "
                f"Cost: ${cost:.4f} | "
                f"Cached: {response.get('cached')} | "
                f"Latency: {latency_ms:.0f}ms"
            )
            
            return ApiResponse(
                success=True,
                content=content,
                tokens=tokens,
                latency_ms=latency_ms,
                cached=response.get("cached", False),
            )
        else:
            logger.error(f"❌ Request failed: {response['error']}")
            return ApiResponse(
                success=False,
                error=response["error"],
                latency_ms=latency_ms,
            )
    
    # ═══════════════════════════════════════════════════════════════
    # CHAT WITH TOOL CALLING (for Agent mode)
    # ═══════════════════════════════════════════════════════════════

    def chat_with_tools(
        self,
        messages: List[Dict],
        tools: Optional[List[Dict]] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> ApiResponse:
        """
        Send chat messages with optional tool definitions (function calling).
        Returns ApiResponse that may contain tool_calls.
        """
        start_time = time.time()

        temperature = temperature if temperature is not None else MODEL_CONFIG.temperature
        max_tokens = max_tokens or MODEL_CONFIG.max_completion_tokens

        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }

        if tools:
            payload["tools"] = tools

        response = self._make_request(payload, parse_tool_calls=True)
        latency_ms = (time.time() - start_time) * 1000

        if response["success"]:
            content = response["content"]
            tokens = response["tokens"]
            tool_calls = response.get("tool_calls")

            cost = tokens.calculate_cost()
            self.total_cost += cost
            self.request_count += 1

            logger.info(
                f"✅ Tool chat #{self.request_count} | "
                f"Tokens: {tokens.input_tokens}→{tokens.output_tokens} | "
                f"Cost: ${cost:.4f} | "
                f"Tool calls: {len(tool_calls) if tool_calls else 0}"
            )

            return ApiResponse(
                success=True,
                content=content,
                tokens=tokens,
                latency_ms=latency_ms,
                tool_calls=tool_calls,
            )
        else:
            logger.error(f"❌ Tool chat failed: {response['error']}")
            return ApiResponse(
                success=False,
                error=response["error"],
                latency_ms=latency_ms,
            )

    # ═══════════════════════════════════════════════════════════════
    # INTERNAL API METHOD
    # ═══════════════════════════════════════════════════════════════
    
    def _make_request(self, payload: Dict, parse_tool_calls: bool = False) -> Dict:
        """
        Make API request with retry logic
        """
        url = f"{self.api_base}/chat/completions"
        
        for attempt in range(MODEL_CONFIG.max_retries):
            try:
                response = self.session.post(
                    url,
                    json=payload,
                    timeout=(
                        MODEL_CONFIG.connect_timeout_seconds,
                        MODEL_CONFIG.timeout_seconds,
                    ),
                )
                
                response.raise_for_status()
                data = response.json()
                
                # Check for API errors
                if "error" in data:
                    error_msg = data["error"].get("message", "Unknown error")
                    logger.error(f"API Error: {error_msg}")
                    return {"success": False, "error": error_msg}
                
                # Extract response
                choice = data["choices"][0]
                message = choice.get("message", {})
                content = message.get("content")
                usage = data["usage"]
                
                # Check for tool calls
                tool_calls = None
                if parse_tool_calls and "tool_calls" in message:
                    tool_calls = message["tool_calls"]
                
                # Check if response was cached
                cache_hit_tokens = usage.get("prompt_cache_hit_tokens", 0) or usage.get("cache_read_input_tokens", 0)
                cached = cache_hit_tokens > 0
                
                tokens = TokenUsage(
                    input_tokens=usage.get("prompt_tokens", 0),
                    output_tokens=usage.get("completion_tokens", 0),
                    cached_input_tokens=cache_hit_tokens,
                    is_cached_hit=cached,
                )
                
                return {
                    "success": True,
                    "content": content,
                    "tokens": tokens,
                    "cached": cached,
                    "tool_calls": tool_calls,
                }
            
            except requests.exceptions.Timeout:
                logger.warning(f"⏱️ Timeout on attempt {attempt + 1}/{MODEL_CONFIG.max_retries}")
            except requests.exceptions.ConnectionError as e:
                logger.warning(f"🌐 Connection error on attempt {attempt + 1}/{MODEL_CONFIG.max_retries}: {e}")
            except requests.exceptions.HTTPError as e:
                status = e.response.status_code if e.response else "unknown"
                
                # Check for rate limit
                if status == 429:
                    wait_time = MODEL_CONFIG.retry_delay_seconds * (MODEL_CONFIG.backoff_multiplier ** attempt)
                    logger.warning(f"⏸️ Rate limited. Waiting {wait_time}s...")
                    time.sleep(wait_time)
                    continue
                
                # Check for other errors
                error_msg = str(e)
                if e.response:
                    try:
                        error_data = e.response.json()
                        error_msg = error_data.get("error", {}).get("message", error_msg)
                    except:
                        pass
                
                logger.error(f"HTTP Error {status}: {error_msg}")
                
                if attempt == MODEL_CONFIG.max_retries - 1:
                    return {"success": False, "error": f"HTTP {status}: {error_msg}"}
            
            except Exception as e:
                logger.error(f"❌ Unexpected error: {str(e)}")
                return {"success": False, "error": str(e)}
            
            # Exponential backoff before retry
            if attempt < MODEL_CONFIG.max_retries - 1:
                wait_time = MODEL_CONFIG.retry_delay_seconds * (MODEL_CONFIG.backoff_multiplier ** attempt)
                time.sleep(wait_time)
        
        return {"success": False, "error": "Max retries exceeded"}
    
    # ═══════════════════════════════════════════════════════════════
    # CONVENIENCE METHODS
    # ═══════════════════════════════════════════════════════════════
    
    def code_review(self, code: str, language: str = "python") -> ApiResponse:
        """Quick code review"""
        system = SYSTEM_PROMPTS["code_assistant"]
        user_msg = f"""Review this {language} code for quality, performance, and best practices:

```{language}
{code}
```

Provide specific suggestions for improvement."""
        
        return self.chat(user_msg, system_prompt=system, max_tokens=1000)
    
    def analyze_data(self, data_description: str, data_sample: str) -> ApiResponse:
        """Quick data analysis"""
        system = SYSTEM_PROMPTS["data_analyst"]
        user_msg = f"""Analyze this data:

{data_description}

Data sample:
{data_sample}

Provide insights and patterns."""
        
        return self.chat(user_msg, system_prompt=system, max_tokens=800)
    
    # ═══════════════════════════════════════════════════════════════
    # METRICS & COST TRACKING
    # ═══════════════════════════════════════════════════════════════
    
    def get_stats(self) -> Dict:
        """Get usage statistics"""
        cache_hit_rate = (self.cache_hits / self.request_count * 100) if self.request_count > 0 else 0
        
        return {
            "total_requests": self.request_count,
            "total_cost": f"${self.total_cost:.2f}",
            "cache_hits": self.cache_hits,
            "cache_hit_rate": f"{cache_hit_rate:.1f}%",
            "avg_cost_per_request": f"${self.total_cost / self.request_count:.4f}" if self.request_count > 0 else "$0",
        }
    
    def save_stats(self, tokens_usage: Optional[TokenUsage] = None, latency_ms: float = 0.0):
        """Save usage stats to SQLite database"""
        now = datetime.now().isoformat()
        cost = tokens_usage.calculate_cost() if tokens_usage else 0.0
        
        self.db_conn.execute(
            """INSERT INTO usage_logs 
               (timestamp, input_tokens, output_tokens, cached_input_tokens, is_cached_hit, cost, latency_ms)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                now,
                tokens_usage.input_tokens if tokens_usage else 0,
                tokens_usage.output_tokens if tokens_usage else 0,
                tokens_usage.cached_input_tokens if tokens_usage else 0,
                1 if tokens_usage and tokens_usage.is_cached_hit else 0,
                cost,
                latency_ms,
            )
        )
        self.db_conn.commit()
        logger.info(f"💾 Usage logged to {self.db_path}")
    
    def print_stats(self):
        """Print formatted statistics"""
        stats = self.get_stats()
        print("\n" + "="*50)
        print("📊 DeepSeek CostWise Agent Usage Statistics")
        print("="*50)
        for key, value in stats.items():
            print(f"  {key:<25}: {value}")
        print("="*50 + "\n")
