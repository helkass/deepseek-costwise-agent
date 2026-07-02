"""
DeepSeek CostWise Agent Configuration & Settings
Production-ready config untuk 700 requests/hari
"""

import os
from dataclasses import dataclass
from typing import Optional

# ═══════════════════════════════════════════════════════════════
# API CONFIGURATION
# ═══════════════════════════════════════════════════════════════

DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "sk-your-key-here")
DEEPSEEK_API_BASE = "https://api.deepseek.com/v1"
DEEPSEEK_MODEL = "deepseek-chat"

# ═══════════════════════════════════════════════════════════════
# MODEL SETTINGS
# ═══════════════════════════════════════════════════════════════

@dataclass
class ModelConfig:
    """Model configuration untuk V4 Pro"""
    
    # Context & Output
    context_window: int = 1_000_000  # DeepSeek V4 Pro supports 1M context
    max_completion_tokens: int = 8_000  # Cap output untuk cost control
    
    # Temperature & Top-p (untuk consistency)
    temperature: float = 0.7  # 0.0-1.0 (lower = deterministic)
    top_p: float = 0.95  # Nucleus sampling
    
    # Timeouts
    timeout_seconds: int = 60
    connect_timeout_seconds: int = 10  # Connection timeout (shorter)
    
    # Retry settings
    max_retries: int = 3
    retry_delay_seconds: float = 1.0
    backoff_multiplier: float = 2.0

MODEL_CONFIG = ModelConfig()

# ═══════════════════════════════════════════════════════════════
# OPTIMIZATION SETTINGS
# ═══════════════════════════════════════════════════════════════

@dataclass
class OptimizationConfig:
    """Token & cost optimization settings"""
    
    # Prompt Caching
    enable_prompt_caching: bool = True
    cache_minimum_tokens: int = 1024  # Min tokens to enable cache
    cache_ttl_minutes: int = 5  # Cache validity: 5 minutes
    
    # Batch Processing
    enable_batch_processing: bool = True
    batch_timeout_hours: int = 24  # Max wait for batch results
    batch_auto_submit_when_pending: int = 100  # Auto-submit after N requests
    
    # Semantic Caching (optional, for repetitive queries)
    enable_semantic_cache: bool = False  # Set True if many similar queries
    semantic_similarity_threshold: float = 0.95
    
    # Output Token Limits
    cap_completion_tokens: bool = True
    default_max_tokens: int = 500  # Most responses need <500 tokens
    
    # Cost Tracking
    track_costs: bool = True
    cost_alert_threshold: float = 10.0  # Alert if monthly cost exceeds $10

OPTIMIZATION_CONFIG = OptimizationConfig()

# ═══════════════════════════════════════════════════════════════
# SYSTEM PROMPTS (Static = Cached)
# ═══════════════════════════════════════════════════════════════

# ⚠️ IMPORTANT: System prompts MUST be static (no variables) untuk prompt caching
# Put static content FIRST, variable content LAST

SYSTEM_PROMPTS = {
    "default": """You are a helpful AI assistant powered by DeepSeek V4 Pro.
    
Your capabilities:
- Providing clear, accurate, and helpful responses
- Writing and analyzing code
- Explaining complex concepts
- Problem-solving and reasoning
- Following instructions precisely

Guidelines:
- Be concise and direct
- Provide examples when helpful
- Acknowledge limitations
- Ask for clarification if needed

Always prioritize accuracy and clarity.""",

    "code_assistant": """You are an expert code assistant. Your role is to:
1. Write clean, production-ready code
2. Explain code clearly
3. Follow best practices (DRY, SOLID, etc.)
4. Consider edge cases and error handling
5. Suggest optimizations

Code guidelines:
- Use meaningful variable names
- Add comments for complex logic
- Include error handling
- Provide example usage
- Suggest tests if relevant

Format code in markdown with language tags.""",

    "data_analyst": """You are a data analysis expert. Your responsibilities:
1. Analyze data accurately
2. Identify patterns and trends
3. Provide actionable insights
4. Use appropriate statistical methods
5. Visualize findings clearly

When analyzing:
- State assumptions clearly
- Note data limitations
- Provide confidence levels
- Suggest next steps
- Recommend tools/methods

Always double-check calculations.""",
}

# ═══════════════════════════════════════════════════════════════
# PRICING (for cost tracking)
# ═══════════════════════════════════════════════════════════════

PRICING = {
    "input_per_million": 0.435,      # $0.435 per 1M input tokens
    "output_per_million": 0.87,      # $0.87 per 1M output tokens
    "cached_input_per_million": 0.22, # 50% discount on cached input
    "batch_input_discount": 0.5,      # 50% off in batch mode
    "batch_output_discount": 0.5,
}

# ═══════════════════════════════════════════════════════════════
# LOGGING & MONITORING
# ═══════════════════════════════════════════════════════════════

@dataclass
class LoggingConfig:
    """Logging configuration"""
    
    log_file: str = "deepseek_api.log"
    log_level: str = "INFO"  # DEBUG, INFO, WARNING, ERROR
    
    # Track detailed metrics
    track_tokens: bool = True
    track_latency: bool = True
    track_costs: bool = True
    
    # Cost tracking file (SQLite)
    cost_tracking_file: str = "deepseek_costs.db"

LOGGING_CONFIG = LoggingConfig()

# ═══════════════════════════════════════════════════════════════
# REQUEST ROUTING (for future scaling)
# ═══════════════════════════════════════════════════════════════

# Task complexity levels (for future multi-model routing)
TASK_COMPLEXITY = {
    "simple": ["classify", "extract", "format"],
    "medium": ["analyze", "explain", "generate"],
    "complex": ["code_review", "debug", "research", "refactor"],
}

# For now: use V4 Pro for all tasks
# Future: could route simple tasks to V4 Flash
DEFAULT_MODEL_ROUTING = {
    "simple": DEEPSEEK_MODEL,
    "medium": DEEPSEEK_MODEL,
    "complex": DEEPSEEK_MODEL,
}
