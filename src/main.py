#!/usr/bin/env python
"""
DeepSeek CostWise Agent - Ready-to-Use Integration
Minimal example to get started in 5 minutes
"""

import os
import sys
from typing import Optional
from .client import DeepSeekV4Client, setup_logging

# Load environment variables from .env (optional dep)
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# Configure logging
setup_logging()

def main():
    """Main entry point"""
    
    # ═══════════════════════════════════════════════════════════════
    # 1. INITIALIZE CLIENT
    # ═══════════════════════════════════════════════════════════════
    
    try:
        client = DeepSeekV4Client()
        print("✅ DeepSeek CostWise Agent client initialized\n")
    except ValueError as e:
        print(f"❌ {str(e)}")
        print("\nFix: Set DEEPSEEK_API_KEY environment variable")
        sys.exit(1)
    
    # ═══════════════════════════════════════════════════════════════
    # 2. INTERACTIVE CHAT MODE
    # ═══════════════════════════════════════════════════════════════
    
    print("="*60)
    print("DeepSeek CostWise Agent - Interactive Chat")
    print("="*60)
    print("\nType 'exit' or 'quit' to exit")
    print("Type 'stats' to see usage statistics")
    print("Type 'cost' to see cost projection")
    print("-"*60 + "\n")
    
    while True:
        try:
            # Get user input
            user_input = input("You: ").strip()
            
            if not user_input:
                continue
            
            # Handle special commands
            if user_input.lower() in ["exit", "quit"]:
                print("\nGoodbye! 👋")
                break
            
            if user_input.lower() == "stats":
                client.print_stats()
                continue
            
            if user_input.lower() == "cost":
                stats = client.get_stats()
                total_cost = float(client.total_cost)
                if client.request_count > 0:
                    monthly_projection = total_cost * (30 / (client.request_count / 700))
                    projection_str = f"${monthly_projection:.2f}"
                else:
                    projection_str = "N/A (no requests yet)"
                print(f"\n💰 Cost Analysis:")
                print(f"   Total spent: {stats['total_cost']}")
                print(f"   Requests made: {stats['total_requests']}")
                print(f"   Avg per request: {stats['avg_cost_per_request']}")
                print(f"   Cache hit rate: {stats['cache_hit_rate']}")
                print(f"   📊 Monthly projection (if 700 req/day): {projection_str}\n")
                continue
            
            # Send to DeepSeek
            print("\n🤖 DeepSeek: ", end="", flush=True)
            
            response = client.chat(
                user_message=user_input,
                max_tokens=1000,
            )
            
            if response.success:
                print(response.content)
                
                # Show metrics
                cost = response.tokens.calculate_cost()
                cached = "📌 Cached" if response.cached else "⚪ Full"
                print(f"\n   [{cached} | ${cost:.4f} | {response.latency_ms:.0f}ms]\n")
            else:
                print(f"Error: {response.error}\n")
        
        except KeyboardInterrupt:
            print("\n\nGoodbye! 👋")
            break
        except Exception as e:
            print(f"Error: {str(e)}")
            continue

# ═══════════════════════════════════════════════════════════════
# ALTERNATIVE: BATCH PROCESSING MODE
# ═══════════════════════════════════════════════════════════════

def batch_process(queries: list):
    """
    Process multiple queries at once
    Useful for non-interactive workloads
    """
    client = DeepSeekV4Client()
    
    print(f"\n📌 Processing {len(queries)} queries...\n")
    
    results = []
    for i, query in enumerate(queries, 1):
        print(f"Request {i}/{len(queries)}: {query[:50]}...")
        
        response = client.chat(query, max_tokens=500)
        
        if response.success:
            results.append({
                "query": query,
                "response": response.content,
                "cost": response.tokens.calculate_cost(),
                "cached": response.cached,
            })
            print(f"  ✅ Done (Cost: ${response.tokens.calculate_cost():.4f})")
        else:
            print(f"  ❌ Error: {response.error}")
    
    # Summary
    print(f"\n{'='*60}")
    print(f"Results: {len(results)}/{len(queries)} successful")
    print(f"Total cost: ${sum(r['cost'] for r in results):.2f}")
    print(f"Cache hits: {sum(1 for r in results if r['cached'])}")
    print(f"{'='*60}")
    
    return results

