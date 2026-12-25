import os

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

load_dotenv()
llm = ChatOpenAI(model="openai/gpt-oss-20b", base_url="https://api.groq.com/openai/v1",
                 api_key=os.environ["GROQ_API_KEY"], temperature=0, timeout=30, max_retries=1)
json_llm = llm.bind(response_format={"type": "json_object"})     # ask Groq for a JSON object back