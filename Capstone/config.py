"""All settings come from environment variables (or .env locally). No secrets in code."""
from typing import Literal

from pydantic import Field, SecretStr, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: Literal["dev", "prod"] = "dev"
    groq_api_key: SecretStr = Field(min_length=1)
    llm_model: str = "openai/gpt-oss-20b"
    llm_timeout: int = 40                    # seconds for one LLM call
    llm_rate_limit_per_min: int = 20
    knowledge_dir: str = "knowledge"
    embed_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    mcp_timeout: int = 15                    # seconds for one MCP tool call
    session_ttl_minutes: int = 60
    max_sessions: int = 200
    max_requirement_chars: int = 4000
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"

    @property
    def is_dev(self):
        return self.app_env == "dev"


try:
    settings = Settings()
except ValidationError as e:
    names = [str(err["loc"][0]).upper() for err in e.errors()]   # names only, never values
    raise SystemExit(f"Config error: missing or invalid {names}.") from None
