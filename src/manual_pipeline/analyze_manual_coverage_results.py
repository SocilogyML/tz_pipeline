import json
from collections import Counter, defaultdict
from pathlib import Path

from src.manual_pipeline.run_manual_export import (
    MANUAL_COVERAGE_MATRIX_XLSX_PATH,
    build_matrix_rows,
)
from src.manual_pipeline.run_manual_full_coverage_batch import (
    MANUAL_COVERAGE_ALL_PATH,
    MANUAL_EXPORT_READY_PATH,
    atomic_write_json,
)


MANUAL_COVERAGE_ANALYSIS_PATH = (
    MANUAL_COVERAGE_ALL_PATH.parent / "manual_coverage_analysis.json"
)


def load_json(path: Path) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8"))


def collect_evidence_source_names(record: dict) -> list[str]:
    names: list[str] = []
    for item in record.get("evidence", []):
        source_name = item.get("source_name")
        if source_name:
            names.append(source_name)
    if not names:
        names.extend(record.get("top_source_names", []) or [])
    return names


def analyze_manual_coverage_results() -> dict:
    full_records = load_json(MANUAL_COVERAGE_ALL_PATH)
    export_records = load_json(MANUAL_EXPORT_READY_PATH)
    matrix_rows = build_matrix_rows(export_records, full_records)

    coverage_counts = Counter(record.get("coverage") for record in full_records)
    source_counts: Counter[str] = Counter()
    none_by_section: Counter[str] = Counter()
    partial_by_section: Counter[str] = Counter()
    review_by_section: Counter[str] = Counter()
    records_by_id = {record.get("requirement_id"): record for record in full_records}

    for record in full_records:
        for source_name in collect_evidence_source_names(record):
            source_counts[source_name] += 1
        if record.get("coverage") == "none":
            none_by_section[record.get("section") or "UNKNOWN"] += 1
        if record.get("coverage") == "partial":
            partial_by_section[record.get("section") or "UNKNOWN"] += 1

    for row in matrix_rows:
        if row.get("manual_review_needed") == "yes":
            review_by_section[row.get("section") or "UNKNOWN"] += 1

    empty_reasoning = [
        record.get("requirement_id")
        for record in full_records
        if not (record.get("reasoning_summary") or "").strip()
    ]
    empty_evidence_full_partial = [
        record.get("requirement_id")
        for record in full_records
        if record.get("coverage") in {"full", "partial"} and not record.get("evidence")
    ]
    errors = [
        {
            "requirement_id": record.get("requirement_id"),
            "section": record.get("section"),
            "error": record.get("error"),
        }
        for record in full_records
        if record.get("error")
    ]

    review_needed_ids = [
        row.get("requirement_id")
        for row in matrix_rows
        if row.get("manual_review_needed") == "yes"
    ]
    suspicious_full = [
        record.get("requirement_id")
        for record in full_records
        if record.get("coverage") == "full"
        and len(record.get("evidence", [])) < 2
    ]

    by_section: defaultdict[str, Counter] = defaultdict(Counter)
    for record in full_records:
        by_section[record.get("section") or "UNKNOWN"][record.get("coverage")] += 1

    analysis = {
        "input_files": {
            "coverage_all": str(MANUAL_COVERAGE_ALL_PATH),
            "export_ready": str(MANUAL_EXPORT_READY_PATH),
            "xlsx": str(MANUAL_COVERAGE_MATRIX_XLSX_PATH),
        },
        "total_requirements": len(full_records),
        "coverage_counts": {
            "full": coverage_counts.get("full", 0),
            "partial": coverage_counts.get("partial", 0),
            "none": coverage_counts.get("none", 0),
        },
        "error_count": len(errors),
        "errors": errors,
        "empty_reasoning_summary_count": len(empty_reasoning),
        "empty_reasoning_requirement_ids": empty_reasoning[:50],
        "empty_evidence_full_partial_count": len(empty_evidence_full_partial),
        "empty_evidence_full_partial_requirement_ids": empty_evidence_full_partial[:50],
        "manual_review_needed_count": len(review_needed_ids),
        "manual_review_needed_requirement_ids": review_needed_ids[:100],
        "suspicious_full_low_evidence_count": len(suspicious_full),
        "suspicious_full_low_evidence_requirement_ids": suspicious_full[:50],
        "top_source_documents": [
            {"source_document": name, "count": count}
            for name, count in source_counts.most_common(10)
        ],
        "top_none_sections": [
            {"section": section, "count": count}
            for section, count in none_by_section.most_common(10)
        ],
        "top_partial_sections": [
            {"section": section, "count": count}
            for section, count in partial_by_section.most_common(10)
        ],
        "top_manual_review_sections": [
            {"section": section, "count": count}
            for section, count in review_by_section.most_common(10)
        ],
        "coverage_by_section": {
            section: {
                "full": counts.get("full", 0),
                "partial": counts.get("partial", 0),
                "none": counts.get("none", 0),
            }
            for section, counts in sorted(by_section.items())
        },
        "sample_none_requirements": [
            {
                "requirement_id": record.get("requirement_id"),
                "section": record.get("section"),
                "requirement_text": record.get("requirement_text"),
                "reasoning_summary": record.get("reasoning_summary"),
            }
            for record in full_records
            if record.get("coverage") == "none"
        ][:10],
        "sample_partial_requirements": [
            {
                "requirement_id": record.get("requirement_id"),
                "section": record.get("section"),
                "requirement_text": record.get("requirement_text"),
                "reasoning_summary": record.get("reasoning_summary"),
            }
            for record in full_records
            if record.get("coverage") == "partial"
        ][:10],
    }
    atomic_write_json(MANUAL_COVERAGE_ANALYSIS_PATH, analysis)
    return analysis


def main() -> None:
    analysis = analyze_manual_coverage_results()
    print(json.dumps(analysis, ensure_ascii=False, indent=2))
    print(f"Saved manual coverage analysis: {MANUAL_COVERAGE_ANALYSIS_PATH}")


if __name__ == "__main__":
    main()
