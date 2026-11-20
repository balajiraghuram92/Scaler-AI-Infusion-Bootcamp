import os
from dotenv import load_dotenv
load_dotenv()

from langchain_openai import AzureOpenAIEmbeddings
from langchain_anthropic import ChatAnthropic
 
emded_endpoint   = (os.getenv("AZURE_OPENAI_ENDPOINT") or "").strip().rstrip("/").removesuffix("/v1/messages")
haiku_endpoint   = (os.getenv("AZURE_HAIKU_ENDPOINT"))
deployment       = (os.getenv("AZURE_OPENAI_EMBED_DEPLOYMENT"))
haiku_deployment = (os.getenv("AZURE_HAIKU_MODEL_NAME"))
api_key          = (os.getenv("AZURE_API_KEY") or "").strip()
api_version      = os.getenv("AZURE_OPENAI_API_VERSION", "2024-10-21")


def get_embeddings(dimensions:int = 768) ->AzureOpenAIEmbeddings:
    if not emded_endpoint or not api_key or not deployment:
        raise ValueError(
            "Embedding Base URL / API KEY / Embedding LLM Deployment name were provided incorrectly, please check .env."
        )
    return AzureOpenAIEmbeddings(
        azure_endpoint=emded_endpoint,
        api_key=api_key,
        azure_deployment=deployment,
        api_version=api_version,
        dimensions=dimensions,
    )


def enquire_llm(prompt:str)->str:
    if not haiku_endpoint or not api_key or not haiku_deployment:
        raise ValueError(
            "LLM Base URL / API KEY / LLM Deployment name were provided incorrectly, please check .env."
        )
    
    llm = ChatAnthropic(
        model=haiku_deployment,
        api_key=api_key,
        base_url=haiku_endpoint,
        max_tokens=250
    ) 

    return str(llm.invoke(prompt).content).strip()
