import json

from src.config.settings import settings
from src.utils.aitunnel_client import get_openai_client


def _chunk_excerpt(text: str, max_chars: int = 1200) -> str:
    text = " ".join(text.split())
    return text[:max_chars]


def classify_coverage(requirement: dict, reranked_chunks: list[dict]) -> dict:
    client = get_openai_client()
    evidence_context = []

    for item in reranked_chunks:
        chunk = item["chunk"]
        evidence_context.append(
            {
                "chunk_id": chunk["chunk_id"],
                "source_name": chunk["source_name"],
                "text_excerpt": _chunk_excerpt(chunk["text"]),
            }
        )

    prompt = {
        "task": "Оцени покрытие требования продуктовой документацией.",
        "allowed_coverage_values": ["full", "partial", "none"],
        "rules": [
            "Используй только requirement_text и evidence_chunks.",
            "Не придумывай evidence и не опирайся на внешние знания.",
            "full ставь только если найденные фрагменты явно покрывают все ключевые части требования.",
            "partial ставь, если покрыта только часть требования или evidence косвенный.",
            "none ставь, если найденные фрагменты не подтверждают покрытие требования.",
            "reasoning_summary пиши на русском языке кратко и по существу.",
            "Верни строго JSON без markdown.",
        ],
        "requirement": {
            "requirement_id": requirement["requirement_id"],
            "section": requirement["section"],
            "requirement_text": requirement["requirement_text"],
        },
        "evidence_chunks": evidence_context,
        "response_schema": {
            "requirement_id": "number",
            "requirement_text": "string",
            "coverage": "full|partial|none",
            "reasoning_summary": "string",
            "evidence": [
                {
                    "chunk_id": "number",
                    "source_name": "string",
                    "quote": "short exact or near-exact excerpt from evidence chunk",
                }
            ],
        },
    }

    response = client.chat.completions.create(
        model=settings.aitunnel_reasoning_model,
        messages=[
            {
                "role": "system",
                "content": (
                    "Ты аналитик требований. Оцениваешь покрытие требования только по переданным "
                    "фрагментам документации. Ответ строго в JSON. Пиши reasoning_summary на русском языке."
                ),
            },
            {
                "role": "user",
                "content": json.dumps(prompt, ensure_ascii=False),
            },
        ],
        temperature=0,
        response_format={"type": "json_object"},
    )

    content = response.choices[0].message.content
    result = json.loads(content)
    evidence = []
    seen_evidence = set()
    for item in result.get("evidence", []):
        key = (item.get("chunk_id"), item.get("source_name"), item.get("quote") or item.get("text_excerpt"))
        if key in seen_evidence:
            continue
        seen_evidence.add(key)
        evidence.append(item)

    coverage = result.get("coverage")
    if coverage not in {"full", "partial", "none"}:
        coverage = "none"

    return {
        "requirement_id": result.get("requirement_id", requirement["requirement_id"]),
        "requirement_text": result.get("requirement_text", requirement["requirement_text"]),
        "coverage": coverage,
        "reasoning_summary": result.get("reasoning_summary", ""),
        "evidence": evidence,
    }
