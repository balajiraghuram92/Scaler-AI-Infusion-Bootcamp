from chatbot_setup import OpenAI, apikey, baseurl, model_id

conversations = []

def chat(user_message: str) -> str:
    conversations.append(
        {
            "role": "user",
            "content" : user_message
        }
    )

    client = OpenAI(
        api_key= apikey,
        base_url= baseurl
    )

    response = client.chat.completions.create(
        model=model_id[0],
        messages= conversations,
        max_completion_tokens=500
    )

    ai_response = response.choices[0].message.content

    conversations.append(
        {
            "role":"assistant",
            "content" : ai_response
        }
    )

    return ai_response


# Have a conversation!
print("User: What's the weather like today?")
response1 = chat("Hi! myself raghuram from hyderabad. What's the weather in like today?")
print(f"Bot: {response1}\n")

print("User: Should I bring an umbrella?")
response2 = chat("Should I bring an umbrella?")  # References previous context!
print(f"Bot: {response2}\n")

print("User: Thanks! What about tomorrow?")
response3 = chat("Thanks! What about tomorrow?")  # Still maintaining context
print(f"Bot: {response3}")