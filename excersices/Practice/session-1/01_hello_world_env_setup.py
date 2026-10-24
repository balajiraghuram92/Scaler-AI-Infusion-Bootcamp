import os
from dotenv import load_dotenv

load_dotenv()

def describe_secret(name:str) -> str:
    value = os.environ.get(name)
    if not value:
        print(f"{name}  is missing copy the .env file or add the api keys on the .env file")
    return f"{name} loaded correctly (starts with {value[:8]!r},{len(value)} charecters)"

def main() -> None:
    print("Hello from Future with Shivank - AI Harness!")
    tracing = os.environ.get("LANGSMITH_API_KEY", "(NOT SET)")
    hint = (
        "tracing is optional, see Script 02" if tracing != "True"
        else "-> run will appear in LangSmith" 
    )
    print(f"LANGSMITH API KEY = {tracing[:8]!r} {hint}")


if __name__ == "__main__":
    main()