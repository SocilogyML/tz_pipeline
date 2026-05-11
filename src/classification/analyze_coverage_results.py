import json
from collections import Counter

from src.utils.paths import OUTPUT_DIR


COVERAGE_ALL_PATH = OUTPUT_DIR / "coverage_all_requirements.json"


def load_results() -> list[dict]:
    return json.loads(COVERAGE_ALL_PATH.read_text(encoding="utf-8"))


def analyze_results(results: list[dict]) -> dict:
    coverage_counts = Counter(item.get("coverage", "none") for item in results)
    error_records = [item for item in results if item.get("error")]
    empty_reasoning = [
        item.get("requirement_id")
        for item in results
        if not (item.get("reasoning_summary") or "").strip()
    ]
    empty_evidence_for_positive = [
        item.get("requirement_id")
        for item in results
        if item.get("coverage") in {"full", "partial"} and not item.get("evidence")
    ]

    source_counts: Counter[str] = Counter()
    for item in results:
        for evidence in item.get("evidence", []):
            source_name = evidence.get("source_name")
            if source_name:
                source_counts[source_name] += 1

    manual_review_candidates = []
    for item in results:
        reason = None
        if item.get("error"):
            reason = "error"
        elif not (item.get("reasoning_summary") or "").strip():
            reason = "empty_reasoning_summary"
        elif item.get("coverage") in {"full", "partial"} and not item.get("evidence"):
            reason = "positive_coverage_without_evidence"
        elif item.get("coverage") == "none":
            reason = "none_coverage"
        elif item.get("coverage") == "full":
            scores = [
                candidate.get("rerank_score") or 0
                for candidate in item.get("reranked_candidates", [])
            ]
            if scores and max(scores) < 0.5:
                reason = "full_with_low_rerank_score"

        if reason:
            manual_review_candidates.append(
                {
                    "requirement_id": item.get("requirement_id"),
                    "coverage": item.get("coverage"),
                    "reason": reason,
                    "section": item.get("section"),
                }
            )

    return {
        "total": len(results),
        "coverage_counts": dict(coverage_counts),
        "errors": len(error_records),
        "error_requirement_ids": [item.get("requirement_id") for item in error_records],
        "empty_reasoning_summary": len(empty_reasoning),
        "empty_reasoning_requirement_ids": empty_reasoning,
        "empty_evidence_for_full_partial": len(empty_evidence_for_positive),
        "empty_evidence_requirement_ids": empty_evidence_for_positive,
        "top_evidence_sources": source_counts.most_common(),
        "manual_review_candidates": manual_review_candidates,
    }


def main() -> None:
    summary = analyze_results(load_results())
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
