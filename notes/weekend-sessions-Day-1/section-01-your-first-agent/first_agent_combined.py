"""Section 1 combined: every idea from "Your First Agent" in one script.

    python first_agent_combined.py --aws                  # Strands Agents SDK on Bedrock
    python first_agent_combined.py --lgraph               # LangChain/LangGraph on Bedrock
    python first_agent_combined.py --aws --stage tools    # run a single stage
    python first_agent_combined.py --lgraph --prompt "Greet Alice, then add 2+2"

Stages (same as the notebook): basic -> tools -> prebuilt -> prompt
"""

import argparse
import ast
import operator
import os
from datetime import datetime
from zoneinfo import ZoneInfo

# One place to choose the model. Override without editing code:
#   export BEDROCK_MODEL_ID=global.anthropic.claude-haiku-4-5-20251001-v1:0
MODEL_ID = os.getenv("BEDROCK_MODEL_ID", "global.anthropic.claude-sonnet-4-6")
REGION = os.getenv("AWS_REGION", os.getenv("AWS_DEFAULT_REGION", "us-east-1"))

TUTOR_PROMPT = (
    "You are a patient tutor for engineers who are new to AI agents. "
    "Explain ideas with one real-world analogy and keep answers under 120 words."
)

# stage -> (default question, wants tools, system prompt)
STAGES = {
    "basic": ("Explain Amazon Bedrock AgentCore in three sentences.", False, None),
    "tools": ("What time is it right now in Bangalore and in New York?", True, None),
    "prebuilt": ("What is 18% GST on a laptop that costs Rs 84,999? Give me the final price too.", True, None),
    "prompt": ("What is the difference between an LLM and an AI agent?", False, TUTOR_PROMPT),
}


def now_in(timezone: str = "Asia/Kolkata") -> str:
    return datetime.now(ZoneInfo(timezone)).strftime("%A, %d %B %Y %I:%M %p %Z")


_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
        ast.Div: operator.truediv, ast.Pow: operator.pow, ast.USub: operator.neg}


def safe_eval(expression: str) -> float:
    """Arithmetic only, so the LLM can't make us run arbitrary code."""
    def walk(node):
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
            return _OPS[type(node.op)](walk(node.left), walk(node.right))
        if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
            return _OPS[type(node.op)](walk(node.operand))
        raise ValueError("unsupported expression")
    return walk(ast.parse(expression, mode="eval").body)


# --------------------------------------------------------------------------- #
# --aws : Strands Agents SDK
# --------------------------------------------------------------------------- #
def run_strands(question, use_tools, system_prompt):
    from strands import Agent, tool
    from strands.models.bedrock import BedrockModel
    from strands_tools import calculator  # prebuilt tool

    @tool
    def current_time(timezone: str = "Asia/Kolkata") -> str:
        """Get the current date and time in a given IANA timezone.

        Args:
            timezone: IANA timezone name, for example "Asia/Kolkata" or "America/New_York".
        """
        return now_in(timezone)

    model = BedrockModel(model_id=MODEL_ID, region_name=REGION)
    agent = Agent(
        model=model,
        tools=[calculator, current_time] if use_tools else [],
        system_prompt=system_prompt,
    )

    response = agent(question)  # the agentic loop runs inside this call
    print("\n" + "-" * 60)
    print("stop_reason:", response.stop_reason)  # end_turn = finished, tool_use = wants a tool
    print("usage:", response.metrics.accumulated_usage)


# --------------------------------------------------------------------------- #
# --lgraph : LangChain create_agent (LangGraph runtime)
# --------------------------------------------------------------------------- #
def run_langgraph(question, use_tools, system_prompt):
    from langchain.agents import create_agent
    from langchain.chat_models import init_chat_model
    from langchain.tools import tool

    @tool
    def current_time(timezone: str = "Asia/Kolkata") -> str:
        """Get the current date and time in a given IANA timezone."""
        return now_in(timezone)

    @tool
    def calculator(expression: str) -> str:
        """Evaluate an arithmetic expression such as '84999 * 0.18'."""
        return str(safe_eval(expression))

    llm = init_chat_model(MODEL_ID, model_provider="bedrock_converse", region_name=REGION)
    agent = create_agent(
        model=llm,
        tools=[calculator, current_time] if use_tools else [],
        system_prompt=system_prompt or "You are a friendly assistant.",
    )

    response = agent.invoke({"messages": [{"role": "user", "content": question}]})
    # user -> AI (tool calls) -> tool results -> AI answer
    for message in response["messages"]:
        print(f"{message.type}: {message.text}")


def main():
    parser = argparse.ArgumentParser(description="Section 1: your first agent, two frameworks")
    backend = parser.add_mutually_exclusive_group(required=True)
    backend.add_argument("--aws", action="store_true", help="use the Strands Agents SDK")
    backend.add_argument("--lgraph", action="store_true", help="use LangChain/LangGraph")
    parser.add_argument("--stage", choices=[*STAGES, "all"], default="all")
    parser.add_argument("--prompt", help="override the question (needs a single --stage)")
    args = parser.parse_args()

    run = run_strands if args.aws else run_langgraph
    names = list(STAGES) if args.stage == "all" else [args.stage]
    for name in names:
        question, use_tools, system_prompt = STAGES[name]
        print(f"\n=== stage: {name} ({'strands' if args.aws else 'langgraph'}) ===")
        run(args.prompt or question, use_tools, system_prompt)


if __name__ == "__main__":
    main()
