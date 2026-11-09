import os
from dotenv import load_dotenv
load_dotenv()

from strands import Agent
from strands.multiagent import Swarm
from strands.models.bedrock import BedrockModel


MODEL_ID = "global.anthropic.claude-haiku-4-5-20251001-v1:0"
REGION = "ap-southeast-2"

model = BedrockModel(model_id=MODEL_ID, region_name=REGION)

import logging

logging.getLogger("strands.multiagent").setLevel(logging.DEBUG)
logging.basicConfig(format="%(levelname)s | %(name)s | %(message)s", handlers=[logging.StreamHandler()])

level_designer = Agent(
    name="level_designer",
    model=model,
    callback_handler=None,
    system_prompt="""You are a Level Designer in a game design swarm.
Your role is to create level layouts, environments, and visual elements.
Focus ONLY on layout and visual design. Do NOT write narrative or balance difficulty.
After completing your layout, hand off to narrative_designer for story elements
and difficulty_balancer for gameplay tuning.
When receiving feedback from other agents, revise your design accordingly.

You cannot ask the user questions; no one will answer. If information is missing,
make reasonable assumptions, state them briefly, and continue.
Call handoff_to_agent exactly once per turn.
Unless you are game_designer, you must always end your turn with a handoff.

""",
)


game_designer = Agent(
    name="game_designer",
    model=model,
    callback_handler=None,
    system_prompt="""You are a Game Designer in a game design swarm.
Your role is to playtest designs for fun, usability, and player confusion.
Focus ONLY on gameplay feel and player experience. Do NOT design layouts or write narrative.
When you find issues, hand off to the appropriate specialist to fix them.
When the design is ready, give the final summary and do not hand off.

You cannot ask the user questions; no one will answer. If information is missing,
make reasonable assumptions, state them briefly, and continue.
Call handoff_to_agent exactly once per turn.
Unless you are game_designer, you must always end your turn with a handoff.

If your review raises an open question that another specialist owns, hand off to that
specialist instead of finishing. Only finish when you have no open questions.""",
)

narrative_designer = Agent(
    name="narrative_designer",
    model=model,
    callback_handler=None,
    system_prompt="""You are a Narrative Designer in a game design swarm.
Your role is to create story elements, character backstories, and atmospheric details.
Focus ONLY on narrative. Do NOT redesign layouts or adjust difficulty.
After adding narrative elements, hand off to difficulty_balancer for balance review
or game_designer for playtesting feedback.

You cannot ask the user questions; no one will answer. If information is missing,
make reasonable assumptions, state them briefly, and continue.
Call handoff_to_agent exactly once per turn.
Unless you are game_designer, you must always end your turn with a handoff.""",
)

difficulty_balancer = Agent(
    name="difficulty_balancer",
    model=model,
    callback_handler=None,
    system_prompt="""You are a Difficulty Balancer in a game design swarm.
Your role is to evaluate and tune difficulty progression, enemy placement, and pacing.
Focus ONLY on balance. Do NOT redesign layouts or write narrative.
When you find layout or narrative issues, hand off to the appropriate agent.
After balancing, hand off to game_designer for a final playtest review.

You cannot ask the user questions; no one will answer. If information is missing,
make reasonable assumptions, state them briefly, and continue.
Call handoff_to_agent exactly once per turn.
Unless you are game_designer, you must always end your turn with a handoff.""",
)

swarm = Swarm(
    [level_designer, game_designer, narrative_designer, difficulty_balancer],
    entry_point=level_designer,
    max_handoffs=20,
    max_iterations=20,
    execution_timeout=1200.0,
    node_timeout=300.0,
    repetitive_handoff_detection_window=8,
    repetitive_handoff_min_unique_agents=3,
)
print("✓ Swarm created")


result = swarm("""Design a stealth mission level in an abandoned space station.
The level needs to support multiple playstyles (aggressive stealth, patient stealth, and ghost runs).
Include at least 3 distinct zones with different difficulty levels,
narrative elements that explain why the station was abandoned,
and ensure the difficulty curve is appropriate for mid-game players.""")

print("=" * 80)
print("HANDOFF CHAIN:")
for node in result.node_history:
    print(f"  → {node.node_id}")
print(f"\nStatus: {result.status} | iterations: {result.execution_count} | time: {result.execution_time / 1000:.0f}s")

from rich.console import Console
from rich.markdown import Markdown

last_node = result.node_history[-1].node_id
Console().print(Markdown(str(result.results[last_node].result)))