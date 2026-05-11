# Manual pipeline modules

This package is reserved for the alternative pipeline that starts from manually prepared requirements.

Planned stages:

1. Parse a human-curated `.txt` requirements file from `data/input/manual_requirements`.
2. Normalize the requirements into a JSON structure compatible with the existing retrieval and coverage flow.
3. Reuse existing product chunks, embeddings, retrieval, rerank, coverage classification, and Excel export modules where possible.

The existing automatic TZ extraction pipeline should remain unchanged.
