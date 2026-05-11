import json
from collections import Counter
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

from src.manual_pipeline.run_manual_full_coverage_batch import (
    MANUAL_COVERAGE_ALL_PATH,
    MANUAL_EXPORT_READY_PATH,
)


MANUAL_COVERAGE_MATRIX_XLSX_PATH = (
    MANUAL_COVERAGE_ALL_PATH.parent / "manual_coverage_matrix.xlsx"
)

MANUAL_COVERAGE_HEADERS = [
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


def load_json(path: Path) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8"))


def stringify_sources(value: object) -> str:
    if isinstance(value, list):
        return "; ".join(str(item) for item in value if item)
    if value is None:
        return ""
    return str(value)


def top_rerank_score(full_record: dict | None) -> float:
    if not full_record:
        return 0.0
    scores = [
        candidate.get("rerank_score") or 0.0
        for candidate in full_record.get("reranked_candidates", [])
    ]
    return max(scores) if scores else 0.0


def needs_manual_review(export_record: dict, full_record: dict | None, evidence_count: int) -> str:
    coverage = export_record.get("coverage")
    if full_record and full_record.get("error"):
        return "yes"
    if coverage in {"partial", "none"}:
        return "yes"
    if evidence_count < 2:
        return "yes"
    if coverage == "full" and top_rerank_score(full_record) < 0.5:
        return "yes"
    return "no"


def build_matrix_rows(export_records: list[dict], full_records: list[dict]) -> list[dict]:
    full_by_id = {item.get("requirement_id"): item for item in full_records}
    rows: list[dict] = []

    for record in sorted(export_records, key=lambda item: item.get("requirement_id", 10**9)):
        full_record = full_by_id.get(record.get("requirement_id"))
        evidence_count = len(full_record.get("evidence", [])) if full_record else 0
        rows.append(
            {
                "requirement_id": record.get("requirement_id"),
                "section": record.get("section", ""),
                "requirement_text": record.get("requirement_text", ""),
                "coverage": record.get("coverage", ""),
                "reasoning_summary": record.get("reasoning_summary", ""),
                "evidence_summary": record.get("evidence_summary", ""),
                "source_documents": stringify_sources(record.get("source_documents")),
                "manual_review_needed": needs_manual_review(record, full_record, evidence_count),
                "notes": "",
            }
        )

    return rows


def write_header(row) -> None:
    for cell in row:
        cell.font = Font(bold=True)
        cell.fill = HEADER_FILL
        cell.alignment = Alignment(vertical="top", wrap_text=True)


def style_coverage_matrix(ws, rows_count: int) -> None:
    write_header(ws[1])
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:I{rows_count + 1}"

    widths = {
        "A": 15,
        "B": 34,
        "C": 75,
        "D": 14,
        "E": 75,
        "F": 85,
        "G": 42,
        "H": 22,
        "I": 36,
    }
    for column, width in widths.items():
        ws.column_dimensions[column].width = width

    for row in ws.iter_rows(min_row=2, max_row=rows_count + 1):
        coverage = row[3].value
        fill = COVERAGE_FILL.get(coverage)
        if fill:
            row[3].fill = fill
        for cell in row:
            cell.alignment = Alignment(vertical="top", wrap_text=True)


def write_summary_sheet(wb: Workbook, matrix_rows: list[dict]) -> None:
    ws = wb.create_sheet("summary")
    coverage_counts = Counter(row["coverage"] for row in matrix_rows)
    review_count = sum(1 for row in matrix_rows if row["manual_review_needed"] == "yes")
    source_counts: Counter[str] = Counter()

    for row in matrix_rows:
        for source in row["source_documents"].split("; "):
            if source:
                source_counts[source] += 1

    export_timestamp = datetime.now(ZoneInfo("Europe/Moscow")).isoformat(timespec="seconds")
    summary_rows = [
        ("metric", "value"),
        ("total_requirements", len(matrix_rows)),
        ("full_count", coverage_counts.get("full", 0)),
        ("partial_count", coverage_counts.get("partial", 0)),
        ("none_count", coverage_counts.get("none", 0)),
        ("manual_review_needed_count", review_count),
        ("top_source_documents", "; ".join(f"{name}: {count}" for name, count in source_counts.most_common(5))),
        ("export_timestamp", export_timestamp),
    ]

    for row in summary_rows:
        ws.append(row)

    write_header(ws[1])
    ws.column_dimensions["A"].width = 34
    ws.column_dimensions["B"].width = 110
    for row in ws.iter_rows(min_row=2, max_row=len(summary_rows)):
        row[0].fill = SUMMARY_FILL
        for cell in row:
            cell.alignment = Alignment(vertical="top", wrap_text=True)


def write_manual_coverage_matrix_xlsx(
    export_ready_path: Path = MANUAL_EXPORT_READY_PATH,
    coverage_all_path: Path = MANUAL_COVERAGE_ALL_PATH,
    output_path: Path = MANUAL_COVERAGE_MATRIX_XLSX_PATH,
) -> Path:
    export_records = load_json(export_ready_path)
    full_records = load_json(coverage_all_path)
    matrix_rows = build_matrix_rows(export_records, full_records)

    wb = Workbook()
    ws = wb.active
    ws.title = "coverage_matrix"
    ws.append(MANUAL_COVERAGE_HEADERS)

    for row in matrix_rows:
        ws.append([row[header] for header in MANUAL_COVERAGE_HEADERS])

    style_coverage_matrix(ws, len(matrix_rows))
    write_summary_sheet(wb, matrix_rows)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(output_path)
    return output_path


def main() -> None:
    output_path = write_manual_coverage_matrix_xlsx()
    print(f"Saved manual coverage matrix: {output_path}")


if __name__ == "__main__":
    main()
