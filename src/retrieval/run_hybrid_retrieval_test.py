import json
import time

from src.retrieval.embeddings import load_product_chunk_embeddings, retrieve_semantic
from src.retrieval.reranker import rerank_documents
from src.retrieval.retriever import (
    load_product_chunks,
    load_ready_requirements,
    merge_retrieval_candidates,
    retrieve_lexical,
)
from src.utils.paths import OUTPUT_DIR


HYBRID_TEST_PATH = OUTPUT_DIR / "retrieval_hybrid_test.json"
TEST_REQUIREMENT_IDS = [49, 55, 58, 59, 52, 62, 2]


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

    for key in [
        "score",
        "lexical_score",
        "semantic_score",
        "rerank_score",
        "lexical_rank",
        "semantic_rank",
        "original_rank",
        "matched_terms",
        "retrieval_sources",
    ]:
        if key in candidate:
            item[key] = candidate[key]

    return item


def select_requirements() -> list[dict]:
    requirements = load_ready_requirements()
    by_id = {item["requirement_id"]: item for item in requirements}
    missing_ids = [requirement_id for requirement_id in TEST_REQUIREMENT_IDS if requirement_id not in by_id]
    if missing_ids:
        raise ValueError(f"Requirements not found: {missing_ids}")
    return [by_id[requirement_id] for requirement_id in TEST_REQUIREMENT_IDS]


def run_test() -> list[dict]:
    chunks = load_product_chunks()
    embedded_chunks = load_product_chunk_embeddings()
    results: list[dict] = []

    for index, requirement in enumerate(select_requirements(), start=1):
        print(
            f"Processing {index}/{len(TEST_REQUIREMENT_IDS)}: "
            f"requirement_id={requirement['requirement_id']}"
        )
        lexical_candidates = retrieve_lexical(requirement["requirement_text"], chunks, top_k=10)
        semantic_candidates = retrieve_semantic(
            requirement["requirement_text"],
            embedded_chunks=embedded_chunks,
            top_k=10,
        )
        merged_candidates = merge_retrieval_candidates(
            lexical_candidates,
            semantic_candidates,
            max_candidates=15,
        )
        reranked_candidates = rerank_documents(
            requirement["requirement_text"],
            merged_candidates,
            top_n=5,
        )

        results.append(
            {
                "requirement_id": requirement["requirement_id"],
                "section": requirement["section"],
                "requirement_text": requirement["requirement_text"],
                "lexical_candidates": [
                    compact_candidate(candidate, rank=rank)
                    for rank, candidate in enumerate(lexical_candidates, start=1)
                ],
                "semantic_candidates": [
                    compact_candidate(candidate, rank=rank)
                    for rank, candidate in enumerate(semantic_candidates, start=1)
                ],
                "merged_candidates": [
                    compact_candidate(candidate, rank=rank)
                    for rank, candidate in enumerate(merged_candidates, start=1)
                ],
                "reranked_candidates": [
                    compact_candidate(candidate, rank=candidate["rank"])
                    for candidate in reranked_candidates
                ],
            }
        )

        HYBRID_TEST_PATH.write_text(
            json.dumps(results, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        time.sleep(0.3)

    return results


def main() -> None:
    results = run_test()
    print(f"Saved hybrid retrieval test: {HYBRID_TEST_PATH}")
    print(f"Processed requirements: {len(results)}")
    for item in results:
        top = item["reranked_candidates"][0]
        print(
            f"REQ {item['requirement_id']}: top chunk={top['chunk_id']} "
            f"score={top.get('rerank_score')} source={top['source_name']} "
            f"sources={top.get('retrieval_sources')}"
        )


if __name__ == "__main__":
    main()
