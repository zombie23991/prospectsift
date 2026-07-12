# Installation

## Requirements

- Python 3.11, 3.12, or 3.13
- Git for source installations
- A virtual environment is strongly recommended

No JavaScript build tool, database server, hosted AI account, or paid extraction
provider is required for the core package.

## Install From Source

```bash
git clone https://github.com/zombie23991/prospectsift.git
cd prospectsift
python -m venv .venv
```

Activate the environment and install the desired extras:

```bash
# Core library and CLI
python -m pip install -e .

# Web application
python -m pip install -e ".[web]"

# Full development environment
python -m pip install -e ".[dev,web,ollama,firecrawl,serpapi,keyring]"
```

On Windows without an activated environment, use
`.venv\Scripts\python.exe -m pip` and `.venv\Scripts\prospectsift.exe`.

## Extras

| Extra | Purpose |
| --- | --- |
| `web` | FastAPI, Jinja, Uvicorn, forms, and HTTP test support |
| `keyring` | OS-managed storage for provider credentials |
| `ollama` | Local Ollama integration |
| `firecrawl` | Firecrawl extraction integration |
| `serpapi` | SerpAPI discovery integration |
| `dev` | Tests, linting, typing, coverage, and package builds |

Provider extras currently reuse the core HTTP client but remain separate so
their dependency contracts can evolve without expanding the core install.

## Verify

```bash
prospectsift --help
prospectsift config validate
prospectsift analyze example.com --max-pages 2
```

Run the web application:

```bash
prospectsift web
```

The default URL is `http://127.0.0.1:8765`.

## Upgrade

Before upgrading a persistent installation:

1. Stop the web process.
2. Back up `~/.prospectsift/` or the equivalent home directory.
3. Review `CHANGELOG.md` for storage or configuration changes.
4. Install the desired tag and run `prospectsift config validate`.
5. Start the application and verify provider health under Settings.

## Uninstall

```bash
python -m pip uninstall prospectsift
```

Uninstalling the package does not delete `~/.prospectsift/`. Remove that directory
separately only after reviewing and backing up any SQLite results or local accounts.
