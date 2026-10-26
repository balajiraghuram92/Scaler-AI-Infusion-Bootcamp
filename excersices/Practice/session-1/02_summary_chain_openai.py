import os
from dotenv import load_dotenv
load_dotenv()
from pydantic import SecretStr 
from langchain_core.prompts import PromptTemplate
from langchain_openai import ChatOpenAI
from sample_data import PERSON_INFORMATION

MODEL_KEY = "DEEPINFRA_API_KEY" 
model_key_msg = "API key is missing please add the deepinfra api key"

BASE_URL = "DEEPINFRA_API_URL"
base_url_msg = " DeepInfra base url is not provide, required for model invoke"

MODEL_NAME = "DEEPINFRA_MODEL_DEEPSEEK"
model_msg = "Model name was not provide, please provide which model to use"

def require_env(env_value:str, err_msg:str) -> str:
    value = os.getenv(env_value) 
    if not value:
        raise SystemExit(err_msg)
    return value


prompt_template = """
    Here is a short biography:
    {information}

    Using only this text, give me:
    1.a one-line headline
    2.a three-bullet summary a 12-year old would understand
    3. one interview question
    """

def build_profile_chain():
    prompt =  PromptTemplate( input_variables=["information"], template= prompt_template)
    llm = ChatOpenAI(
        model= require_env(MODEL_NAME, model_msg),
        api_key=SecretStr(require_env(MODEL_KEY, model_key_msg)),
        base_url=require_env(BASE_URL, base_url_msg), 
        reasoning_effort="low",
        temperature=0
    )

    return prompt | llm

def main():
    print("Hello welcome to AI Bootcamp day 1")
    chain = build_profile_chain()
    response = chain.invoke(input={"information": PERSON_INFORMATION})
    print(response.text)

if __name__ == "__main__":
    main()