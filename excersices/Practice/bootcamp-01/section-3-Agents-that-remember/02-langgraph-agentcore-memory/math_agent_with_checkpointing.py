import os

from bedrock_agentcore.memory import MemoryClient
from langchain.agents import create_agent
from strands.models.bedrock import BedrockModel
from langchain.tools import tool
from langgraph_checkpoint_aws import AgentCoreMemorySaver
from langchain.chat_models import init_chat_model

MODEL_ID = "global.amazon.nova-2-lite-v1:0"
MODEL_ID_HAIKU = "global.anthropic.claude-haiku-4-5-20251001-v1:0"
MODEL_ID_EMBEDDER = "amazon.titan-embed-text-v2:0"
REGION_DEFAULT = "ap-southeast-2"
REGION = "us-east-1"

client = MemoryClient(region_name=REGION)
memory = client.create_or_get_memory(
    name = "MathLanggraphAgents",
    description="Short-term memory for the LangGraph math agent",
)
memory_id = memory["id"]
print("Memory ID:", memory_id, "| status:", memory.get("status"))

checkpointer = AgentCoreMemorySaver(memory_id, region_name=REGION)
#llm = BedrockModel(model_id=MODEL_ID_HAIKU, region_name=REGION)
llm = init_chat_model(MODEL_ID, model_provider="bedrock_converse", region_name=REGION)

@tool
def add(a: int, b:int) -> int:
    """ Add two integers and return the result."""
    return a + b

@tool
def multiply(a: int, b : int) -> int:
    """Multiply two integerrs and return the result."""
    return a * b

tools = [add, multiply]

graph = create_agent(
    model=llm,
    tools=tools,
    system_prompt="You are a helpful assistant. Use the tools for every calculation.",
    checkpointer=checkpointer,
)
graph

config = {
    "configurable": {
        "thread_id": "session-1",  # REQUIRED: maps to AgentCore session_id
        "actor_id": "react-agent-1",  # REQUIRED: maps to AgentCore actor_id
    }
}

inputs = {"messages": [{"role": "user", "content": "What is 1337 times 515321? Then add 412 and return the value to me."}]}

# for chunk in graph.stream(inputs, stream_mode="updates", config=config):
#     print(chunk)

print("\n\n\n")
for message in graph.get_state(config).values.get("messages"):
    print(f"{message.type}: {message.text}")
    print("=" * 40)
print("\n\n\n")

for checkpoint in graph.get_state_history(config):
    print(
        f"Checkpoint {checkpoint.config['configurable']['checkpoint_id']} "
        f"— messages in state: {len(checkpoint.values.get('messages', []))}"
    )
print("\n\n\n")
inputs = {"messages": [{"role": "user", "content": "What were the first calculations I asked you to do?"}]}

for chunk in graph.stream(inputs, stream_mode="updates", config=config):
    print(chunk)    
print("\n\n\n")

config = {
    "configurable": {
        "thread_id": "session-2",  # new session
        "actor_id": "react-agent-1",  # same actor
    }
}

inputs = {"messages": [{"role": "user", "content": "What values did I ask you to multiply and add?"}]}
for chunk in graph.stream(inputs, stream_mode="updates", config=config):
    print(chunk)




client.delete_memory_and_wait(memory_id=memory_id, max_wait=300, poll_interval=10)
print("Deleted memory", memory_id)




