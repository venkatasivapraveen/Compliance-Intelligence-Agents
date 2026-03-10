"""Application configuration utilities."""

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Central application settings loaded from environment variables."""

    environment: str = Field(default="development", alias="ENVIRONMENT")
    llm_provider: str = Field(default="google", alias="LLM_PROVIDER")
    google_api_key: str = Field(default="", alias="GOOGLE_API_KEY")
    google_model: str = Field(default="gemini-2.5-flash", alias="GOOGLE_MODEL")
    grok_api_key: str = Field(default="", alias="GROK_API_KEY")
    grok_model: str = Field(default="grok-beta", alias="GROK_MODEL")
    vector_store_dir: Path = Field(default=Path("app/data/vector_store"), alias="VECTOR_STORE_DIR")
    data_dir: Path = Field(default=Path("app/data"), alias="DATA_DIR")

    class Config:
        env_file = ".env"
        extra = "ignore"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return a cached Settings instance."""

    return Settings()


settings = get_settings()
