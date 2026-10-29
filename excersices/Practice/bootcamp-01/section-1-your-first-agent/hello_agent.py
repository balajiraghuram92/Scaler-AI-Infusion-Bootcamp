import os
from strands import Agent
from strands.models.bedrock import BedrockModel

from dotenv import load_dotenv
load_dotenv()

def pull_envdata(args:str) -> str:
    value = os.getenv(args)
    if  not value:
        raise ValueError(f"Provided variable {args} does not exist in the env , please add it for usage")
    return value


model_id = pull_envdata("BEDROCK_MODEL_NOVA_LITE")
region   = pull_envdata("BEDROCK_REGION_NOVA_LITE")

model = BedrockModel(model_id=model_id, region_name=region)
agent = Agent(model=model)

response = agent("Hello! Tell me a fun fact about AI agents.")
print(response)
 