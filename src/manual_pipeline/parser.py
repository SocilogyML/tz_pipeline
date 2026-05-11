import json
from pathlib import Path

from src.manual_pipeline.normalizer import NORMALIZED_MANUAL_REQUIREMENTS_PATH
from src.utils.paths import PROJECT_ROOT


MANUAL_OUTPUT_DIR = PROJECT_ROOT / "data" / "output" / "manual_pipeline"
MANUAL_REQUIREMENTS_READY_PATH = MANUAL_OUTPUT_DIR / "manual_requirements_ready.json"


def parse_normalized_manual_requirements_text(text: str) -> list[dict]:
    requirements: list[dict] = []
    current_section = "UNKNOWN"
    pending_requirement: dict | None = None

    def flush_pending() -> None:
        nonlocal pending_requirement
        if pending_requirement is None:
            return
        requirement_text = " ".join(pending_requirement["requirement_text"].split())
        if requirement_text:
            requirements.append(
                {
                    "requirement_id": len(requirements) + 1,
                    "section": pending_requirement["section"] or "UNKNOWN",
                    "requirement_text": requirement_text,
                }
            )
        pending_requirement = None

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue

        if line.startswith("SECTION:"):
            flush_pending()
            section = line.removeprefix("SECTION:").strip()
            current_section = section or "UNKNOWN"
            continue

        if line.startswith("REQ:"):
            flush_pending()
            requirement_text = line.removeprefix("REQ:").strip()
            pending_requirement = {
                "section": current_section,
                "requirement_text": requirement_text,
            }
            continue

        if pending_requirement is not None:
            pending_requirement["requirement_text"] += f" {line}"

    flush_pending()
    return requirements


def parse_normalized_manual_requirements_file(
    input_path: Path = NORMALIZED_MANUAL_REQUIREMENTS_PATH,
    output_path: Path = MANUAL_REQUIREMENTS_READY_PATH,
) -> Path:
    if not input_path.exists():
        raise FileNotFoundError(f"Normalized manual requirements file not found: {input_path}")

    text = input_path.read_text(encoding="utf-8")
    requirements = parse_normalized_manual_requirements_text(text)
    if not requirements:
        raise ValueError(f"No manual requirements parsed from: {input_path}")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(requirements, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return output_path


def load_manual_requirements_ready(path: Path = MANUAL_REQUIREMENTS_READY_PATH) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8"))
