from pathlib import Path
import re


SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt"}


def is_supported_file(path: Path) -> bool:
    return path.is_file() and path.suffix.lower() in SUPPORTED_EXTENSIONS


def list_supported_files(directory: Path) -> list[Path]:
    if not directory.exists():
        return []

    files = [p for p in directory.iterdir() if is_supported_file(p)]
    return sorted(files, key=lambda p: p.name.lower())


def extract_text_from_section(
    text: str,
    start_patterns: list[str],
    end_patterns: list[str] | None = None,
) -> str:
    start_index = None

    for pattern in start_patterns:
        match = re.search(pattern, text, flags=re.IGNORECASE | re.MULTILINE)
        if match:
            start_index = match.start()
            break

    if start_index is None:
        return text

    sliced = text[start_index:]

    if end_patterns:
        end_index = None
        for pattern in end_patterns:
            match = re.search(pattern, sliced, flags=re.IGNORECASE | re.MULTILINE)
            if match:
                end_index = match.start()
                break

        if end_index is not None and end_index > 0:
            sliced = sliced[:end_index]

    return sliced.strip()