import instructor
from openai import OpenAI
from pydantic import BaseModel

client = instructor.from_openai(
    OpenAI(base_url="http://localhost:11434/v1", api_key="ollama"),
    mode=instructor.Mode.JSON,  # JSON mode is more reliable than tool calling on small local models
)

def generate_response(model_name, input_text):
    user_info = client.chat.completions.create(
        model=model_name,
        response_model=None,  # don't validate the response
        max_retries=3,
        temperature=0.9,
        messages=[
            {"role": "user", "content": input_text}
        ],
    )
    return user_info

def main():
    while True:
        user_input = input("Claude: ")
        response = generate_response("llama3.2", user_input)
        print(response)

if __name__ == "__main__":
    main()
