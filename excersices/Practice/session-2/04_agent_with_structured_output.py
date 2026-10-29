import os
from typing import List
from dotenv import load_dotenv
load_dotenv()

from pydantic import BaseModel,SecretStr,Field
from langchain_tavily import TavilySearch
from langchain.messages import HumanMessage
from langchain.tools import tool
from langchain_openai import ChatOpenAI
from langchain.agents import create_agent

def pull_envdata(args:str) -> str:
    value = os.getenv(args)
    if not value:
        raise ValueError(f"Provided {args} does not exist in the env file, please add it.")
    return value

search_tool = TavilySearch()

class Source(BaseModel):
    """"A web page from where the answer was based on"""
    tilte: str = Field(description="Short title of the page, e,g: the event name")
    url: str = Field(description="Full link to the page, with hyperlink(https://)")

class AgentResponse(BaseModel):
    """ The agent's final reply: a readable answwer plus the pages it used as reference"""
    answer: str = Field(description="The answer to the user's questions, in plain text")
    sources: list[Source] = Field(default_factory=List,
                                   description="Every web page that was refered for the agent's answer")



model      = pull_envdata("DEEPINFRA_MODEL_DEEPSEEK")
model_key  = pull_envdata("DEEPINFRA_API_KEY") 
model_url  = pull_envdata("DEEPINFRA_API_URL")

question = "What is the current weather in Shalimar City, Ashok Vatika, Ghaziabad, Delhi NCR"

def main():
    llm = ChatOpenAI(
        model=model,
        api_key=SecretStr(model_key),
        base_url=model_url,
        reasoning_effort="low",
        temperature=0.3
    )

    agent = create_agent(model=llm, tools=[search_tool], response_format=AgentResponse)
    result = agent.invoke({"messages": [HumanMessage(content= question)]})
    structured: AgentResponse = result["structured_response"]
    answer = result["messages"][-1].text
    print(answer)
    for source in structured.sources:
        print(source.tilte, source.url)


if __name__ == "__main__":
    main()