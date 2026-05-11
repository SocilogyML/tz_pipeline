from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_DIR = PROJECT_ROOT / "data"
INPUT_DIR = DATA_DIR / "input"
TZ_DIR = INPUT_DIR / "tz"
PRODUCT_DOCS_DIR = INPUT_DIR / "product_docs"

PARSED_DIR = DATA_DIR / "parsed"
CHUNKS_DIR = DATA_DIR / "chunks"
INDEX_DIR = DATA_DIR / "index"
OUTPUT_DIR = DATA_DIR / "output"

LOGS_DIR = PROJECT_ROOT / "logs"


def ensure_directories() -> None:
    for path in [
        DATA_DIR,
        INPUT_DIR,
        TZ_DIR,
        PRODUCT_DOCS_DIR,
        PARSED_DIR,
        CHUNKS_DIR,
        INDEX_DIR,
        OUTPUT_DIR,
        LOGS_DIR,
    ]:
        path.mkdir(parents=True, exist_ok=True)