import json
from collections import Counter
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

from src.utils.paths import PROJECT_ROOT


MANUAL_OUTPUT_DIR = PROJECT_ROOT / "data" / "output" / "manual_pipeline"
MANUAL_COVERAGE_ALL_PATH = MANUAL_OUTPUT_DIR / "manual_coverage_all_requirements.json"
MANUAL_COVERAGE_PREVIEW_XLSX_PATH = MANUAL_OUTPUT_DIR / "manual_coverage_preview.xlsx"

PREVIEW_HEADERS = [
    "requirement_id",
    "section",
    "requirement_text",
    "coverage",
    "reasoning_summary",
    "evidence_summary",
    "source_documents",
    "manual_review_needed",
    "notes",
]

COVERAGE_FILL = {
    "full": PatternFill("solid", fgColor="C6EFCE"),
    "partial": PatternFill("solid", fgColor="FFEB9C"),
    "none": PatternFill("solid", fgColor="FFC7CE"),
}
HEADER_FILL = PatternFill("solid", fgColor="D9EAF7")
SUMMARY_FILL = PatternFill("solid", fgColor="E2F0D9")


def load_json_list(path: Path) -> list[dict]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, list):
        raise ValueError(f"JSON payload is not a list: {path}")
    return payload


def compact_text(text: str, max_chars: int = 260) -> str:
    return " ".join((text or "").split())[:max_chars]


def build_evidence_summary(evidence: list[dict]) -> str:
    parts: list[str] = []
    for item in evidence or []:
        source_name = item.get("source_name") or "unknown source"
        chunk_id = item.get("chunk_id")
        excerpt = compact_text(item.get("quote") or item.get("text_excerpt") or "")
        if excerpt:
            parts.append(f"{source_name}, chunk {chunk_id}: {excerpt}")
        else:
            parts.append(f"{source_name}, chunk {chunk_id}")
    return " | ".join(parts)


def stringify_sources(value: object) -> str:
    if isinstance(value, list):
        return "; ".join(str(item) for item in value if item)
    if value is None:
        return ""
    return str(value)


def top_rerank_score(record: dict) -> float:
    scores = [
        candidate.get("rerank_score") or 0.0
        for candidate in record.get("reranked_candidates", [])
    ]
    return max(scores) if scores else 0.0


def needs_manual_review(record: dict) -> str:
    coverage = record.get("coverage")
    evidence_count = len(record.get("evidence", []))
    if record.get("error"):
        return "yes"
    if coverage in {"partial", "none"}:
        return "yes"
    if evidence_count < 2:
        return "yes"
    if coverage == "full" and top_rerank_score(record) < 0.5:
        return "yes"
    return "no"


def build_preview_rows(records: list[dict]) -> list[dict]:
    rows: list[dict] = []
    for record in sorted(records, key=lambda item: item.get("requirement_id", 10**9)):
        rows.append(
            {
                "requirement_id": record.get("requirement_id"),
                "section": record.get("section", ""),
                "requirement_text": record.get("requirement_text", ""),
                "coverage": record.get("coverage", ""),
                "reasoning_summary": record.get("reasoning_summary", ""),
                "evidence_summary": build_evidence_summary(record.get("evidence", [])),
                "source_documents": stringify_sources(record.get("top_source_names")),
                "manual_review_needed": needs_manual_review(record),
                "notes": "",
            }
        )
    return rows


def write_header(row) -> None:
    for cell in row:
        cell.font = Font(bold=True)
        cell.fill = HEADER_FILL
        cell.alignment = Alignment(vertical="top", wrap_text=True)


def style_preview_sheet(ws, rows_count: int) -> None:
    write_header(ws[1])
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:I{rows_count + 1}"

    widths = {
        "A": 15,
        "B": 24,
        "C": 78,
        "D": 14,
        "E": 78,
        "F": 88,
        "G": 46,
        "H": 22,
        "I": 36,
    }
    for column, width in widths.items():
        ws.column_dimensions[column].width = width

    for row in ws.iter_rows(min_row=2, max_row=rows_count + 1):
        fill = COVERAGE_FILL.get(row[3].value)
        if fill:
            row[3].fill = fill
        for cell in row:
            cell.alignment = Alignment(vertical="top", wrap_text=True)


def write_summary_sheet(wb: Workbook, rows: list[dict], records: list[dict]) -> None:
    ws = wb.create_sheet("summary")
    coverage_counts = Counter(row["coverage"] for row in rows)
    errors_count = sum(1 for record in records if record.get("error"))
    export_timestamp = datetime.now(ZoneInfo("Europe/Moscow")).isoformat(timespec="seconds")

    summary_rows = [
        ("metric", "value"),
        ("processed_requirements_count", len(rows)),
        ("full_count", coverage_counts.get("full", 0)),
        ("partial_count", coverage_counts.get("partial", 0)),
        ("none_count", coverage_counts.get("none", 0)),
        ("errors_count", errors_count),
        ("export_timestamp", export_timestamp),
    ]

    for row in summary_rows:
        ws.append(row)

    write_header(ws[1])
    ws.column_dimensions["A"].width = 34
    ws.column_dimensions["B"].width = 80
    for row in ws.iter_rows(min_row=2, max_row=len(summary_rows)):
        row[0].fill = SUMMARY_FILL
        for cell in row:
            cell.alignment = Alignment(vertical="top", wrap_text=True)


def write_manual_coverage_preview_xlsx(
    input_path: Path = MANUAL_COVERAGE_ALL_PATH,
    output_path: Path = MANUAL_COVERAGE_PREVIEW_XLSX_PATH,
) -> Path:
    records = load_json_list(input_path)
    rows = build_preview_rows(records)

    wb = Workbook()
    ws = wb.active
    ws.title = "coverage_preview"
    ws.append(PREVIEW_HEADERS)

    for row in rows:
        ws.append([row[header] for header in PREVIEW_HEADERS])

    style_preview_sheet(ws, len(rows))
    write_summary_sheet(wb, rows, records)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(output_path)
    return output_path


def main() -> None:
    output_path = write_manual_coverage_preview_xlsx()
    print(f"Saved manual coverage preview: {output_path}")


if __name__ == "__main__":
    main()
