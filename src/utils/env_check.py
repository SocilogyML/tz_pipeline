from src.config.settings import settings


def main() -> None:
    print("AITUNNEL_BASE_URL =", settings.aitunnel_base_url)
    print("AITUNNEL_MODEL =", settings.aitunnel_model)
    print("AITUNNEL_REASONING_MODEL =", settings.aitunnel_reasoning_model)
    print("AITUNNEL_EMBEDDING_MODEL =", settings.aitunnel_embedding_model)
    print("AITUNNEL_RERANK_MODEL =", settings.aitunnel_rerank_model)

    key = settings.aitunnel_api_key
    masked = key[:12] + "..." if len(key) > 12 else "***"
    print("AITUNNEL_API_KEY =", masked)


if __name__ == "__main__":
    main()