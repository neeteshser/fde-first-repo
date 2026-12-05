import instructor
from openai import OpenAI
from pydantic import BaseModel


class UserInfo(BaseModel):
    name: str
    age: int


# Point the OpenAI client at Ollama's OpenAI-compatible endpoint: no real API key needed.
client = instructor.from_openai(
    OpenAI(base_url="http://localhost:11434/v1", api_key="ollama"),
    mode=instructor.Mode.JSON,  # JSON mode is more reliable than tool calling on small local models
)

user_info = client.chat.completions.create(
    model="llama3.2",
    response_model=UserInfo,  # instructor validates the reply against this and retries if it fails
    max_retries=3,
    temperature=0.9,
    messages=[
        {"role": "user", "content": "create a user with random name and age"}
    ],
)
print(user_info.name)
print(user_info.age)

users = client.chat.completions.create_iterable(
    model="llama3.2",
    response_model=UserInfo,
    max_retries=3,
    temperature=0.9,
    messages=[
        {"role": "user", "content": "create 10 users with random name and age should be between 30 and 50"}
    ],
)
for user in users:
    print(user.name)
    print(user.age)