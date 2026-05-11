from src.export.xlsx_writer import (
    COVERAGE_ALL_PATH,
    COVERAGE_EXPORT_READY_PATH,
    COVERAGE_MATRIX_XLSX_PATH,
    write_coverage_matrix_xlsx,
)


def main() -> None:
    output_path = write_coverage_matrix_xlsx(
        export_ready_path=COVERAGE_EXPORT_READY_PATH,
        coverage_all_path=COVERAGE_ALL_PATH,
        output_path=COVERAGE_MATRIX_XLSX_PATH,
    )
    print(f"Saved coverage matrix Excel: {output_path}")


if __name__ == "__main__":
    main()
