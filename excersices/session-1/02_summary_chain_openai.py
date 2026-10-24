import os
from dotenv import load_dotenv
load_dotenv()

from langchain_core.prompts import PromptTemplate
from langchain_openai import ChatOpenAI
from sample_data import PERSON_INFORMATION

DEEPINFRA_API_KEY = os.getenv("DEEPINFRA_API_KEY")
DEEPINFRA_API_URL = os.getenv("DEEPINFRA_API_URL")
DEEPINFRA_MODEL = os.getenv("DEEPINFRA_MODEL", "deepseek-ai/Deepseek-V4-Flash-0731")

profile_template = """
                    Here is a short biography:
                    {information}
"""


def build_profile_chain(model_name: str):
    profile_prompt_template = PromptTemplate(
        input_variables=["information"], template=profile_template
    )
    llm =  ChatOpenAI(
                model= model_name,
                api_key= DEEPINFRA_API_KEY,
                base_url= DEEPINFRA_API_URL,
                temperature=0
            )

    return profile_prompt_template | llm

def main() -> None:
    print("Hello from Scaler Bootcamp")
    print(f"Model : {DEEPINFRA_MODEL} \n")
    chain = build_profile_chain(DEEPINFRA_MODEL)

    response = chain.invoke(input={"information" : PERSON_INFORMATION})
    print(response.text)


if __name__ == "__main__":
    main()