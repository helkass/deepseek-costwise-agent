"""
DeepSeek CostWise Agent - Usage Examples & Scenarios
Shows how to use the client for common tasks
"""

import os
from src.client import DeepSeekV4Client

# ═══════════════════════════════════════════════════════════════
# SETUP (Do this once)
# ═══════════════════════════════════════════════════════════════

# Set your API key
os.environ["DEEPSEEK_API_KEY"] = "sk-your-actual-key-here"

# Initialize client
client = DeepSeekV4Client()

# ═══════════════════════════════════════════════════════════════
# EXAMPLE 1: Simple Chat (with automatic prompt caching)
# ═══════════════════════════════════════════════════════════════

def example_simple_chat():
    """Basic chat example - prompts are automatically cached"""
    print("\n" + "="*60)
    print("EXAMPLE 1: Simple Chat")
    print("="*60)
    
    response = client.chat(
        user_message="Explain quantum computing in 100 words",
        max_tokens=200,
    )
    
    if response.success:
        print(f"\n✅ Response:\n{response.content}")
        print(f"\n📊 Stats:")
        print(f"  - Input tokens: {response.tokens.input_tokens}")
        print(f"  - Output tokens: {response.tokens.output_tokens}")
        print(f"  - Cached hit: {response.cached}")
        print(f"  - Cost: ${response.tokens.calculate_cost():.4f}")
        print(f"  - Latency: {response.latency_ms:.0f}ms")
    else:
        print(f"❌ Error: {response.error}")

# ═══════════════════════════════════════════════════════════════
# EXAMPLE 2: Code Review (using code_assistant system prompt)
# ═══════════════════════════════════════════════════════════════

def example_code_review():
    """Code review with specialized system prompt"""
    print("\n" + "="*60)
    print("EXAMPLE 2: Code Review")
    print("="*60)
    
    code_sample = """
def calculate_total(items):
    total = 0
    for item in items:
        total = total + item['price']
    return total
"""
    
    response = client.code_review(code_sample, language="python")
    
    if response.success:
        print(f"\n✅ Review:\n{response.content}")
        print(f"\n💰 Cost: ${response.tokens.calculate_cost():.4f}")
    else:
        print(f"❌ Error: {response.error}")

# ═══════════════════════════════════════════════════════════════
# EXAMPLE 3: Conversation with Context (without losing cache)
# ═══════════════════════════════════════════════════════════════

def example_conversation_with_cache():
    """
    Demonstrate prompt caching benefit:
    - First call: full cost (1K+ tokens cached)
    - Second+ calls: 90% cheaper on cached prefix
    """
    print("\n" + "="*60)
    print("EXAMPLE 3: Prompt Caching Demo (Cache Savings)")
    print("="*60)
    print("\nMaking 3 requests with same system prompt...")
    print("Watch the cost difference! 🚀\n")
    
    system_prompt = """You are an expert Python programmer.
You write clean, efficient, Pythonic code.
You follow PEP 8 guidelines.
You add helpful comments.
You consider edge cases.
You suggest optimizations."""
    
    questions = [
        "How do I read a JSON file in Python?",
        "How do I parse CSV files?",
        "How do I work with APIs in Python?",
    ]
    
    total_cost = 0
    
    for i, question in enumerate(questions, 1):
        print(f"\nRequest #{i}: {question}")
        
        response = client.chat(
            user_message=question,
            system_prompt=system_prompt,
            max_tokens=300,
            use_cache=True,  # Enable caching
        )
        
        if response.success:
            cost = response.tokens.calculate_cost()
            total_cost += cost
            
            cached_indicator = "🔵 CACHED HIT!" if response.cached else "⚪ Full cost"
            print(f"  {cached_indicator}")
            print(f"  Cost: ${cost:.4f}")
            print(f"  Latency: {response.latency_ms:.0f}ms")
        else:
            print(f"  ❌ Error: {response.error}")
    
    print(f"\n💰 Total cost for 3 requests: ${total_cost:.4f}")
    print("   (With caching, you'd pay ~10% of no-cache cost!)")

# ═══════════════════════════════════════════════════════════════
# EXAMPLE 4: High-Volume Request Loop (your 700/day scenario)
# ═══════════════════════════════════════════════════════════════

def example_high_volume_loop():
    """Simulate 700 requests/day pattern"""
    print("\n" + "="*60)
    print("EXAMPLE 4: High-Volume Loop (Simulating 700 req/day)")
    print("="*60)
    print("\nSimulating 10 requests (representative of 700/day pattern)...\n")
    
    # Simulate 10 requests (represents 700/day pattern)
    sample_requests = [
        ("Classify: Is this email spam?", "short"),
        ("Extract key info from this invoice", "short"),
        ("Summarize this article", "medium"),
        ("Generate a Python function for", "medium"),
        ("Explain the difference between", "medium"),
    ] * 2  # 10 requests total
    
    for i, (query, complexity) in enumerate(sample_requests, 1):
        response = client.chat(
            user_message=query,
            max_tokens=300 if complexity == "short" else 500,
        )
        
        if response.success:
            cost = response.tokens.calculate_cost()
            status = "✅" if response.success else "❌"
            cached = "📌" if response.cached else ""
            print(f"{status} Request {i:2d} | Cost: ${cost:7.4f} {cached}")
    
    # Show totals
    client.print_stats()

