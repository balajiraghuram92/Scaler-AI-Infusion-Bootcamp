import os, sys
from pydantic import SecretStr
from dotenv import load_dotenv 
load_dotenv()

from langchain_core.prompts import PromptTemplate
from langchain_openai import ChatOpenAI
from langchain_ollama import ChatOllama
from sample_data import PERSON_INFORMATION

DEEPINFRA_MODEL_KEY = "DEEPINFRA_API_KEY" 
deepinfra_model_key_msg = "API key is missing please add the deepinfra api key"

DEEPINFRA_BASE_URL = "DEEPINFRA_API_URL"
deepinfra_base_url_msg = " DeepInfra base url is not provide, required for model invoke"

DEEPINFRA_MODEL_NAME = "DEEPINFRA_MODEL_DEEPSEEK"
deep_infra_model_msg = "Model name was not provide, please provide which model to use"

OLLAMA_MODEL_NAME = "OLLAMA_MODEL_NAME"
ollama_model_msg = "Provide the corrent name of the model hosted localy on Ollama"

def require_env(model:str, err_msg:str)-> str:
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


def make_llm(use_local:bool):
    if use_local:
        return ChatOllama(model=require_env(OLLAMA_MODEL_NAME, ollama_model_msg), temperature=0)
    else:
        return ChatOpenAI(
            model= require_env(DEEPINFRA_MODEL_NAME, deep_infra_model_msg),
            api_key=SecretStr(require_env(DEEPINFRA_MODEL_KEY, deepinfra_model_key_msg)),
            base_url=require_env(DEEPINFRA_BASE_URL, deepinfra_base_url_msg),
            reasoning_effort="low",
            temperature=0
        )

def inspect_ai_message(response) -> None:
    preview = response.text[:80].replace("\n", "\\n")
    print(f"type(response)        : {type(response).__name__}")
    print(f"response.type         : {response.type}")
    print(f"response.text[:80]    : {preview}...")
    print(f"response.tool_calls   : {response.tool_calls}")
    # usage_metadata is LangChain's provider-independent token count.
    print(f"usage_metadata        : {response.usage_metadata}")
    # response_metadata is provider-specific (OpenAI and Ollama differ).
    print(f"response_metadata keys: {list(response.response_metadata.keys())}")
    print(
        f"model_name            : {response.response_metadata.get('model_name') or response.response_metadata.get('model')}"
    )
    print(f"response.id           : {response.id}")
    kind = type(response.content).__name__
    note = (
        "  (Responses-API content blocks) — that's why we use .text"
        if kind == "list"
        else ""
    )
    print(f"content is a          : {kind}{note}")

def main():
     use_local = "--local" in sys.argv
     model = make_llm(use_local=use_local)
     prompt = PromptTemplate(input_variables=["information"], template=prompt_template)
     chain = prompt | model
     response = chain.invoke(input={"information": PERSON_INFORMATION})
     inspect_ai_message(response=response)


if __name__ == "__main__":
    main()
