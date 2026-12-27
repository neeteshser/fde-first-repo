"""All settings come from environment variables. Nothing secret is written in code or baked into the image."""
from typing import Literal

from pydantic import Field, SecretStr, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # local runs read .env; in Docker there is no .env file, values come from --env-file / -e
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: Literal["dev", "prod"] = "dev"
    groq_api_key: SecretStr = Field(min_length=1)   # required, not empty, prints as '**********'
    llm_model: str = "openai/gpt-oss-20b"
    llm_timeout: int = 25                        # seconds, HTTP timeout of one LLM call
    llm_rate_limit_per_min: int = 20
    cache_ttl_seconds: int = 3600
    max_request_chars: int = 1000
    pdf_path: str = "search_guide.pdf"
    embed_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"

    @property
    def is_dev(self):
        return self.app_env == "dev"

    def public(self):
        """Settings that are safe to show: everything except secrets."""
        return self.model_dump(exclude={"groq_api_key"})


try:
    settings = Settings()
except ValidationError as e:
    names = [str(err["loc"][0]).upper() for err in e.errors()]   # names only, never values
    raise SystemExit(f"Config error: missing or invalid {names}. Pass them with --env-file or -e.") from None
