from src.manual_pipeline.normalizer import NORMALIZED_MANUAL_REQUIREMENTS_PATH
from src.manual_pipeline.parser import (
    MANUAL_REQUIREMENTS_READY_PATH,
    load_manual_requirements_ready,
    parse_normalized_manual_requirements_file,
)


def main() -> None:
    output_path = parse_normalized_manual_requirements_file(
        input_path=NORMALIZED_MANUAL_REQUIREMENTS_PATH,
        output_path=MANUAL_REQUIREMENTS_READY_PATH,
    )
    requirements = load_manual_requirements_ready(output_path)
    print(f"Normalized manual input: {NORMALIZED_MANUAL_REQUIREMENTS_PATH}")
    print(f"Saved manual ready requirements: {output_path}")
    print(f"Parsed requirements: {len(requirements)}")


if __name__ == "__main__":
    main()
