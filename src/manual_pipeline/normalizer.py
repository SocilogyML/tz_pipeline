from pathlib import Path
import re

from src.config.settings import settings
from src.utils.aitunnel_client import get_openai_client
from src.utils.paths import PROJECT_ROOT


MANUAL_INPUT_DIR = PROJECT_ROOT / "data" / "input" / "manual_requirements"
RAW_MANUAL_REQUIREMENTS_PATH = MANUAL_INPUT_DIR / "raw_manual_requirements.txt"
NORMALIZED_MANUAL_REQUIREMENTS_PATH = MANUAL_INPUT_DIR / "manual_requirements_normalized.txt"


def _strip_markdown_fences(text: str) -> str:
    text = text.strip()
    text = re.sub(r"^```(?:text)?\s*", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\s*```$", "", text)
    return text.strip()


def _normalize_llm_output(text: str) -> str:
    text = _strip_markdown_fences(text)
    lines: list[str] = []

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            if lines and lines[-1] != "":
                lines.append("")
            continue

        if line.startswith("SECTION:") or line.startswith("REQ:"):
            lines.append(line)
        elif lines and lines[-1].startswith("REQ:"):
            lines[-1] = f"{lines[-1]} {line}"

    while lines and lines[-1] == "":
        lines.pop()

    return "\n".join(lines).strip() + "\n"


def build_normalization_prompt(raw_text: str) -> str:
    return f"""
Ты нормализуешь вручную отобранные требования для корпоративной матрицы соответствия.

На входе сырой текст. Он может быть хаотичным: заголовки, номера, списки, переносы строк, фрагменты таблиц.

Твоя задача:
- извлечь только явные требования;
- сохранить каждое отдельное требование отдельной строкой REQ;
- по возможности сохранить секцию исходного текста;
- если секцию определить нельзя, использовать SECTION: UNKNOWN;
- не добавлять требования от себя;
- не выбрасывать явные требования;
- не пересказывать документ;
- не делать summary;
- не объединять разные требования в одно абстрактное требование;
- не добавлять markdown, комментарии, пояснения или нумерацию.

Строгий формат ответа:

SECTION: 4.1.1
REQ: Система должна обеспечивать ...
REQ: Система должна обеспечивать ...

SECTION: 4.1.2
REQ: ЛК работника должен ...

Правила:
1. Строка SECTION всегда начинается с "SECTION:".
2. Строка требования всегда начинается с "REQ:".
3. После SECTION может быть одна или несколько строк REQ.
4. Если в исходном тексте есть вводная фраза вроде "Система должна обеспечивать реализацию следующих возможностей", а затем список пунктов, сделай каждый пункт отдельной строкой REQ, сохранив смысл вводной фразы.
5. Не включай в ответ исходный сырой текст целиком.
6. Не включай пустые секции без REQ.

Сырой текст:
{raw_text}
""".strip()


def normalize_manual_requirements_text(raw_text: str) -> str:
    client = get_openai_client()
    prompt = build_normalization_prompt(raw_text)

    response = client.chat.completions.create(
        model=settings.aitunnel_model,
        messages=[
            {
                "role": "system",
                "content": (
                    "Ты аналитик требований. Возвращай только нормализованный plain text "
                    "со строками SECTION: и REQ:. Никакого markdown и пояснений."
                ),
            },
            {"role": "user", "content": prompt},
        ],
        temperature=0,
    )

    content = response.choices[0].message.content or ""
    normalized = _normalize_llm_output(content)
    if not normalized.strip():
        raise ValueError("LLM returned no normalized SECTION/REQ lines")
    return normalized


def normalize_manual_requirements_file(
    input_path: Path = RAW_MANUAL_REQUIREMENTS_PATH,
    output_path: Path = NORMALIZED_MANUAL_REQUIREMENTS_PATH,
) -> Path:
    if not input_path.exists():
        raise FileNotFoundError(f"Manual raw input file not found: {input_path}")

    raw_text = input_path.read_text(encoding="utf-8").strip()
    if not raw_text:
        raise ValueError(f"Manual raw input file is empty: {input_path}")

    normalized = normalize_manual_requirements_text(raw_text)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(normalized, encoding="utf-8")
    return output_path
