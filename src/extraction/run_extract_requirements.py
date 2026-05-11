import json

from src.extraction.requirements_extractor import extract_requirements_from_text
from src.ingestion.chunkers import split_text_into_chunks
from src.utils.file_utils import extract_text_from_section
from src.utils.paths import OUTPUT_DIR, PARSED_DIR


def main() -> None:
    print("START run_extract_requirements")

    tz_path = PARSED_DIR / "ТЗ к внедрению КЭДО НСПК 1.11.txt"
    print("TZ PATH =", tz_path)

    if not tz_path.exists():
        raise FileNotFoundError(f"Файл не найден: {tz_path}")

    full_text = tz_path.read_text(encoding="utf-8")
    print("FULL TEXT LENGTH =", len(full_text))

    requirements_text = extract_text_from_section(
        full_text,
        start_patterns=[
            r"^\s*4\.\s*Требования к Системе",
            r"^\s*4\.\s*Требования к системе",
        ],
        end_patterns=[
            r"^\s*5\.\s*Состав и содержание услуг",
            r"^\s*5\.\s*Состав и содержание работ",
        ],
    )

    print("REQUIREMENTS TEXT LENGTH =", len(requirements_text))
    print("REQUIREMENTS TEXT PREVIEW =", requirements_text[:500])

    chunks = split_text_into_chunks(requirements_text, max_chars=5000, overlap=500)
    print("CHUNKS COUNT =", len(chunks))

    all_results = []

    for i, chunk in enumerate(chunks, start=1):
        print(f"=== CHUNK {i}/{len(chunks)} ===")
        result = extract_requirements_from_text(chunk)

        all_results.append(
            {
                "chunk_id": i,
                "chunk_text_preview": chunk[:500],
                "result": result,
            }
        )

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    output_path = OUTPUT_DIR / "requirements_extracted_raw.json"
    output_path.write_text(
        json.dumps(all_results, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print("SAVED TO =", output_path)
    print("DONE")


if __name__ == "__main__":
    main()