from chatbot_setup import apikey, OpenAI, baseurl, model_id


message = "Hi, myself raghuram!"
client = OpenAI(
    api_key= apikey,
    base_url = baseurl
)

user_prompt = " What is an Embedding"
 
response = client.chat.completions.create(
    model=model_id[0],
    messages=[
        {"role" :"user", "content": message}
    ], 
    max_completion_tokens=100
)

print(response.choices[0].message.content)