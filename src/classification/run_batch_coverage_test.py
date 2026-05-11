import json
import time
from collections import Counter

from src.classification.coverage_classifier import classify_coverage
from src.retrieval.reranker import rerank_documents
from src.retrieval.retriever import load_product_chunks, load_ready_requirements, retrieve_lexical
from src.utils.paths import OUTPUT_DIR


COVERAGE_BATCH_TEST_PATH = OUTPUT_DIR / "coverage_batch_test.json"
TEST_REQUIREMENT_IDS = [2, 4, 6, 7, 8, 12, 49, 55, 58, 59]


def compact_candidate(candidate: dict, rank: int | None = None) -> dict:
    chunk = candidate["chunk"]
    item = {
        "chunk_id": chunk["chunk_id"],
        "source_name": chunk["source_name"],
        "chunk_index": chunk.get("chunk_index"),
        "char_count": chunk.get("char_count"),
        "text_excerpt": " ".join(chunk["text"].split())[:900],
    }

    if rank is not None:
        item["rank"] = rank
    if "score" in candidate:
        item["lexical_score"] = candidate["score"]
    if "rerank_score" in candidate:
        item["rerank_score"] = candidate["rerank_score"]
        item["original_rank"] = candidate.get("original_rank")
        item["lexical_score"] = candidate.get("lexical_score")
    if "matched_terms" in candidate:
        item["matched_terms"] = candidate["matched_terms"]

    return item


def save_results(results: list[dict]) -> None:
    COVERAGE_BATCH_TEST_PATH.write_text(
        json.dumps(results, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def select_requirements() -> list[dict]:
    requirements = load_ready_requirements()
    by_id = {item["requirement_id"]: item for item in requirements}
    missing_ids = [requirement_id for requirement_id in TEST_REQUIREMENT_IDS if requirement_id not in by_id]
    if missing_ids:
        raise ValueError(f"Requirements not found: {missing_ids}")
    return [by_id[requirement_id] for requirement_id in TEST_REQUIREMENT_IDS]


def process_requirement(requirement: dict, chunks: list[dict]) -> dict:
    lexical_candidates = retrieve_lexical(requirement["requirement_text"], chunks, top_k=10)
    reranked_candidates = rerank_documents(requirement["requirement_text"], lexical_candidates, top_n=5)
    coverage_result = classify_coverage(requirement, reranked_candidates)

    return {
        "requirement_id": requirement["requirement_id"],
        "section": requirement["section"],
        "requirement_text": requirement["requirement_text"],
        "coverage": coverage_result["coverage"],
        "reasoning_summary": coverage_result["reasoning_summary"],
        "evidence": coverage_result["evidence"],
        "retrieval_candidates_before_rerank": [
            compact_candidate(candidate, rank=index)
            for index, candidate in enumerate(lexical_candidates, start=1)
        ],
        "retrieval_candidates_after_rerank": [
            compact_candidate(candidate, rank=candidate["rank"])
            for candidate in reranked_candidates
        ],
    }


def main() -> None:
    chunks = load_product_chunks()
    requirements = select_requirements()
    results: list[dict] = []

    for index, requirement in enumerate(requirements, start=1):
        print(
            f"Processing {index}/{len(requirements)}: "
            f"requirement_id={requirement['requirement_id']}"
        )
        try:
            result = process_requirement(requirement, chunks)
        except Exception as exc:
            result = {
                "requirement_id": requirement["requirement_id"],
                "section": requirement["section"],
                "requirement_text": requirement["requirement_text"],
                "error": repr(exc),
            }
        results.append(result)
        save_results(results)
        time.sleep(0.5)

    coverage_counts = Counter(item.get("coverage", "error") for item in results)
    print(f"Saved batch coverage test: {COVERAGE_BATCH_TEST_PATH}")
    print(f"Processed requirements: {len(results)}")
    print(f"Coverage counts: {dict(coverage_counts)}")


if __name__ == "__main__":
    main()
