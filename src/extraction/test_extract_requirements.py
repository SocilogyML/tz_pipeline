import json

from src.extraction.requirements_extractor import extract_requirements_from_file
from src.utils.paths import PARSED_DIR


def main() -> None:
    path = PARSED_DIR / "ТЗ к внедрению КЭДО НСПК 1.11.txt"
    result = extract_requirements_from_file(path, max_chars=12000)

    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()