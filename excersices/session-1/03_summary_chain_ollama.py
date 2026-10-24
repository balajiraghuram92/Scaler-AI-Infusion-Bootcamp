import os
from dotenv import load_dotenv
load_dotenv()

from langchain_core.prompts import PromptTemplate
from langchain_ollama import ChatOllama
from langchain_openai import ChatOpenAI
from sample_data import PERSON_INFORMATION

OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "Llama-3.2-1B-Instruct-GGUF")
DEEPINFRA_API_KEY = os.getenv("DEEPINFRA_API_KEY")
DEEPINFRA_API_URL = os.getenv("DEEPINFRA_API_URL")
DEEPINFRA_MODEL = os.getenv("DEEPINFRA_MODEL", "deepseek-ai/Deepseek-V4-Flash-0731")

PROFILE_TEMPLATE = """
                    Here is a short biography:{information}
                    """

def build_profile_chain(model_name: str):
    profile_prompt_template = PromptTemplate(
        input_variable=["information"], template=PROFILE_TEMPLATE
    )

    llm =  ChatOpenAI(
    model="deepseek-ai/Deepseek-V4-Flash-0731",
    api_key=os.getenv("DEEPINFRA_API_KEY"),
    base_url=os.getenv("DEEPINFRA_API_URL"),
    reasoning_effort="medium",
    temperature=0.3
            )
    llm_o = ChatOllama(temperate=0, model=model_name)

    name = model_name.lower()
    print(f"Returning {name}")
    return profile_prompt_template | llm if "deepseek" in name else profile_prompt_template | llm_o

def main(model_name: str) -> None:
    print("Hello from AI Bootcamp")
    model = model_name.lower()
    print(f"Model: {OLLAMA_MODEL} (local, via Ollama)") if "llama-3.2" in model else print(f"Model: {DEEPINFRA_MODEL}")
    chain = build_profile_chain(OLLAMA_MODEL) if "llama" in model else build_profile_chain(DEEPINFRA_MODEL)
    response = chain.invoke(input = {"information":PERSON_INFORMATION})
    print(response.text)

if __name__ == "__main__":
    main("Llama-3.2")

    