from openai import OpenAI
from pydantic import BaseModel
from chat_history import get_message_history, append_message
from model_intent import Intent
from model_setup import apikey,baseurl

def llm_client()-> OpenAI:
    return OpenAI(
        api_key  = apikey,
        base_url = baseurl
    )

client = llm_client()
modelid = "gpt-6-luna"
class intent_result(BaseModel):
    intent:Intent

def model_response(user_messages: str)-> str: 
    append_message(
        {
            "role":"user",
            "content": user_messages
        }
    )
    response = client.chat.completions.create(
        model=modelid,
        messages=get_message_history(),
        max_completion_tokens=2000
        )
    return response.choices[0].message.content

def model_user_intent(system_message:str, user_message:str)->intent_result:
    response = client.chat.completions.parse(
        model=modelid,
        messages=[
            {"role":"system",
            "content" : system_message
            },
            {
                "role":"user",
                "content" : user_message
            }
        ],
        response_format=intent_result
    )

    result: intent_result | None = response.choices[0].message.parsed

    return result