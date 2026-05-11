from src.retrieval.retriever import build_product_chunks, save_product_chunks


def main() -> None:
    chunks = build_product_chunks()
    output_path = save_product_chunks(chunks)

    print(f"Saved product chunks: {output_path}")
    print(f"Total product chunks: {len(chunks)}")

    by_source: dict[str, int] = {}
    for chunk in chunks:
        source_name = chunk["source_name"]
        by_source[source_name] = by_source.get(source_name, 0) + 1

    for source_name, count in by_source.items():
        print(f"{source_name}: {count}")


if __name__ == "__main__":
    main()
