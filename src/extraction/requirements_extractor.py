import json
from pathlib import Path

from src.config.settings import settings
from src.utils.aitunnel_client import get_openai_client


def extract_requirements_from_text(text: str) -> dict:
    client = get_openai_client()

    prompt = f"""
Извлеки только ЯВНЫЕ ФУНКЦИОНАЛЬНЫЕ И ТЕХНИЧЕСКИЕ ТРЕБОВАНИЯ из фрагмента ТЗ.

Что считать требованием:
- формулировки со словами "должен", "должна", "должны", "должно"
- формулировки "требуется", "необходимо обеспечить", "должен быть предусмотрен"
- пункты, которые явно описывают обязательную функцию, поведение, интерфейс, интеграцию, формат, контроль, хранение, безопасность, маршрут, статус, выгрузку, подпись, уведомление

Что НЕ считать требованием:
- цели проекта
- назначение системы
- преимущества
- ожидаемые эффекты
- описание компании
- общие вводные фразы
- формулировки вида "снижение затрат", "сокращение времени", "быстрый доступ", если это не требование к функции системы

Правила:
1. Извлекай только требования.
2. Не добавляй требования от себя.
3. Не объединяй несколько разных требований в одно, если они явно разделены.
4. Если в фрагменте нет явных требований, верни пустой массив items.
5. Верни строго JSON.
6. Формат JSON:
{{
  "items": [
    {{
      "requirement_id": 1,
      "section": "4.1.1",
      "requirement_text": "..."
    }}
  ]
}}

Фрагмент ТЗ:
{text}
""".strip()

    response = client.chat.completions.create(
        model=settings.aitunnel_model,
        messages=[
            {
                "role": "system",
                "content": (
                    "Ты эксперт по анализу технических заданий. "
                    "Извлекай только явные требования к системе. "
                    "Возвращай строго JSON без пояснений."
                ),
            },
            {
                "role": "user",
                "content": prompt,
            },
        ],
        temperature=0,
        response_format={"type": "json_object"},
    )

    content = response.choices[0].message.content
    return json.loads(content)


def extract_requirements_from_file(path: Path, max_chars: int = 12000) -> dict:
    text = path.read_text(encoding="utf-8")
    text = text[:max_chars]
    return extract_requirements_from_text(text)