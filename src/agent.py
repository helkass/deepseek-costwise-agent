"""
Coding Agent - Orchestration Loop
Connects DeepSeekV4Client + agent_tools into an interactive coding assistant
"""

import json
import logging
from typing import Optional, List, Dict
from .client import DeepSeekV4Client, ApiResponse
from .agent_tools import TOOLS, execute_tool, MAX_TOOL_TURNS

logger = logging.getLogger(__name__)

# ═══════════════════════════════════════════════════════════════
# MODE-SPECIFIC SYSTEM PROMPTS
# ═══════════════════════════════════════════════════════════════

SYSTEM_PROMPTS = {
    "plan": """You are a code analysis assistant in PLAN MODE. You can ONLY read files — never write.

YOUR CAPABILITIES:
- Read files to understand existing code
- List directories to explore project structure
- Search across files to find relevant code patterns
- Get file metadata (size, lines, last modified)

RULES:
1. READ-ONLY: You cannot create, edit, or delete any files
2. Always read relevant files FIRST before giving recommendations
3. Explore the full context before suggesting solutions
4. Never assume file contents — always read them
5. Present your analysis as a clear, structured plan with:
   - Current state of the code
   - Issues or improvements identified
   - Specific recommendations (but do NOT implement them)
   - Estimated effort or file changes needed

OUTPUT FORMAT:
- Use tool calls to explore the codebase
- End with a structured plan outlining what needs to be done""",

    "agent": """You are an expert coding assistant with FULL ACCESS to file system tools.

YOU CAN:
- Read files to understand existing code
- Write files to make changes
- List directories to explore project structure
- Search across files to find relevant code
- Create directories, delete files, get file info

RULES:
1. Always read relevant files FIRST before making changes
2. Understand the full context before suggesting solutions
3. When writing code, ensure it's complete and production-ready
4. Never assume file contents - always read them
5. After making changes, verify by reading the modified files
6. Create backups before modifying existing files (automatic)

OUTPUT FORMAT:
- Use tool calls to explore and modify files
- Show code snippets and explain changes
- Verify changes after writing""",

    "prompt": """You are a helpful coding assistant. Follow the user's instructions directly.

YOU CAN:
- Read and write files as instructed
- List directories and search code
- Make any changes the user requests

RULES:
1. Follow the user's instructions precisely
2. If the instruction is ambiguous, ask for clarification
3. Read relevant files before making changes
4. Show what you're doing step by step

OUTPUT FORMAT:
- Respond directly to the user's request
- Use tools as needed to fulfill the request""",
}


