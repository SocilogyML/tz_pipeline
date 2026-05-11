import json

from src.retrieval.reranker import rerank_documents
from src.retrieval.retriever import load_product_chunks, load_ready_requirements, retrieve_lexical
from src.utils.paths import OUTPUT_DIR


RETRIEVAL_TEST_RESULT_PATH = OUTPUT_DIR / "retrieval_test_result.json"


def select_requirement() -> dict:
    requirements = load_ready_requirements()
    for requirement in requirements:
        text = requirement["requirement_text"]
        if "УКЭП/УНЭП/ПЭП" in text:
            return requirement
    raise ValueError("Test requirement was not found")


def compact_candidate(candidate: dict, rank: int | None = None) -> dict:
    chunk = candidate["chunk"]
    result = {
        "chunk_id": chunk["chunk_id"],
        "source_name": chunk["source_name"],
        "chunk_index": chunk.get("chunk_index"),
        "char_count": chunk.get("char_count"),
        "text_excerpt": " ".join(chunk["text"].split())[:900],
    }

    if rank is not None:
        result["rank"] = rank
    if "score" in candidate:
        result["lexical_score"] = candidate["score"]
    if "rerank_score" in candidate:
        result["rerank_score"] = candidate["rerank_score"]
        result["original_rank"] = candidate.get("original_rank")
        result["lexical_score"] = candidate.get("lexical_score")
    if "matched_terms" in candidate:
        result["matched_terms"] = candidate["matched_terms"]

    return result


def run_test() -> dict:
    requirement = select_requirement()
    chunks = load_product_chunks()
    lexical_candidates = retrieve_lexical(requirement["requirement_text"], chunks, top_k=10)
    reranked_candidates = rerank_documents(requirement["requirement_text"], lexical_candidates, top_n=5)

    result = {
        "requirement": requirement,
        "candidates_before_rerank": [
            compact_candidate(candidate, rank=index)
            for index, candidate in enumerate(lexical_candidates, start=1)
        ],
        "candidates_after_rerank": [
            compact_candidate(candidate, rank=candidate["rank"])
            for candidate in reranked_candidates
        ],
    }

    RETRIEVAL_TEST_RESULT_PATH.write_text(
        json.dumps(result, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return result


def main() -> None:
    result = run_test()
    print(f"Saved retrieval test result: {RETRIEVAL_TEST_RESULT_PATH}")
    print(f"Requirement: {result['requirement']['requirement_id']}")
    print("Before rerank:")
    for item in result["candidates_before_rerank"][:5]:
        print(f"{item['rank']}. chunk={item['chunk_id']} score={item['lexical_score']} source={item['source_name']}")
    print("After rerank:")
    for item in result["candidates_after_rerank"]:
        print(f"{item['rank']}. chunk={item['chunk_id']} score={item['rerank_score']} source={item['source_name']}")


if __name__ == "__main__":
    main()
