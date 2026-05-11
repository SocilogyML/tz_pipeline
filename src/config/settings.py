from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    aitunnel_api_key: str
    aitunnel_base_url: str = "https://api.aitunnel.ru/v1/"
    aitunnel_model: str = "gpt-5-4-mini"
    aitunnel_reasoning_model: str = "o3-pro"
    aitunnel_embedding_model: str = "text-embedding-3-large"
    aitunnel_embedding_fallback: str = "text-embedding-v4"
    aitunnel_rerank_model: str = "rerank-4-fast"
    aitunnel_web_search_model: str = "gpt-5-4-mini"


settings = Settings()