# ProspectSift

Turn company domains into researched, scored and outreach-ready prospects.

ProspectSift is an open-source company research and lead-scoring toolkit.
Use it as a Python library, from the command line, or through the included
FastAPI demo application.

## Features

- Analyze one domain or a list of domains.
- Extract current web pages, Firecrawl pages, or Common Crawl records through providers.
- Detect configurable volume, complexity, support maturity, contact and timing signals.
- Score prospects with a transparent rules engine.
- Return structured Python objects without writing files by default.
- Export results explicitly to CSV.
- Run without paid APIs, local AI, SQLite, or the web UI.
- Use optional Ollama support for local message generation.

## Installation

```bash
pip install prospectsift
```

For the web demo and local LLM provider:

```bash
pip install "prospectsift[web,ollama]"
```

For development:

```bash
pip install -e ".[dev,web,ollama,firecrawl,serpapi]"
```

## Quickstart CLI

```bash
prospectsift analyze example.com
prospectsift analyze --file domains.example.txt
```

## Quickstart Python

```python
from prospectsift import analyze_domain

result = analyze_domain("example.com")

print(result.score.total)
print(result.category)
```

## Configuration

```python
from prospectsift import AnalysisConfig, analyze_domain

config = AnalysisConfig(
    max_pages=5,
    save_html=False,
    use_storage=False,
    extraction_providers=("requests", "commoncrawl"),
    llm_provider="noop",
)

result = analyze_domain("example.com", config=config)
```

See [docs/configuration.md](docs/configuration.md).

## Providers

Extraction providers:

- `RequestsProvider`
- `FirecrawlProvider`
- `CommonCrawlProvider`

LLM providers:

- `NoopLLMProvider`
- `OllamaProvider`

See [docs/providers.md](docs/providers.md).

## Scoring

The default profile scores public signals into:

- `Top prospect`
- `Strong prospect`
- `Manual review`
- `Low priority`

The score is rules-based and transparent. Local AI providers can add messaging,
but they do not replace the score.

## Storage

The core runs in memory by default. Persistent storage is opt-in:

```python
from prospectsift import SQLiteStorage, analyze_domain

storage = SQLiteStorage("prospects.db")
result = analyze_domain("example.com", storage=storage)
```

## UI Demo

```bash
prospectsift web
```

Or:

```bash
uvicorn examples.web_app.main:app --reload
```

## Architecture

See [docs/architecture.md](docs/architecture.md).

## Limitations

ProspectSift provides research signals and scoring, not verified business truth.
Common Crawl can be outdated, current websites can block requests, and generated
messages require human review.

## Responsible Use

Do not use ProspectSift to bypass protections, harvest personal emails, scrape
LinkedIn, evade captchas, or send automated outreach without human review. You
are responsible for complying with applicable law and website terms.

See [docs/responsible-use.md](docs/responsible-use.md).

## Roadmap

See [ROADMAP.md](ROADMAP.md).

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md).

## Security

See [SECURITY.md](SECURITY.md).

## License

Apache License 2.0. See [LICENSE](LICENSE).
