import argparse
import json
import time
from collections.abc import Iterable
from pathlib import Path

from src.classification.coverage_classifier import classify_coverage
from src.manual_pipeline.parser import MANUAL_OUTPUT_DIR, MANUAL_REQUIREMENTS_READY_PATH
from src.retrieval.embeddings import load_product_chunk_embeddings, retrieve_semantic
from src.retrieval.reranker import rerank_documents
from src.retrieval.retriever import (
    load_product_chunks,
    merge_retrieval_candidates,
    retrieve_lexical,
)


MANUAL_COVERAGE_ALL_PATH = MANUAL_OUTPUT_DIR / "manual_coverage_all_requirements.json"
MANUAL_EXPORT_READY_PATH = MANUAL_OUTPUT_DIR / "manual_coverage_export_ready.json"


def compact_text(text: str, max_chars: int = 900) -> str:
    return " ".join((text or "").split())[:max_chars]


def atomic_write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    tmp_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    tmp_path.replace(path)


def load_json_list(path: Path) -> list[dict]:
    if not path.exists():
        return []
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, list):
        raise ValueError(f"JSON payload is not a list: {path}")
    return payload


def compact_candidate(candidate: dict, rank: int | None = None) -> dict:
    chunk = candidate["chunk"]
    item = {
        "chunk_id": chunk["chunk_id"],
        "source_name": chunk["source_name"],
        "chunk_index": chunk.get("chunk_index"),
        "char_count": chunk.get("char_count"),
        "text_excerpt": compact_text(chunk.get("text", "")),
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


def unique_strings(values: Iterable[str | None]) -> list[str]:
    result: list[str] = []
    seen: set[str] = set()
    for value in values:
        if not value or value in seen:
            continue
        seen.add(value)
        result.append(value)
    return result


def normalize_evidence(raw_evidence: list[dict], reranked_candidates: list[dict]) -> list[dict]:
    chunks_by_id = {
        item["chunk"]["chunk_id"]: item["chunk"]
        for item in reranked_candidates
        if "chunk" in item and "chunk_id" in item["chunk"]
    }
    normalized: list[dict] = []
    seen: set[tuple] = set()

    for item in raw_evidence or []:
        chunk_id = item.get("chunk_id")
        chunk = chunks_by_id.get(chunk_id, {})
        source_name = item.get("source_name") or chunk.get("source_name")
        quote = item.get("quote") or item.get("text_excerpt") or ""
        text_excerpt = quote or compact_text(chunk.get("text", ""), max_chars=700)
        key = (chunk_id, source_name, text_excerpt)
        if key in seen:
            continue
        seen.add(key)
        normalized.append(
            {
                "chunk_id": chunk_id,
                "source_name": source_name,
                "chunk_index": chunk.get("chunk_index"),
                "quote": quote,
                "text_excerpt": compact_text(text_excerpt, max_chars=700),
            }
        )

    return normalized


def build_evidence_summary(evidence: list[dict]) -> str:
    parts: list[str] = []
    for item in evidence:
        source_name = item.get("source_name") or "unknown source"
        chunk_id = item.get("chunk_id")
        excerpt = compact_text(item.get("quote") or item.get("text_excerpt") or "", max_chars=260)
        if excerpt:
            parts.append(f"{source_name}, chunk {chunk_id}: {excerpt}")
        else:
            parts.append(f"{source_name}, chunk {chunk_id}")
    return " | ".join(parts)


def to_export_record(result: dict) -> dict:
    return {
        "requirement_id": result.get("requirement_id"),
        "section": result.get("section"),
        "requirement_text": result.get("requirement_text"),
        "coverage": result.get("coverage"),
        "reasoning_summary": result.get("reasoning_summary", ""),
        "evidence_summary": build_evidence_summary(result.get("evidence", [])),
        "source_documents": result.get("top_source_names", []),
    }


def save_outputs(results: list[dict]) -> None:
    sorted_results = sorted(results, key=lambda item: item.get("requirement_id", 10**9))
    atomic_write_json(MANUAL_COVERAGE_ALL_PATH, sorted_results)
    atomic_write_json(MANUAL_EXPORT_READY_PATH, [to_export_record(item) for item in sorted_results])


def process_requirement(requirement: dict, chunks: list[dict], embedded_chunks: list[dict]) -> dict:
    requirement_text = requirement["requirement_text"]
    lexical_candidates = retrieve_lexical(requirement_text, chunks, top_k=10)
    semantic_candidates = retrieve_semantic(requirement_text, embedded_chunks=embedded_chunks, top_k=10)
    merged_candidates = merge_retrieval_candidates(
        lexical_candidates,
        semantic_candidates,
        max_candidates=15,
    )
    reranked_candidates = rerank_documents(requirement_text, merged_candidates, top_n=5)
    coverage_result = classify_coverage(requirement, reranked_candidates)
    evidence = normalize_evidence(coverage_result.get("evidence", []), reranked_candidates)

    evidence_sources = unique_strings(item.get("source_name") for item in evidence)
    context_sources = unique_strings(item["chunk"].get("source_name") for item in reranked_candidates)
    top_source_names = evidence_sources or context_sources

    return {
        "requirement_id": requirement["requirement_id"],
        "section": requirement["section"],
        "requirement_text": requirement_text,
        "coverage": coverage_result["coverage"],
        "reasoning_summary": coverage_result.get("reasoning_summary", ""),
        "evidence": evidence,
        "top_source_names": top_source_names,
        "lexical_candidates": [
            compact_candidate(candidate, rank=rank)
            for rank, candidate in enumerate(lexical_candidates, start=1)
        ],
        "semantic_candidates": [
            compact_candidate(candidate, rank=rank)
            for rank, candidate in enumerate(semantic_candidates, start=1)
        ],
        "retrieval_candidates_before_rerank": [
            compact_candidate(candidate, rank=rank)
            for rank, candidate in enumerate(merged_candidates, start=1)
        ],
        "reranked_candidates": [
            compact_candidate(candidate, rank=candidate["rank"])
            for candidate in reranked_candidates
        ],
    }


def build_error_result(requirement: dict, exc: Exception) -> dict:
    return {
        "requirement_id": requirement["requirement_id"],
        "section": requirement["section"],
        "requirement_text": requirement["requirement_text"],
        "coverage": "none",
        "reasoning_summary": "",
        "evidence": [],
        "top_source_names": [],
        "error": repr(exc),
    }


def run_manual_full_batch(
    resume: bool = True,
    sleep_seconds: float = 0.5,
    max_attempts: int = 2,
) -> list[dict]:
    chunks = load_product_chunks()
    embedded_chunks = load_product_chunk_embeddings()
    requirements = load_json_list(MANUAL_REQUIREMENTS_READY_PATH)

    results = load_json_list(MANUAL_COVERAGE_ALL_PATH) if resume else []
    completed_ids = {
        item["requirement_id"]
        for item in results
        if item.get("requirement_id") is not None and not item.get("error")
    }
    pending = [item for item in requirements if item["requirement_id"] not in completed_ids]

    print(f"Manual requirements loaded: {len(requirements)}")
    print(f"Existing completed manual results: {len(completed_ids)}")
    print(f"Pending manual requirements: {len(pending)}")

    by_id = {item["requirement_id"]: item for item in results}

    for index, requirement in enumerate(pending, start=1):
        requirement_id = requirement["requirement_id"]
        print(f"Processing manual {index}/{len(pending)}: requirement_id={requirement_id}")
        last_error: Exception | None = None
        for attempt in range(1, max(1, max_attempts) + 1):
            try:
                result = process_requirement(requirement, chunks, embedded_chunks)
                break
            except Exception as exc:
                last_error = exc
                print(
                    f"ERROR manual requirement_id={requirement_id} "
                    f"attempt={attempt}/{max_attempts}: {exc!r}"
                )
                if attempt < max_attempts:
                    time.sleep(max(1.0, sleep_seconds))
        else:
            result = build_error_result(requirement, last_error or RuntimeError("Unknown error"))

        by_id[requirement_id] = result
        results = list(by_id.values())
        save_outputs(results)
        print(f"Saved incremental manual results: {len(results)}")

        if sleep_seconds > 0:
            time.sleep(sleep_seconds)

    final_results = list(by_id.values())
    save_outputs(final_results)
    return sorted(final_results, key=lambda item: item.get("requirement_id", 10**9))


def main() -> None:
    parser = argparse.ArgumentParser(description="Run full manual coverage batch.")
    parser.add_argument("--no-resume", action="store_true", help="Ignore existing manual output and recompute all.")
    parser.add_argument("--sleep", type=float, default=0.5, help="Delay between requirements in seconds.")
    parser.add_argument("--max-attempts", type=int, default=2, help="Attempts per requirement before saving an error.")
    args = parser.parse_args()

    results = run_manual_full_batch(
        resume=not args.no_resume,
        sleep_seconds=args.sleep,
        max_attempts=args.max_attempts,
    )
    errors = [item for item in results if item.get("error")]
    print(f"Saved manual coverage batch: {MANUAL_COVERAGE_ALL_PATH}")
    print(f"Saved manual export-ready coverage batch: {MANUAL_EXPORT_READY_PATH}")
    print(f"Processed manual records: {len(results)}")
    print(f"Manual errors: {len(errors)}")


if __name__ == "__main__":
    main()
