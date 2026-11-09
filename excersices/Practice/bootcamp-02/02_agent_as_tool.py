import os
from dotenv import load_dotenv
load_dotenv()

from strands import Agent, tool 
from strands.models.bedrock import BedrockModel

MODEL_ID = "global.anthropic.claude-haiku-4-5-20251001-v1:0"
REGION = "ap-southeast-2"

model = BedrockModel(model_id=MODEL_ID, region_name=REGION)
math_tutor = Agent(
    name = "math_tutor",
    description="Solves Mathematical problems or equations, and explain's in detail step by step.",
    model=model,
    system_prompt="""
            Your an Math Tutor/ Mathematics Teacher.
    
            Your main task is to help solving any Mathematical problems or equations and explain your solutions in detail , step by step.
        """,
    callback_handler=None
)

writing_coach = Agent(
    name="writing_coach",
    description="Helps in writing, grammer and essay structure.",
    model=model,
    system_prompt="""
        Your are a Writing Coach.

        Your main task is to help with writing, grammer and essay structure. Provide constructive feedback.
    """,
    callback_handler=None,
    )

science_helper = Agent(
    name="science_helper",
    description="Explain's Scientic concepts and principles in simple terms.",
    model= model,
    system_prompt="""
        Your are an Science Tutor. Your main task is to explain Science concepts and principles in simple terms with real-world examples.    
    """,
    callback_handler=None,
)


teacher = Agent(
    name='Teacher',
    model=model,
    system_prompt="""
        Your are an Teacher who helps students by delegating to specialists tutors. 
        Never solve the problem yourself, always delegate it to appropriate specialist.  
            
        If a questions spans subjects, consult each relevant tutors. 
        If there is no tutor, say so politely. 
        
        Present the Tutors name in a Friendly way.
    """,
    tools=[math_tutor, writing_coach, science_helper],
)

questions = [
    "Can you help me solve this quadratic equation: x^2 + 5x + 6 = 0?",
    "How do I write a strong thesis statement for my essay about climate change?",
    "Why does ice float on water?",
    "What is the data when america took part of latest israiel war with iran and what were the reason? was it to help israiel or had its own intentions?"

]

for query in questions:
    print("\n\n")
    teacher(query)
    print("\n\n")