import json

from src.classification.coverage_classifier import classify_coverage
from src.retrieval.reranker import rerank_documents
from src.retrieval.retriever import load_product_chunks, load_ready_requirements, retrieve_lexical
from src.utils.paths import OUTPUT_DIR


COVERAGE_TEST_RESULT_PATH = OUTPUT_DIR / "coverage_test_result.json"


def select_requirement() -> dict:
    requirements = load_ready_requirements()
    for requirement in requirements:
        if "УКЭП/УНЭП/ПЭП" in requirement["requirement_text"]:
            return requirement
    raise ValueError("Test requirement was not found")


def run_test() -> dict:
    requirement = select_requirement()
    chunks = load_product_chunks()
    lexical_candidates = retrieve_lexical(requirement["requirement_text"], chunks, top_k=10)
    reranked_candidates = rerank_documents(requirement["requirement_text"], lexical_candidates, top_n=5)
    result = classify_coverage(requirement, reranked_candidates)

    COVERAGE_TEST_RESULT_PATH.write_text(
        json.dumps(result, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return result


def main() -> None:
    result = run_test()
    print(f"Saved coverage test result: {COVERAGE_TEST_RESULT_PATH}")
    print(f"Requirement: {result['requirement_id']}")
    print(f"Coverage: {result['coverage']}")
    print(f"Evidence count: {len(result.get('evidence', []))}")


if __name__ == "__main__":
    main()
