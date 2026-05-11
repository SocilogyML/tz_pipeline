from src.config.settings import settings
from src.utils.aitunnel_client import get_openai_client


def main() -> None:
    client = get_openai_client()

    response = client.chat.completions.create(
        model=settings.aitunnel_model,
        messages=[
            {
                "role": "system",
                "content": "Ты помощник по анализу технических документов. Отвечай кратко.",
            },
            {
                "role": "user",
                "content": "Напиши только слово OK, если соединение с моделью работает.",
            },
        ],
        temperature=0,
    )

    text = response.choices[0].message.content
    print("MODEL =", settings.aitunnel_model)
    print("RESPONSE =", text)


if __name__ == "__main__":
    main()