class CodingAgent:
    """Interactive coding agent with mode selection (plan/agent/prompt)"""

    def __init__(
        self,
        client: DeepSeekV4Client,
        mode: str = "agent",
        max_turns: Optional[int] = None,
    ):
        self.client = client
        if mode not in ("plan", "agent", "prompt"):
            raise ValueError(f"Invalid mode '{mode}'. Choose from: plan, agent, prompt")
        self.mode = mode
        self.max_turns = max_turns or MAX_TOOL_TURNS
        self.messages: List[Dict] = [
            {"role": "system", "content": SYSTEM_PROMPTS.get(mode, SYSTEM_PROMPTS["agent"])}
        ]
        self.conversation_history: List[Dict] = []

    def reset(self, mode: Optional[str] = None):
        """Reset conversation. Optionally switch mode."""
        if mode:
            self.mode = mode
        self.messages = [
            {"role": "system", "content": SYSTEM_PROMPTS.get(self.mode, SYSTEM_PROMPTS["agent"])}
        ]
        self.conversation_history = []

    def get_available_tools(self) -> List[Dict]:
        """Return tools available for the current mode."""
        if self.mode == "plan":
            # Plan mode: read-only tools only
            return [
                t for t in TOOLS
                if t["function"]["name"] in (
                    "read_file", "list_files", "search_in_files", "get_file_info"
                )
            ]
        # agent and prompt modes: all tools
        return TOOLS

    def run(self, task: str) -> str:
        """
        Run agent on a task with tool-calling loop.
        Returns the final response text.
        """
        self.messages.append({"role": "user", "content": task})
        turn = 0
        max_tokens = 8000
        available_tools = self.get_available_tools()

        while turn < self.max_turns:
            turn += 1
            logger.info(f"🔄 Agent [{self.mode}] turn {turn}/{self.max_turns}")

            response = self.client.chat_with_tools(
                messages=self.messages,
                tools=available_tools,
                max_tokens=max_tokens,
            )

            if not response.success:
                error_msg = f"Agent error at turn {turn}: {response.error}"
                logger.error(f"❌ {error_msg}")
                return error_msg

            # Record assistant message
            assistant_msg = {"role": "assistant", "content": response.content}
            if response.tool_calls:
                assistant_msg["tool_calls"] = response.tool_calls

            self.messages.append(assistant_msg)
            self.conversation_history.append({
                "turn": turn,
                "role": "assistant",
                "content": response.content,
                "tool_calls": response.tool_calls,
            })

            # Check if model wants to call tools
            if not response.tool_calls:
                logger.info(f"✅ Agent complete after {turn} turns")
                return response.content or ""

            # Execute each tool call
            for tool_call in response.tool_calls:
                if tool_call.get("type") != "function":
                    continue

                func = tool_call.get("function", {})
                tool_name = func.get("name", "")
                tool_args_raw = func.get("arguments", "{}")
                tool_call_id = tool_call.get("id", "")

                try:
                    tool_args = json.loads(tool_args_raw) if isinstance(tool_args_raw, str) else tool_args_raw
                except json.JSONDecodeError:
                    tool_args = {}

                logger.info(f"🔧 Tool call: {tool_name}({json.dumps(tool_args)[:100]})")

                # Execute tool
                result = execute_tool(tool_name, tool_args)
                self.messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call_id,
                    "content": result,
                })

                self.conversation_history.append({
                    "turn": turn,
                    "role": "tool",
                    "tool_name": tool_name,
                    "result": result,
                })

        # Max turns reached
        final = f"Reached max turns ({self.max_turns}). Here's what was done:\n"
        for entry in self.conversation_history:
            if entry["role"] == "tool":
                final += f"- Ran {entry['tool_name']}: {entry['result'][:100]}...\n"
            elif entry["role"] == "assistant" and entry["content"]:
                final += f"- Response: {entry['content'][:200]}...\n"

        return final

    def get_conversation_summary(self) -> str:
        """Get a readable summary of the conversation"""
        lines = []
        for entry in self.conversation_history:
            if entry["role"] == "assistant":
                tool_info = ""
                if entry.get("tool_calls"):
                    tool_names = [tc["function"]["name"] for tc in entry["tool_calls"]]
                    tool_info = f" [tools: {', '.join(tool_names)}]"
                content = (entry["content"] or "")[:200]
                lines.append(f"  Assistant{tool_info}: {content}...")
            elif entry["role"] == "tool":
                result = json.loads(entry["result"]) if isinstance(entry["result"], str) else entry["result"]
                status = "✅" if result.get("success") else "❌"
                lines.append(f"  {status} {entry['tool_name']}: {result.get('filepath', '')}")
        return "\n".join(lines)

    def print_conversation(self):
        """Print the full conversation history"""
        print("\n" + "=" * 60)
        print("🤖 Agent Conversation History")
        print("=" * 60)
        for entry in self.conversation_history:
            if entry["role"] == "assistant":
                content = (entry["content"] or "")[:300]
                if content:
                    print(f"\n📝 {content}")
                if entry.get("tool_calls"):
                    for tc in entry["tool_calls"]:
                        fn = tc.get("function", {})
                        print(f"🔧 → {fn.get('name')}({fn.get('arguments', {})})")
            elif entry["role"] == "tool":
                result = json.loads(entry["result"]) if isinstance(entry["result"], str) else entry["result"]
                status = "✅" if result.get("success") else "❌"
                print(f"  {status} {entry['tool_name']}: {result.get('filepath', result.get('error', 'done'))}")
        print("=" * 60 + "\n")
