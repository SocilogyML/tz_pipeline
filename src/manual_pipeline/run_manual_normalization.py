from src.manual_pipeline.normalizer import (
    NORMALIZED_MANUAL_REQUIREMENTS_PATH,
    RAW_MANUAL_REQUIREMENTS_PATH,
    normalize_manual_requirements_file,
)


def main() -> None:
    output_path = normalize_manual_requirements_file(
        input_path=RAW_MANUAL_REQUIREMENTS_PATH,
        output_path=NORMALIZED_MANUAL_REQUIREMENTS_PATH,
    )
    print(f"Raw manual input: {RAW_MANUAL_REQUIREMENTS_PATH}")
    print(f"Saved normalized manual requirements: {output_path}")


if __name__ == "__main__":
    main()
