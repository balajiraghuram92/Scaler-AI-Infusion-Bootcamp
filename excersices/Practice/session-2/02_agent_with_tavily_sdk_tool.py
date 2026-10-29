import os
from dotenv import load_dotenv
load_dotenv()


from tavily import TavilyClient
from langchain.tools import tool
from pydantic import SecretStr
from langchain_openai import ChatOpenAI
from langchain.agents import create_agent
from langchain.messages import HumanMessage
from agent_trace_printer import print_agent_trace

def pull_envdata(arg:str) -> str:
    value = os.getenv(arg)
    if not value:
        raise ValueError("Requested {arg} was not added into the env file, please add it")
    return value

tavily_tool= TavilyClient()

@tool
def search(query:str) -> dict:
    """Look up live information on the internet.
    
        Use this for anything that changes over time and that you cannot know
        from memory: today's weather, recent news, current prices, upcoming events.
    
        Args:
            query: What to look up, as a short search phrase.
    """
    print(f"🔎 search tool called with: {query}")
    return tavily_tool.search(query=query)


model      = pull_envdata("DEEPINFRA_MODEL_DEEPSEEK")
model_key  = pull_envdata("DEEPINFRA_API_KEY") 
model_url  = pull_envdata("DEEPINFRA_API_URL")

question = "What is the current weather in Malakajgiri 500047 pin code"

def main():
    llm = ChatOpenAI(
        model=model,
        api_key= SecretStr(model_key),
        base_url= model_url,
        reasoning_effort="low",
        temperature=0.3
    )

    agent = create_agent(model=llm, tools=[search])

    result = agent.invoke({"messages" : [HumanMessage(content=question)]})
    print_agent_trace(result)


if __name__ == "__main__":
    main()
