import os
from dotenv import load_dotenv
load_dotenv()

from langchain_ollama import ChatOllama
from langchain_core.prompts import PromptTemplate
from sample_data import PERSON_INFORMATION

model_name = "OLLAMA_MODEL_NAME"
model_msg = "Provide the corrent name of the model hosted localy on Ollama"


def require_env(model:str, err_msg:str) -> str:
    value = os.getenv(model)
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
    prompt = PromptTemplate(input_variables=["information"], template= prompt_template)
    llm = ChatOllama(model=require_env(model=model_name, err_msg=model_msg), temperature=0)
    return prompt | llm

def main():
    print("Hello welcome to AI Bootcamp day 1")
    chain = build_profile_chain()
    response = chain.invoke(input={"information": PERSON_INFORMATION})
    print(response.text)


if __name__ == "__main__":
    main()