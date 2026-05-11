import json

from src.config.settings import settings
from src.utils.aitunnel_client import get_openai_client


def main() -> None:
    client = get_openai_client()

    response = client.chat.completions.create(
        model=settings.aitunnel_model,
        messages=[
            {
                "role": "system",
                "content": (
                    "Ты помощник по анализу требований. "
                    "Верни строго JSON-объект без пояснений."
                ),
            },
            {
                "role": "user",
                "content": (
                    'Верни JSON вида: '
                    '{"status":"ok","task":"tz_pipeline_test","ready":true}'
                ),
            },
        ],
        temperature=0,
        response_format={"type": "json_object"},
    )

    content = response.choices[0].message.content
    data = json.loads(content)

    print("RAW =", content)
    print("PARSED =", data)


if __name__ == "__main__":
    main()