from pathlib import Path

from src.ingestion.chunkers import normalize_text
from src.ingestion.parsers import read_file
from src.utils.file_utils import list_supported_files
from src.utils.paths import PARSED_DIR, PRODUCT_DOCS_DIR, TZ_DIR


def get_tz_files() -> list[Path]:
    return list_supported_files(TZ_DIR)


def get_product_files() -> list[Path]:
    return list_supported_files(PRODUCT_DOCS_DIR)


def validate_input_files() -> tuple[list[Path], list[Path]]:
    tz_files = get_tz_files()
    product_files = get_product_files()

    if not tz_files:
        raise FileNotFoundError(
            f"В папке ТЗ не найдено ни одного файла: {TZ_DIR}"
        )

    if not product_files:
        raise FileNotFoundError(
            f"В папке product_docs не найдено ни одного файла: {PRODUCT_DOCS_DIR}"
        )

    return tz_files, product_files


def load_document_text(path: Path) -> str:
    raw_text = read_file(path)
    return normalize_text(raw_text)


def save_parsed_text(source_path: Path, text: str) -> Path:
    output_path = PARSED_DIR / f"{source_path.stem}.txt"
    output_path.write_text(text, encoding="utf-8")
    return output_path


def parse_and_save_documents(paths: list[Path]) -> list[dict]:
    results: list[dict] = []

    for path in paths:
        text = load_document_text(path)
        saved_path = save_parsed_text(path, text)

        results.append(
            {
                "source_name": path.name,
                "source_path": str(path),
                "parsed_path": str(saved_path),
                "char_count": len(text),
                "text": text,
            }
        )

    return results