# ═══════════════════════════════════════════════════════════════
# ALTERNATIVE: API SERVER MODE (Flask)
# ═══════════════════════════════════════════════════════════════

def create_app():
    """
    Create and configure the Flask application.
    Can be imported by gunicorn: gunicorn main:app
    """
    try:
        from flask import Flask, request, jsonify
    except ImportError:
        raise ImportError("❌ Flask not installed. Install with: pip install flask")

    app = Flask(__name__)
    client = DeepSeekV4Client()

    @app.route("/api/chat", methods=["POST"])
    def chat_endpoint():
        """POST /api/chat - Send message and get response"""
        data = request.json
        message = data.get("message")

        if not message:
            return jsonify({"error": "message required"}), 400

        response = client.chat(message)

        return jsonify({
            "success": response.success,
            "content": response.content if response.success else None,
            "error": response.error if not response.success else None,
            "cost": response.tokens.calculate_cost() if response.tokens else 0,
            "cached": response.cached,
        })

    @app.route("/api/stats", methods=["GET"])
    def stats_endpoint():
        """GET /api/stats - Get usage statistics"""
        return jsonify(client.get_stats())

    @app.route("/api/health", methods=["GET"])
    def health_endpoint():
        """GET /api/health - Health check"""
        return jsonify({"status": "ok"})

    return app

# For gunicorn, use: gunicorn wsgi:app
# Or create a wsgi.py file that imports create_app

def start_api_server():
    """
    Start API server using gunicorn (production) or Flask dev server.
    Run with: python -m src.main --server
    """
    import subprocess
    import sys

    try:
        import gunicorn
        print("\n🚀 Starting API server with gunicorn...")
        print("Available endpoints:")
        print("  POST /api/chat    - Send message")
        print("  GET  /api/stats   - Get statistics")
        print("  GET  /api/health  - Health check")
        print("\nServer running at http://localhost:5000\n")
        sys.stdout.flush()
        subprocess.run([
            sys.executable, "-m", "gunicorn",
            "wsgi:app",
            "--bind", "0.0.0.0:5000",
            "--workers", "4",
            "--timeout", "120",
            "--access-logfile", "-",
            "--error-logfile", "-",
        ])
    except ImportError:
        print("⚠️  Gunicorn not installed. Falling back to Flask dev server.")
        print("\nFor production, install gunicorn: pip install gunicorn")
        print("\n🚀 Starting API server with Flask (development only)...")
        print("Available endpoints:")
        print("  POST /api/chat    - Send message")
        print("  GET  /api/stats   - Get statistics")
        print("  GET  /api/health  - Health check")
        print("\nServer running at http://localhost:5000\n")
        app = create_app()
        app.run(debug=False, host="0.0.0.0", port=5000)

# ═══════════════════════════════════════════════════════════════
# AGENT MODE (Coding Assistant with Tool Calling)
# ═══════════════════════════════════════════════════════════════

