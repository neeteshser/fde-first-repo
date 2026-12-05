import json
import os
from abc import ABC, abstractmethod
from typing import Optional

import requests


class LLMConnector(ABC):
    @abstractmethod
    def get_response(self, prompt: str) -> str:
        """Send a prompt and return the model's reply as text."""


class OllamaConnector(LLMConnector):
    """Local model through Ollama's native chat API."""

    def __init__(self, model: str = "llama3.2", base_url: str = "http://localhost:11434"):
        self.model = model
        self.base_url = base_url

    def get_response(self, prompt: str) -> str:
        response = requests.post(
            f"{self.base_url}/api/chat",
            json={
                "model": self.model,
                "messages": [{"role": "user", "content": prompt}],
                "stream": False,
                "format": "json",  # ask Ollama to constrain the output to valid JSON
                "options": {"temperature": 0},
            },
            timeout=120,
        )
        response.raise_for_status()
        return response.json()["message"]["content"]


class OpenAIConnector(LLMConnector):
    """Any OpenAI-compatible chat completions endpoint (needs OPENAI_API_KEY)."""

    def __init__(self, model: str = "gpt-4o-mini", base_url: str = "https://api.openai.com/v1"):
        self.model = model
        self.base_url = base_url
        self.api_key = os.environ.get("OPENAI_API_KEY", "")

    def get_response(self, prompt: str) -> str:
        response = requests.post(
            f"{self.base_url}/chat/completions",
            headers={"Authorization": f"Bearer {self.api_key}"},
            json={
                "model": self.model,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0,
                "response_format": {"type": "json_object"},
            },
            timeout=60,
        )
        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"]


CONNECTORS = {
    "ollama": OllamaConnector,
    "openai": OpenAIConnector,
}


class LLMWrapper:
    def __init__(self, provider: str):
        if provider not in CONNECTORS:
            raise ValueError(f"Unknown provider {provider!r}; choose from {list(CONNECTORS)}")
        self.connector = CONNECTORS[provider]()

    def get_response(self, prompt: str) -> str:
        return self.connector.get_response(prompt)

    def validate_response(self, text: str, required_keys: list) -> Optional[dict]:
        """Return the parsed JSON if it is an object with all required keys, else None."""
        try:
            data = json.loads(text)
        except json.JSONDecodeError:
            return None
        if not isinstance(data, dict) or any(key not in data for key in required_keys):
            return None
        return data

    def retry(self, prompt: str, required_keys: list, max_retries: int = 3) -> Optional[dict]:
        for attempt in range(1, max_retries + 1):
            try:
                text = self.get_response(prompt)
            except requests.RequestException as error:
                print(f"attempt {attempt}: request failed: {error}")
                continue
            data = self.validate_response(text, required_keys)
            if data is not None:
                return data
            print(f"attempt {attempt}: invalid response: {text!r}")
        return None


if __name__ == "__main__":
    wrapper = LLMWrapper("ollama")
    prompt = (
        "Classify this customer message. Reply with JSON only, using exactly these keys: "
        '"sentiment" (positive, neutral or negative) and "summary" (one short sentence).\n\n'
        "Message: My order arrived two weeks late and the box was damaged."
    )
    result = wrapper.retry(prompt, required_keys=["sentiment", "summary"])
    print(result)
