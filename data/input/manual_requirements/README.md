# Manual requirements input

Place manually prepared requirement files here.

Initial supported format for the alternative pipeline: `.txt`.

Recommended naming:

- `manual_requirements.txt`

Recommended content structure:

```text
# Product/context
Optional short context: product scope, deployment constraints, database, integrations, security notes.

# Requirements
1. Requirement text...
2. Requirement text...
3. Requirement text...
```

This directory is intentionally separate from `data/input/tz` because the manual pipeline starts from a human-curated list of requirements, not from automatic extraction from the original TZ document.
