from openai import OpenAI

from src.config.settings import settings


def get_openai_client() -> OpenAI:
    return OpenAI(
        api_key=settings.aitunnel_api_key,
        base_url=settings.aitunnel_base_url,
    )
    