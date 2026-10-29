import boto3
import os, sys
from dotenv import load_dotenv
load_dotenv()

def pull_envdata(args:str) -> str:
    value = os.getenv(args)
    if not value:
        raise ValueError(f"Provided parameter {args} does not exit on env, please add them and try invoking again")
    return value

REGION     = pull_envdata("BEDROCK_REGION_US_EAST")
NOVA_LITE  = pull_envdata("BEDROCK_MODEL_NOVA_LITE_2") 
HAIKU_4_5  = pull_envdata("BEDROCK_MODEL_CLAUDE_HAIKU_4_5")


def main():
    MODELS = [NOVA_LITE, HAIKU_4_5]
    print(f"Python version : {sys.version.split()[0]}")

    try:
        ident = boto3.client("sts", region_name=REGION).get_caller_identity()
        print(f"Account : {ident['Account']}")
        print(f"Caller : {ident['Arn']}")
    except Exception as e:
        sys.exit(f" AWS credentials not working : {e}")


    print(f"Region : {REGION}")
    runtime = boto3.client("bedrock-runtime", region_name = REGION)

    for model_id in MODELS:
        try:
            r = runtime.converse(
                modelId = model_id,
                messages=[{"role" : "user", "content": [{"text": "Reply with the single word: ready"}]}],
                inferenceConfig={"maxTokens" : 10},
            )

            text = r["output"]["message"]["content"][0]["text"].strip()
            print(f" {model_id} : {text}")
        except Exception as e:
            print(f" {model_id} : {e}")

    print("If provided models responded and we are ready to go for section 1 exercise")



if __name__ == "__main__":
    main()
