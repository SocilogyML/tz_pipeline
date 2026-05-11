import requests

from src.config.settings import settings


def rerank_documents(
    query: str,
    candidates: list[dict],
    top_n: int = 5,
) -> list[dict]:
    documents = [candidate["chunk"]["text"] for candidate in candidates]
    url = settings.aitunnel_base_url.rstrip("/") + "/rerank"

    response = requests.post(
        url,
        headers={
            "Authorization": f"Bearer {settings.aitunnel_api_key}",
            "Content-Type": "application/json",
        },
        json={
            "model": settings.aitunnel_rerank_model,
            "query": query,
            "documents": documents,
            "top_n": top_n,
        },
        timeout=120,
    )
    response.raise_for_status()
    payload = response.json()

    reranked: list[dict] = []
    for rank, item in enumerate(payload.get("results", []), start=1):
        candidate_index = item["index"]
        candidate = candidates[candidate_index]
        reranked.append(
            {
                "rank": rank,
                "rerank_score": item.get("relevance_score"),
                "original_rank": candidate_index + 1,
                "lexical_score": candidate.get("lexical_score", candidate.get("score")),
                "semantic_score": candidate.get("semantic_score"),
                "lexical_rank": candidate.get("lexical_rank"),
                "semantic_rank": candidate.get("semantic_rank"),
                "retrieval_sources": candidate.get("retrieval_sources", []),
                "matched_terms": candidate.get("matched_terms", []),
                "chunk": candidate["chunk"],
            }
        )

    return reranked
