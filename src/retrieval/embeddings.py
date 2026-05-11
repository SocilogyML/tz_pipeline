import json
import math
import time
from pathlib import Path

from src.config.settings import settings
from src.retrieval.retriever import PRODUCT_CHUNKS_PATH, load_product_chunks
from src.utils.aitunnel_client import get_openai_client
from src.utils.paths import INDEX_DIR


PRODUCT_EMBEDDINGS_PATH = INDEX_DIR / "product_chunk_embeddings.json"


def get_embedding(text: str, model: str | None = None) -> list[float]:
    client = get_openai_client()
    response = client.embeddings.create(
        model=model or settings.aitunnel_embedding_model,
        input=text,
    )
    return response.data[0].embedding


def build_product_chunk_embeddings(
    chunks_path: Path = PRODUCT_CHUNKS_PATH,
    output_path: Path = PRODUCT_EMBEDDINGS_PATH,
    sleep_seconds: float = 0.0,
) -> list[dict]:
    chunks = load_product_chunks(chunks_path)
    records: list[dict] = []

    for index, chunk in enumerate(chunks, start=1):
        try:
            embedding = get_embedding(chunk["text"], settings.aitunnel_embedding_model)
        except Exception:
            embedding = get_embedding(chunk["text"], settings.aitunnel_embedding_fallback)

        records.append(
            {
                "chunk_id": chunk["chunk_id"],
                "source_name": chunk["source_name"],
                "chunk_index": chunk.get("chunk_index"),
                "char_count": chunk.get("char_count"),
                "text": chunk["text"],
                "embedding": embedding,
            }
        )

        if index % 10 == 0:
            save_product_chunk_embeddings(records, output_path)
            print(f"Embedded chunks: {index}/{len(chunks)}")

        if sleep_seconds > 0:
            time.sleep(sleep_seconds)

    save_product_chunk_embeddings(records, output_path)
    return records


def save_product_chunk_embeddings(records: list[dict], output_path: Path = PRODUCT_EMBEDDINGS_PATH) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(records, ensure_ascii=False),
        encoding="utf-8",
    )
    return output_path


def load_product_chunk_embeddings(path: Path = PRODUCT_EMBEDDINGS_PATH) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8"))


def cosine_similarity(a: list[float], b: list[float]) -> float:
    dot_product = 0.0
    norm_a = 0.0
    norm_b = 0.0

    for left, right in zip(a, b):
        dot_product += left * right
        norm_a += left * left
        norm_b += right * right

    if norm_a == 0 or norm_b == 0:
        return 0.0

    return dot_product / (math.sqrt(norm_a) * math.sqrt(norm_b))


def retrieve_semantic(
    requirement_text: str,
    embedded_chunks: list[dict] | None = None,
    top_k: int = 10,
) -> list[dict]:
    if embedded_chunks is None:
        embedded_chunks = load_product_chunk_embeddings()

    query_embedding = get_embedding(requirement_text, settings.aitunnel_embedding_model)
    results: list[dict] = []

    for record in embedded_chunks:
        similarity = cosine_similarity(query_embedding, record["embedding"])
        chunk = {
            "chunk_id": record["chunk_id"],
            "source_name": record["source_name"],
            "chunk_index": record.get("chunk_index"),
            "char_count": record.get("char_count"),
            "text": record["text"],
        }
        results.append(
            {
                "semantic_score": round(similarity, 6),
                "chunk": chunk,
            }
        )

    results.sort(key=lambda item: item["semantic_score"], reverse=True)
    return results[:top_k]