def agent_mode(task: Optional[str] = None, mode: Optional[str] = None):
    """
    Run interactive coding agent with file tools.
    Modes: plan (read-only), agent (full access), prompt (follow instructions)
    """
    from .agent import CodingAgent

    mode = mode or "agent"
    client = DeepSeekV4Client()
    agent = CodingAgent(client, mode=mode)
    tools_dir = os.getcwd()

    mode_labels = {"plan": "📋 Plan Mode (read-only)", "agent": "🤖 Agent Mode (full access)", "prompt": "💬 Prompt Mode"}
    mode_label = mode_labels.get(mode, "🤖 Agent Mode")

    print(f"\n{'='*60}")
    print(f"{mode_label}")
    print(f"{'='*60}")
    print(f"📁 Working directory: {tools_dir}")
    print(f"💡 Commands: /exit, /history, /reset, /mode plan|agent|prompt\n")

    if task:
        print(f"📋 Task: {task}\n")
        result = agent.run(task)
        print(result)
        agent.print_conversation()
        return

    while True:
        try:
            user_input = input("You: ").strip()
            if not user_input:
                continue

            if user_input.lower() in ("/exit", "/quit", "exit", "quit"):
                print("\nGoodbye! 👋")
                break

            if user_input.lower() in ("/history", "history"):
                agent.print_conversation()
                continue

            if user_input.lower() in ("/reset", "reset"):
                agent.reset()
                print("🔄 Agent reset\n")
                continue

            if user_input.lower().startswith("/mode"):
                parts = user_input.split()
                if len(parts) < 2 or parts[1] not in ("plan", "agent", "prompt"):
                    print("Usage: /mode plan | agent | prompt")
                    print("  plan   - Read-only analysis")
                    print("  agent  - Full read/write/edit access")
                    print("  prompt - Follow instructions directly")
                    continue
                new_mode = parts[1]
                agent.reset(mode=new_mode)
                mode_labels = {"plan": "📋 Plan", "agent": "🤖 Agent", "prompt": "💬 Prompt"}
                print(f"🔄 Switched to {mode_labels.get(new_mode, new_mode)} mode\n")
                continue

            print()
            result = agent.run(user_input)
            print(result)
            print()

        except KeyboardInterrupt:
            print("\n\nGoodbye! 👋")
            break
        except Exception as e:
            print(f"❌ Error: {str(e)}")
            continue

# ═══════════════════════════════════════════════════════════════
# ENTRY POINT
# ═══════════════════════════════════════════════════════════════

if __name__ == "__main__":
    if len(sys.argv) > 1:
        if sys.argv[1] == "--server":
            start_api_server()
        elif sys.argv[1] == "--batch":
            sample_queries = [
                "What is machine learning?",
                "Explain quantum computing",
                "How do I learn Python?",
            ]
            batch_process(sample_queries)
        elif sys.argv[1] in ("--plan", "--agent", "--prompt"):
            mode = sys.argv[1][2:]  # strip "--"
            task = sys.argv[2] if len(sys.argv) > 2 else None
            agent_mode(task=task, mode=mode)
        elif sys.argv[1] == "--help":
            print("""
DeepSeek CostWise Agent - Quick Start

Usage: python -m src.main [mode] [task]

Modes:
  (none)               - Interactive chat mode (default)
  --server             - Start Flask API server
  --batch              - Process multiple queries
  --agent [TASK]       - Full read/write/edit agent
  --plan [TASK]        - Read-only code analysis
  --prompt [TASK]      - Follow instructions directly
  --help               - Show this help

Examples:
  python -m src.main                 # Interactive chat
  python -m src.main --server        # Start API on port 5000
  python -m src.main --agent         # Coding assistant (interactive)
  python -m src.main --plan          # Read-only plan mode (interactive)
  python -m src.main --agent "Refactor client.py"
  python -m src.main --plan "Review src/client.py for bugs"

Interactive commands:
  /mode plan|agent|prompt   - Switch mode mid-session
  /history                  - Show conversation history
  /reset                    - Reset conversation

Environment:
  DEEPSEEK_API_KEY           API key (required)
  AGENT_TARGET_DIR           Project directory (default: current dir)
  AGENT_WORKSPACE            Sandbox directory for agent ops (default: ./workspace)
  AGENT_MAX_FILE_KB          Max file size for agent (default: 100KB)
  AGENT_MAX_TURNS            Max tool-calling turns (default: 10)
            """)
        else:
            print(f"❌ Unknown flag: {sys.argv[1]}")
            print("Usage: python -m src.main --help")
            sys.exit(1)
    else:
        main()
