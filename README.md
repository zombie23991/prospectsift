# ProspectSift

[![CI](https://github.com/zombie23991/prospectsift/actions/workflows/ci.yml/badge.svg)](https://github.com/zombie23991/prospectsift/actions/workflows/ci.yml)
[![Security](https://github.com/zombie23991/prospectsift/actions/workflows/security.yml/badge.svg)](https://github.com/zombie23991/prospectsift/actions/workflows/security.yml)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776ab)](https://www.python.org/)
[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-blue)](LICENSE)

Local-first company discovery, public-web research, and transparent prospect scoring.

ProspectSift turns company domains into structured research that can be inspected,
scored, queried, and exported. It is usable as a Python library, a CLI, or a
packaged FastAPI web application. AI is optional: extraction and deterministic
scoring work without a paid API or local model.

Created and maintained by [Intake](https://www.intake.es).

> **Project status:** `0.1.0` alpha. Public APIs and storage migrations are tested,
> but self-hosters should review the limitations and security model before exposing
> the web application beyond localhost.

## What It Does

- Discovers official company domains from natural-language queries through SerpAPI.
- Analyzes one domain, many domains, or a TXT/CSV input.
- Extracts public pages through Requests, Common Crawl, or Firecrawl.
- Detects generic company scale, complexity, contactability, and growth signals.
- Scores prospects with an inspectable rules engine rather than an AI-only score.
- Collects configurable research fields such as industry, products, customers,
  locations, technologies, or project-specific fields.
- Supports Ollama, OpenAI, Anthropic Claude, Google Gemini, and compatible AI APIs.
- Provides workspace-wide and per-prospect Chat using saved research as context.
- Stores results in memory by default or SQLite when explicitly enabled.
- Exports CSV only when requested.
- Keeps provider credentials in environment variables, the OS keyring, or process memory.

## Quick Start From Source

Prerequisites: Python 3.11, 3.12, or 3.13 and Git.

```bash
git clone https://github.com/zombie23991/prospectsift.git
cd prospectsift
python -m venv .venv
```

Activate the environment:

```bash
# macOS or Linux
source .venv/bin/activate

# Windows PowerShell
.venv\Scripts\Activate.ps1
```

Install the web application and run it locally:

```bash
python -m pip install --upgrade pip
python -m pip install -e ".[web]"
prospectsift web
```

Open `http://127.0.0.1:8765`. The first visit creates a local organization and
owner account. No default credentials are installed.

For library and CLI use only:

```bash
python -m pip install -e .
prospectsift analyze example.com
```

The package name is reserved for the planned PyPI release. Until that release is
published, install from a tagged source checkout rather than assuming
`pip install prospectsift` is available.

See [Installation](docs/installation.md) for extras, upgrades, Windows notes, and
uninstallation.

## CLI

Analyze a domain:

```bash
prospectsift analyze example.com
```

Analyze a list and explicitly write CSV:

```bash
prospectsift analyze --file domains.example.txt --csv prospects.csv
```

Inspect non-sensitive configuration and provider health:

```bash
prospectsift config validate
prospectsift config show
prospectsift providers list
prospectsift providers check
```

## Python API

```python
from prospectsift import AnalysisConfig, analyze_domain

config = AnalysisConfig(
    max_pages=5,
    extraction_providers=("requests", "commoncrawl"),
    llm_provider="noop",
    save_html=False,
    use_storage=False,
)

result = analyze_domain("example.com", config=config)

print(result.company)
print(result.score.total)
print(result.category)
print([signal.name for signal in result.signals])
```

Core calls return typed objects and do not write files unless storage or export is
explicitly supplied.

## Discovery

Discovery is optional and requires the user's SerpAPI key. Manual domain and file
analysis remain available without it.

```python
from prospectsift import discover_companies
from prospectsift.providers.discovery import SerpAPIDiscoveryProvider

provider = SerpAPIDiscoveryProvider("your-serpapi-key")
companies = discover_companies(
    "B2B booking software companies in Spain",
    limit=10,
    provider=provider,
)
```

The discovery provider filters duplicate results, social networks, directories,
and non-official domains before analysis.

## AI Is Optional

With AI disabled, ProspectSift still extracts pages, detects signals, scores
prospects, stores typed results, and exports CSV. AI can add semantic research
fields, messages, and Chat.

Supported AI paths:

- **Ollama:** local model endpoint; no hosted API key.
- **AI API:** OpenAI, Anthropic Claude, Google Gemini, or a configured vendor endpoint.
- **OpenAI-compatible:** custom endpoint implementing the expected chat API.

Credentials are not accepted as command-line arguments and are never returned in
full by the UI or `config show`. See [Providers](docs/providers.md) and
[Configuration](docs/configuration.md).

## Web Application

The web application includes:

- mandatory local sign-in and a local organization;
- natural-language discovery and manual analysis;
- background runs with progress and partial results;
- a dense prospect table, filters, selection, export, and deletion;
- configurable research fields and provider settings;
- per-prospect and workspace-wide AI Chat;
- memory or SQLite result storage.

The default server binds to `127.0.0.1`. Local authentication is designed for a
trusted self-hosted installation, not as an internet-facing identity platform.
Use a TLS reverse proxy and additional access controls before changing the bind
address. See [Web application](docs/web-app.md) and [Security](SECURITY.md).

## Data And Privacy

- Extracted content is treated as untrusted reference text.
- HTML is not saved unless explicitly configured.
- Results use memory storage by default.
- Chat and run history are process-local in `0.1.0`.
- API keys use environment variables, OS keyring, or process memory.
- The Intake support script is loaded only after an authenticated user selects
  **Support**. At that point, user ID, name, email, organization, optional avatar,
  and the current page are sent to Intake's configured support API.

Do not use ProspectSift to bypass access controls, evade captchas, scrape
LinkedIn, harvest personal emails, or automate outreach without human review.
See [Responsible use](docs/responsible-use.md).

## Architecture

```text
Python API / CLI / Web UI
            |
     Analysis orchestration
       /       |        \
 discovery  extraction   optional AI
       \       |        /
      typed research result
          |          |
   deterministic   memory / SQLite
      scoring
```

Provider interfaces keep hosted services out of the reusable core. See
[Architecture](docs/architecture.md).

## Documentation

| Topic | Document |
| --- | --- |
| Installation and upgrades | [docs/installation.md](docs/installation.md) |
| Configuration precedence and environment | [docs/configuration.md](docs/configuration.md) |
| Extraction, discovery, and AI providers | [docs/providers.md](docs/providers.md) |
| Web app, local auth, storage, and deployment | [docs/web-app.md](docs/web-app.md) |
| Architecture and extension points | [docs/architecture.md](docs/architecture.md) |
| Responsible use | [docs/responsible-use.md](docs/responsible-use.md) |
| Attribution and branding | [docs/attribution.md](docs/attribution.md) |
| AI coding assistants | [docs/ai-assistants.md](docs/ai-assistants.md) |
| User support | [SUPPORT.md](SUPPORT.md) |
| Contributing | [CONTRIBUTING.md](CONTRIBUTING.md) |
| Security policy | [SECURITY.md](SECURITY.md) |
| Public release process | [docs/publishing.md](docs/publishing.md) |

## Contributing

Bug reports, documentation fixes, provider integrations, and focused code changes
are welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md) before opening a pull request.
All fixtures must be synthetic and all code contributions are submitted under the
Apache-2.0 license.

## License And Attribution

ProspectSift is licensed under the [Apache License 2.0](LICENSE). Attribution and
third-party notices are recorded in [NOTICE](NOTICE). The license does not grant
permission to use Intake trademarks as an endorsement of modified distributions.
