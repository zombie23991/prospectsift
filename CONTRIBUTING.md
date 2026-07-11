# Contributing

## Setup

```bash
python -m venv .venv
.venv/bin/pip install -e ".[dev,web,ollama,firecrawl,serpapi]"
```

On Windows, use `.venv\Scripts\pip.exe`.

## Tests

```bash
pytest
ruff check .
mypy src/prospectsift
python -m build
```

## Fixtures

Use synthetic HTML, reserved domains such as `example.com`, and temporary
directories. Do not commit real customer data, generated CSV files, downloaded
HTML, SQLite databases, logs, secrets, tokens, or personal contact data.

## Branches and Pull Requests

Create focused branches in your fork and open pull requests against `main`.
Keep changes scoped, include tests, and document public API changes.
