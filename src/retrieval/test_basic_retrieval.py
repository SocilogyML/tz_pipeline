from src.retrieval.retriever import (
    load_product_chunks,
    load_ready_requirements,
    retrieve_lexical,
)


TEST_KEYWORDS = [
    "1С",
    "личный кабинет",
    "уведомления",
    "подписание",
    "маршрут",
    "архив",
    "SSO",
    "ADFS",
    "JWT",
]


def pick_test_requirements(limit: int = 4) -> list[dict]:
    requirements = load_ready_requirements()
    picked: list[dict] = []

    for requirement in requirements:
        text = requirement["requirement_text"].lower()
        section = str(requirement["section"]).lower()
        if any(keyword.lower() in text or keyword.lower() in section for keyword in TEST_KEYWORDS):
            picked.append(requirement)
        if len(picked) >= limit:
            break

    return picked


def main() -> None:
    chunks = load_product_chunks()
    requirements = pick_test_requirements()

    print(f"Loaded chunks: {len(chunks)}")
    print(f"Test requirements: {len(requirements)}")

    for requirement in requirements:
        print()
        print(
            f"REQ {requirement['requirement_id']} | "
            f"{requirement['section']} | "
            f"{requirement['requirement_text']}"
        )

        results = retrieve_lexical(requirement["requirement_text"], chunks, top_k=5)
        for rank, result in enumerate(results, start=1):
            chunk = result["chunk"]
            preview = " ".join(chunk["text"].split())[:450]
            matched = ", ".join(result["matched_terms"][:15])
            print(
                f"TOP {rank} | score={result['score']} | "
                f"chunk_id={chunk['chunk_id']} | "
                f"source={chunk['source_name']} | "
                f"matched={matched}"
            )
            print(f"PREVIEW: {preview}")


if __name__ == "__main__":
    main()
