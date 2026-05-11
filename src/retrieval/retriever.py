import json
import math
import re
from collections import Counter
from pathlib import Path

from src.utils.paths import CHUNKS_DIR, OUTPUT_DIR, PARSED_DIR


PRODUCT_PARSED_NAMES = [
    "Общие требования к инфраструктуре VK HR TEK.txt",
    "Приложение_2_ВК 22.10.25 .txt",
    "Техническое описание продукта.txt",
    "Функциональное описание_КЭДО_on-premises_15.05.2025.txt",
    "Хранение секретов и авторизация для интеграций.txt",
]

PRODUCT_CHUNKS_PATH = CHUNKS_DIR / "product_chunks.json"
REQUIREMENTS_READY_PATH = OUTPUT_DIR / "requirements_ready.json"

TOKEN_RE = re.compile(r"[a-zA-Zа-яА-ЯёЁ0-9]+")
STOPWORDS = {
    "а",
    "без",
    "быть",
    "в",
    "для",
    "до",
    "и",
    "или",
    "из",
    "к",
    "как",
    "на",
    "не",
    "по",
    "при",
    "с",
    "со",
    "что",
    "это",
    "the",
    "and",
    "or",
    "возможность",
    "должен",
    "должна",
    "должно",
    "должны",
    "заказчика",
    "обеспечивать",
    "решение",
    "система",
    "системе",
    "системы",
    "требование",
    "требования",
}


def get_product_parsed_paths() -> list[Path]:
    return [PARSED_DIR / name for name in PRODUCT_PARSED_NAMES]


def make_text_chunks(text: str, max_chars: int = 3000, overlap: int = 350) -> list[dict]:
    if max_chars <= overlap:
        raise ValueError("max_chars must be greater than overlap")

    chunks: list[dict] = []
    start = 0

    while start < len(text):
        end = min(start + max_chars, len(text))

        if end < len(text):
            boundary = text.rfind("\n\n", start, end)
            if boundary == -1 or boundary <= start + 500:
                boundary = text.rfind("\n", start, end)
            if boundary != -1 and boundary > start + 500:
                end = boundary

        chunk_text = text[start:end].strip()
        if chunk_text:
            chunks.append(
                {
                    "chunk_index": len(chunks) + 1,
                    "start_char": start,
                    "end_char": end,
                    "text": chunk_text,
                    "char_count": len(chunk_text),
                }
            )

        if end >= len(text):
            break

        start = max(0, end - overlap)

    return chunks


def build_product_chunks(max_chars: int = 3000, overlap: int = 350) -> list[dict]:
    product_chunks: list[dict] = []

    for source_path in get_product_parsed_paths():
        if not source_path.exists():
            raise FileNotFoundError(f"Parsed product document not found: {source_path}")

        text = source_path.read_text(encoding="utf-8")
        chunks = make_text_chunks(text, max_chars=max_chars, overlap=overlap)

        for chunk in chunks:
            product_chunks.append(
                {
                    "chunk_id": len(product_chunks) + 1,
                    "source_name": source_path.name,
                    "source_path": str(source_path),
                    **chunk,
                }
            )

    return product_chunks


def save_product_chunks(chunks: list[dict], output_path: Path = PRODUCT_CHUNKS_PATH) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(chunks, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return output_path


def load_product_chunks(path: Path = PRODUCT_CHUNKS_PATH) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8"))


def load_ready_requirements(path: Path = REQUIREMENTS_READY_PATH) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8"))


def tokenize(text: str) -> list[str]:
    tokens = [token.lower() for token in TOKEN_RE.findall(text)]
    return [token for token in tokens if len(token) > 2 and token not in STOPWORDS]


def score_chunk(query_tokens: list[str], chunk_tokens: list[str], idf: dict[str, float]) -> float:
    if not query_tokens or not chunk_tokens:
        return 0.0

    query_counts = Counter(query_tokens)
    chunk_counts = Counter(chunk_tokens)
    chunk_len = len(chunk_tokens)

    score = 0.0
    for token, query_count in query_counts.items():
        freq = chunk_counts.get(token, 0)
        if freq == 0:
            continue
        tf = 1.0 + math.log(freq)
        score += query_count * tf * idf.get(token, 1.0)

    coverage = len(set(query_tokens) & set(chunk_tokens)) / max(len(set(query_tokens)), 1)
    length_penalty = math.sqrt(chunk_len / 250) if chunk_len > 250 else 1.0
    return (score * (1.0 + coverage)) / length_penalty


def retrieve_lexical(requirement_text: str, chunks: list[dict], top_k: int = 5) -> list[dict]:
    query_tokens = tokenize(requirement_text)
    chunk_token_cache = [tokenize(chunk["text"]) for chunk in chunks]
    query_terms = set(query_tokens)
    document_frequency = {
        token: sum(1 for chunk_tokens in chunk_token_cache if token in set(chunk_tokens))
        for token in query_terms
    }
    idf = {
        token: math.log((len(chunks) + 1) / (frequency + 1)) + 1.0
        for token, frequency in document_frequency.items()
    }
    results: list[dict] = []

    for chunk, chunk_tokens in zip(chunks, chunk_token_cache):
        score = score_chunk(query_tokens, chunk_tokens, idf)
        if score <= 0:
            continue

        matched_terms = sorted(set(query_tokens) & set(chunk_tokens))
        results.append(
            {
                "score": round(score, 4),
                "lexical_score": round(score, 4),
                "retrieval_sources": ["lexical"],
                "matched_terms": matched_terms,
                "chunk": chunk,
            }
        )

    results.sort(key=lambda item: item["score"], reverse=True)
    return results[:top_k]


def merge_retrieval_candidates(
    lexical_candidates: list[dict],
    semantic_candidates: list[dict],
    max_candidates: int = 15,
) -> list[dict]:
    merged_by_chunk_id: dict[int, dict] = {}

    for rank, candidate in enumerate(lexical_candidates, start=1):
        chunk_id = candidate["chunk"]["chunk_id"]
        merged_by_chunk_id[chunk_id] = {
            **candidate,
            "lexical_rank": rank,
            "semantic_rank": None,
            "semantic_score": None,
            "retrieval_sources": ["lexical"],
        }

    for rank, candidate in enumerate(semantic_candidates, start=1):
        chunk_id = candidate["chunk"]["chunk_id"]
        if chunk_id in merged_by_chunk_id:
            existing = merged_by_chunk_id[chunk_id]
            existing["semantic_rank"] = rank
            existing["semantic_score"] = candidate.get("semantic_score")
            if "semantic" not in existing["retrieval_sources"]:
                existing["retrieval_sources"].append("semantic")
        else:
            merged_by_chunk_id[chunk_id] = {
                "score": None,
                "lexical_score": None,
                "matched_terms": [],
                "chunk": candidate["chunk"],
                "lexical_rank": None,
                "semantic_rank": rank,
                "semantic_score": candidate.get("semantic_score"),
                "retrieval_sources": ["semantic"],
            }

    def sort_key(candidate: dict) -> tuple[int, int, int]:
        source_priority = 0 if len(candidate["retrieval_sources"]) == 2 else 1
        lexical_rank = candidate["lexical_rank"] or 999
        semantic_rank = candidate["semantic_rank"] or 999
        return source_priority, min(lexical_rank, semantic_rank), lexical_rank + semantic_rank

    return sorted(merged_by_chunk_id.values(), key=sort_key)[:max_candidates]
