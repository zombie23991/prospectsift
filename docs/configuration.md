# Configuration

ProspectSift uses `AnalysisConfig` as its primary configuration surface.

```python
from prospectsift import AnalysisConfig

config = AnalysisConfig(
    max_pages=8,
    request_timeout=20,
    user_agent="ProspectSift/0.1",
    rate_limit_seconds=0.0,
    extraction_providers=("requests", "commoncrawl"),
    llm_provider="noop",
)
```

Invalid values raise `ValueError` with a direct message.

Environment variables are only used by optional providers:

- `FIRECRAWL_KEY`
- `FIRECRAWL_BASE_URL`
- `OLLAMA_BASE_URL`
- `OLLAMA_MODEL`
- `OLLAMA_TIMEOUT_SECONDS`
