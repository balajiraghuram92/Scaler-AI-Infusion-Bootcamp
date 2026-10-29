import os
from dotenv import load_dotenv
load_dotenv()

from langchain_tavily import TavilySearch
from langchain_openai import ChatOpenAI
from langchain.messages import HumanMessage
from pydantic import SecretStr
from langchain.agents import create_agent
from agent_trace_printer import print_agent_trace

def pull_envdata(args:str) -> str:
    value = os.getenv(args)
    if not value:
        raise ValueError(f"Provided {args} does not exist in the env file, please add it.")
    return value


model      = pull_envdata("DEEPINFRA_MODEL_DEEPSEEK")
model_key  = pull_envdata("DEEPINFRA_API_KEY") 
model_url  = pull_envdata("DEEPINFRA_API_URL")

def main():
    question = "What is current weather in Chennai?"
    search_tool = TavilySearch()

    llm = ChatOpenAI(
        model=model,
        api_key= SecretStr(model_key),
        base_url=model_url,
        reasoning_effort="low",
        temperature=0.3
    )

    agent = create_agent(model=llm, tools=[search_tool])
    result = agent.invoke({"messages" : [HumanMessage(content=question)]})
    print_agent_trace(result)

if __name__ == "__main__":
    main()