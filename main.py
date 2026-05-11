from src.ingestion.loaders import parse_and_save_documents, validate_input_files
from src.utils.logging_utils import setup_logger
from src.utils.paths import LOGS_DIR, ensure_directories


def main() -> None:
    ensure_directories()
    logger = setup_logger(LOGS_DIR / "pipeline.log")

    logger.info("Запуск проекта tz_pipeline")
    logger.info("Проверяем входные документы...")

    tz_files, product_files = validate_input_files()

    logger.info("Найдено файлов ТЗ: %s", len(tz_files))
    for path in tz_files:
        logger.info("TZ: %s", path.name)

    logger.info("Найдено продуктовых файлов: %s", len(product_files))
    for path in product_files:
        logger.info("PRODUCT: %s", path.name)

    logger.info("Начинаем парсинг ТЗ...")
    parsed_tz = parse_and_save_documents(tz_files)
    for item in parsed_tz:
        logger.info(
            "PARSED TZ: %s | symbols=%s | saved=%s",
            item["source_name"],
            item["char_count"],
            item["parsed_path"],
        )

    logger.info("Начинаем парсинг продуктовых документов...")
    parsed_products = parse_and_save_documents(product_files)
    for item in parsed_products:
        logger.info(
            "PARSED PRODUCT: %s | symbols=%s | saved=%s",
            item["source_name"],
            item["char_count"],
            item["parsed_path"],
        )

    logger.info("Парсинг документов завершён успешно.")


if __name__ == "__main__":
    main()