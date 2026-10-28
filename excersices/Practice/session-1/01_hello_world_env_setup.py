import os
from dotenv import load_dotenv
from pydantic import BaseModel
load_dotenv()

def describe_secret(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        return (f"{name} is missing , copy it from .env.example file and check if it set properly and try again")
    else:
        return (f"{name} is loaded properly (start with {value[:4]!r}: {len(value)})")


def main():
    print("Hello from AI Boot camp day 1")
    print(describe_secret("AWS_BEARER_TOKEN_BEDROCK_API"))
    #print(describe_secret("LANGSMITH_API_KEY"))
    #tracing = os.environ.get("LANGSMITH_TRACING", "(not set)")
    #hint = "runs will appear in LangSmith" if tracing == "true" else "tracing is optional"
    #print(f"LANGSMITH_TRACING: {tracing} -> {hint}")

if __name__ == "__main__":
    main()




# def Science_controller(BaseModel):
#     science_helper = Agent(
#     name="science_helper",
#     description="Explains scientific concepts and principles in simple terms",
#     model=model,
#     system_prompt="You are a science tutor. Explain scientific concepts clearly using simple language and real-world examples.",
#     callback_handler=BaseModel,
# )