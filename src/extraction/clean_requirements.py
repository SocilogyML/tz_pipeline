import json
import re
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
OUTPUT_DIR = PROJECT_ROOT / "data" / "output"


def normalize_spaces(text: str) -> str:
    text = text.replace("\u00a0", " ")
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def normalize_section(section: str | None) -> str | None:
    if section is None:
        return None

    section = normalize_spaces(section)

    section_replacements = {
        "нтейнеризация": "Контейнеризация",
    }

    if section.startswith("Архитектурное решение не должно предполагать"):
        return "Архитектурные требования"

    return section_replacements.get(section, section)


def normalize_requirement_text(text: str) -> str:
    text = normalize_spaces(text)
    replacements = {
        "выгрузк:": "выгрузку:",
        "уведомлени,": "уведомления,",
        "нагрузка, ,": "нагрузка,",
    }

    for old, new in replacements.items():
        text = text.replace(old, new)

    if text and text[-1] not in ".;:!?»)”]":
        text = f"{text}."

    return text


def canonicalize(text: str) -> str:
    text = normalize_spaces(text)
    text = text.replace("ё", "е")
    text = text.lower()
    text = re.sub(r"[^\wа-яА-Я0-9]+", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def is_bad_section(section: str | None) -> bool:
    if section is None:
        return True

    s = section.lower().strip()

    bad_parts = [
        "задачи внедрения",
        "обучение и поддержка пользователей",
        "внедрение системы",
        "описание компонент системы",
        "интеграционные потоки",
        "нотации",
        "лист регистрации изменений",
        "реестр компонент системы",
        "2",
        "4",
        "1.01",
        "1.04",
        "1.06",
        "1.07",
        "1.08",
        "1.09",
        "1.10",
    ]

    return any(part == s or part in s for part in bad_parts)


def is_garbage_requirement(text: str) -> bool:
    low = text.lower().strip()
    low_without_punctuation = low.rstrip(".;:!?»)”]")

    garbage_patterns = [
        "удален",
        "удалено",
        "скорректирован",
        "скорректированы",
        "дополнен раздел",
        "внесены правки",
        "лист регистрации изменений",
        "подписан акт",
        "подписан протокол",
        "проведено обучение",
        "система функционирует без критических сбоев",
        "обработаны запросы пользователей",
        "произведены технические консультации",
        "время реакции на инцидент",
        "документ составлен",
        "г. москва",
        "краткое наименование",
        "наименование организации-заказчика",
        "первые 5 документов успешно отправлены",
    ]

    if any(p in low for p in garbage_patterns):
        return True

    if len(low) < 30:
        return True

    if low_without_punctuation.endswith(":"):
        return True

    if low_without_punctuation.endswith("с"):
        return True

    if low_without_punctuation.endswith("работ"):
        return True

    if low_without_punctuation.endswith("исп"):
        return True

    return False


def is_truncated_requirement(text: str) -> bool:
    low = text.lower().strip().rstrip(".;:!?»)”]")

    truncated_suffixes = [
        " с",
        " для",
        " без",
        " при",
        " по",
        " и",
        " или",
    ]

    return any(low.endswith(suffix) for suffix in truncated_suffixes)


def near_duplicate(a: str, b: str) -> bool:
    a_norm = canonicalize(a)
    b_norm = canonicalize(b)

    if a_norm == b_norm:
        return True

    if a_norm in b_norm or b_norm in a_norm:
        shorter = min(len(a_norm), len(b_norm))
        longer = max(len(a_norm), len(b_norm))
        if shorter / max(longer, 1) > 0.72:
            return True

    return False


def main() -> None:
    input_path = OUTPUT_DIR / "requirements_extracted_raw.json"
    clean_output_path = OUTPUT_DIR / "requirements_clean.json"
    ready_output_path = OUTPUT_DIR / "requirements_ready.json"

    if not input_path.exists():
        raise FileNotFoundError(f"Файл не найден: {input_path}")

    data = json.loads(input_path.read_text(encoding="utf-8"))

    flat_items = []

    for chunk in data:
        chunk_id = chunk.get("chunk_id")
        result = chunk.get("result", {})
        items = result.get("items", [])

        for item in items:
            section = normalize_section(item.get("section"))
            requirement_text = normalize_requirement_text(item.get("requirement_text", ""))

            if is_bad_section(section):
                continue

            if is_garbage_requirement(requirement_text):
                continue

            if is_truncated_requirement(requirement_text):
                continue

            flat_items.append(
                {
                    "chunk_id": chunk_id,
                    "section": section,
                    "requirement_text": requirement_text,
                }
            )

    clean_items: list[dict] = []

    for item in flat_items:
        duplicate_found = False

        for existing in clean_items:
            if near_duplicate(item["requirement_text"], existing["requirement_text"]):
                duplicate_found = True
                break

        if duplicate_found:
            continue

        clean_items.append(
            {
                "requirement_id": len(clean_items) + 1,
                "chunk_id": item["chunk_id"],
                "section": item["section"],
                "requirement_text": item["requirement_text"],
            }
        )

    clean_output_path.write_text(
        json.dumps(clean_items, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    ready_output_path.write_text(
        json.dumps(clean_items, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print(f"Saved clean requirements: {clean_output_path}")
    print(f"Total clean requirements: {len(clean_items)}")
    print(f"Saved ready requirements: {ready_output_path}")
    print(f"Total ready requirements: {len(clean_items)}")


if __name__ == "__main__":
    main()
