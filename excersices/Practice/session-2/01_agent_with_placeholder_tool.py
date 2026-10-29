import os
from dotenv import load_dotenv
load_dotenv()

from langchain.tools import tool
from langchain_openai import ChatOpenAI
from pydantic import SecretStr
from langchain.agents import create_agent
from langchain.messages import HumanMessage
from agent_trace_printer import print_agent_trace

def pull_envdata(arg:str)-> str:
    value = os.getenv(arg)
    if not value:
        raise ValueError(f"please add {arg} detials into the env file")
    return value

@tool
def search(query:str)-> str:
    """Look up live information on the internet.

    Use this for anything that changes over time and that you cannot know
    from memory: today's weather, recent news, current prices, upcoming events.

    Args:
        query: What to look up, as a short search phrase.
    """
    print(f"🔎 search tool called with: {query}")
    return "Bengaluru right now: 24°C, light drizzle, humidity 78%"



model      = pull_envdata("DEEPINFRA_MODEL_DEEPSEEK")
model_key  = pull_envdata("DEEPINFRA_API_KEY") 
model_url  = pull_envdata("DEEPINFRA_API_URL")

def main():
    llm = ChatOpenAI(
            model = model,
            api_key=SecretStr(model_key),
            base_url=model_url,
            reasoning_effort="low",
            temperature=0
        )

    question = "What is the current weather in Bengalore?"

    agent = create_agent( model= llm, tools=[search])
    result = agent.invoke({"messages" : [HumanMessage(content=question)]}) 
    print_agent_trace(result)

    #Checking what output does LLm give when we do not provide an agent
    # result_search = llm.bind_tools([search]).invoke([HumanMessage(content=question)]) 
    # print(result_search.tool_calls)
    # if result_search.tool_calls:
    #     print(search.invoke(result_search.tool_calls[0]["args"]))

if __name__ == "__main__":
    main()