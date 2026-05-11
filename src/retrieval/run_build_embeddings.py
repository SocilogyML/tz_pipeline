from src.retrieval.embeddings import PRODUCT_EMBEDDINGS_PATH, build_product_chunk_embeddings


def main() -> None:
    records = build_product_chunk_embeddings()
    dimension = len(records[0]["embedding"]) if records else 0

    print(f"Saved product chunk embeddings: {PRODUCT_EMBEDDINGS_PATH}")
    print(f"Total embeddings: {len(records)}")
    print(f"Embedding dimension: {dimension}")


if __name__ == "__main__":
    main()
