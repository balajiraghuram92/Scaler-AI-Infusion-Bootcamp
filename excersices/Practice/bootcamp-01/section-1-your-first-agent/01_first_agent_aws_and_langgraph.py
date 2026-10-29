import os, sys, argparse 
from datetime import datetime
from zoneinfo import ZoneInfo
from dotenv import load_dotenv
load_dotenv()

def pull_envdata(args:str) -> str:
    value = os.getenv(args)
    if not value:
        raise ValueError(f"Provided argument {args} is not aavailable in env, kindly check if it is the correcct one or add it into the env file")
    return value

SYSTEM_PROMPT = (
    "You are a patient tutor for engineers who are new to AI agents. "
    "Always explain with exactly one real-world analogy. "
    "Keep the final answer under 120 words. "
    "Never skip the analogy, even for factual questions. "
    "If any part of the answer did not come from a tool, end with a one-line "
"disclaimer naming that part, e.g. 'GST figure computed from model knowledge, not a tool.'"
)
 

question = "what is 18% GST on rs 84,999 /-, and what time is it in Bengalore?"

model = pull_envdata("BEDROCK_MODEL_NOVA_LITE_2")
region = pull_envdata("BEDROCK_REGION_SYDNEY")

def invoke_aws(query:str):

    from strands import Agent,tool
    from strands.models.bedrock import BedrockModel
    from strands_tools import calculator

    llm = BedrockModel(model_id=model, region_name=region)


    @tool
    def current_time(timezone:str = "Asia/Kolkata"):
        """
        Get the current data and time in the given IANA timezone.

        Args:
            timezone: IANA timezone name, for example "Asia/Kolkata" or "America/Newyork"
        
        """

        return datetime.now(ZoneInfo(timezone)).strftime("%A, %d %B %Y %I:%M %p %Z")
    
    agent = Agent(model=llm, tools=[calculator, current_time], system_prompt=SYSTEM_PROMPT, callback_handler=None)
    agent(query)

    print("\n\n AWS Strands output \n")
    for message in agent.messages:
        for block in message["content"]:
            if "text" in block:
                print(f"AWS -> {message["role"]} : {block["text"]} \n")
            elif "toolUse" in block:
                tu = block["toolUse"]
                print(f"AWS ->{message["role"]} (tool call): {tu["name"]} ({tu["input"]}) \n")
            elif "toolResult" in block:
                tr = block["toolResult"]
                print(f"AWS ->{message["role"]} (tool result) : {tr["content"]} \n")
 


def invoke_langchain(query:str):

    from langchain.agents import create_agent
    from langchain_aws import ChatBedrockConverse
    from langchain.tools import tool
    from langchain.messages import HumanMessage

    
    @tool
    def current_time(timezone:str = "Asia/Kolkata") -> str:
        """
        Get the current data and time in the given IANA timezone.

        Args:
            timezone: IANA timezone name, for example "Asia/Kolkata" or "America/Newyork"
        
        """

        return datetime.now(ZoneInfo(timezone)).strftime("%A, %d %B %Y %I:%M %p %Z")

    @tool
    def greet(name: str) -> str:
        """Greet someone by name."""
        return f"Hello, {name}! Welcome to Bootcamp day 1"

    llm = ChatBedrockConverse(model=model, region_name=region)
    agent = create_agent(model=llm, tools=[current_time, greet], system_prompt=SYSTEM_PROMPT)

    result = agent.invoke({"messages" : [HumanMessage(content=query)]})

    print(" Langchain output \n")
    for message in result["messages"]:
        print(f"LC -> {message.type} : {message.text} \n")        

    print("\n")


def main():
    parser = argparse.ArgumentParser(description="Run the agent with AWS Strands or Langchain. Default is AWS Strands if none is provided")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--aws", action="store_true", help="use strands + Bedrock (default)")
    group.add_argument("--langchain", action="store_true", help ="use LangChain")
    args = parser.parse_args()

    if args.langchain:        
        invoke_langchain(question)
    else:
        invoke_aws(question)


if __name__ == "__main__":
    main()

    