# ═══════════════════════════════════════════════════════════════
# EXAMPLE 5: Error Handling
# ═══════════════════════════════════════════════════════════════

def example_error_handling():
    """Show error handling"""
    print("\n" + "="*60)
    print("EXAMPLE 5: Error Handling")
    print("="*60)
    
    # Try with invalid API key (for demo)
    try:
        bad_client = DeepSeekV4Client(api_key="invalid-key")
        response = bad_client.chat("test")
        
        if not response.success:
            print(f"\n✅ Error caught gracefully:")
            print(f"   Error: {response.error}")
            print(f"   Status: {response.success}")
    except Exception as e:
        print(f"\n✅ Exception handled:")
        print(f"   {type(e).__name__}: {str(e)}")

# ═══════════════════════════════════════════════════════════════
# EXAMPLE 6: Batch Processing Pattern
# ═══════════════════════════════════════════════════════════════

def example_batch_pattern():
    """
    Pattern for batch processing (non-urgent work)
    This would use the Batch API for 50% cost savings
    """
    print("\n" + "="*60)
    print("EXAMPLE 6: Batch Processing Pattern")
    print("="*60)
    print("""
For 700 requests/day, you might batch ~30% (210 req) overnight:

Pattern:
  Morning:  Process 490 req with real-time API  (~$0.51/day)
  Evening:  Queue 210 req for batch processing  (~$0.25/day - 50% off)
  
Daily cost: ~$0.76/day (with optimizations)
Monthly: ~$22.80

Example batch queue:
  - Generate monthly reports
  - Analyze historical data
  - Process non-urgent classifications
  - Create content backfills

Implementation: Use OpenAI Batch API or Anthropic Message Batches
(DeepSeek doesn't have native batch API yet, but you can queue & submit yourself)
""")

# ═══════════════════════════════════════════════════════════════
# EXAMPLE 7: System Prompt Customization
# ═══════════════════════════════════════════════════════════════

def example_custom_system_prompt():
    """Use custom system prompts for specific tasks"""
    print("\n" + "="*60)
    print("EXAMPLE 7: Custom System Prompts")
    print("="*60)
    
    custom_prompt = """You are a customer support specialist.
- Be friendly and professional
- Solve problems efficiently
- Offer alternatives when needed
- Summarize next steps clearly"""
    
    customer_query = "I'm having trouble logging into my account"
    
    response = client.chat(
        user_message=customer_query,
        system_prompt=custom_prompt,
        max_tokens=300,
    )
    
    if response.success:
        print(f"\n✅ Support Response:\n{response.content}")
        print(f"\n💰 Cost: ${response.tokens.calculate_cost():.4f}")
    else:
        print(f"❌ Error: {response.error}")

# ═══════════════════════════════════════════════════════════════
# EXAMPLE 8: Production Monitoring Setup
# ═══════════════════════════════════════════════════════════════

def example_production_monitoring():
    """Show monitoring/alerting setup"""
    print("\n" + "="*60)
    print("EXAMPLE 8: Production Monitoring")
    print("="*60)
    
    # Make a few requests
    for i in range(5):
        client.chat(f"Question #{i+1}")
    
    # Get statistics
    stats = client.get_stats()
    
    print(f"\n📊 Current Usage:")
    for key, value in stats.items():
        print(f"  {key}: {value}")
    
    # Check for alerts
    total_cost = float(client.total_cost)
    if client.request_count > 0:
        monthly_projection = total_cost * (30 / (client.request_count / 700))  # Project for 700/day
        projection_str = f"${monthly_projection:.2f}/month"
    else:
        projection_str = "N/A (no requests yet)"
    
    print(f"\n💡 Monthly Projection (if 700 req/day):")
    print(f"   {projection_str}")
    
    if monthly_projection > 50:
        print(f"   ⚠️ WARNING: Exceeds $30-40 budget!")
    else:
        print(f"   ✅ Within budget")
    
    # Save stats to file
    client.save_stats()

# ═══════════════════════════════════════════════════════════════
# MAIN - Run All Examples
# ═══════════════════════════════════════════════════════════════

if __name__ == "__main__":
    print("""
╔═══════════════════════════════════════════════════════════════╗
║          DeepSeek CostWise Agent - Implementation Examples            ║
║                                                               ║
║  ⚠️  BEFORE RUNNING:                                          ║
║  1. Set your API key: os.environ["DEEPSEEK_API_KEY"] = "..."  ║
║  2. Ensure you have credits on DeepSeek (≥$5)                 ║
║  3. Top-up at: https://platform.deepseek.com/account/billing  ║
╚═══════════════════════════════════════════════════════════════╝
    """)
    
    try:
        # Run examples
        example_simple_chat()
        example_code_review()
        example_conversation_with_cache()
        example_high_volume_loop()
        example_error_handling()
        example_batch_pattern()
        example_custom_system_prompt()
        example_production_monitoring()
        
    except Exception as e:
        print(f"\n❌ Error running examples: {str(e)}")
        print("\nTroubleshooting:")
        print("1. Check your API key is set correctly")
        print("2. Ensure you have account credits")
        print("3. Check internet connection")
        print("4. Review error message above")
