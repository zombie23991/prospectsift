# Configuration

ProspectSift resolves configuration once through `SettingsResolver`. Sources
are applied from lowest to highest priority:

1. Built-in defaults
2. `prospectsift.toml`
3. Environment variables
4. Settings saved by the web UI
5. Temporary runtime settings
6. Explicit Python or CLI overrides

```python
from prospectsift import SettingsResolver

resolver = SettingsResolver.load(
    config_file="prospectsift.toml",
    runtime_settings={"analysis": {"max_pages": 4}},
    overrides={"analysis": {"max_pages": 6}},
)

print(resolver.settings.analysis.max_pages)
print(resolver.source_for("analysis.max_pages"))
```

Secret paths never report a detailed source through `source_for`. Use a
`SecretStore` to access provider credentials.

## TOML

Copy `prospectsift.example.toml` to `prospectsift.toml`. The real file is
ignored by Git. The example contains no credentials.

Research fields can be replaced with an explicit list:

```toml
[research]
fields = [
  { key = "industry", label = "Industry", instructions = "Identify the primary industry." },
  { key = "certifications", label = "Certifications", instructions = "List publicly stated certifications." },
]
```

Keys must be unique and use letters, numbers, or underscores. The web UI can
add, edit, delete, and restore fields without editing TOML.

Provider-specific sections are also supported:

```toml
[providers.firecrawl]
enabled = true
base_url = "https://api.firecrawl.dev"
```

You may place `api_key` in a real provider section, but ProspectSift emits a
warning. Environment variables or the operating-system keyring are safer. TOML
secrets are never returned by `config show`.

## Environment

See `.env.example` for the complete list. Primary credential names are:

- `FIRECRAWL_API_KEY`
- `SERPAPI_API_KEY`
- `PROSPECTSIFT_AI_API_KEY`
- `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, or `GEMINI_API_KEY`

`PROSPECTSIFT_AI_API_KEY` is the explicit key for the currently selected hosted
AI provider and takes precedence. Otherwise, ProspectSift reads only the key that
matches the selected vendor; an OpenAI key is never used for an Anthropic request,
or vice versa.

`.env.example` is a reference file. ProspectSift does not parse `.env` files
itself; export variables in the shell or configure them in the process manager,
container platform, or service definition that starts ProspectSift.

`FIRECRAWL_KEY`, `SERPAPI_KEY`, and `LLM_PROVIDER` remain compatible for the
0.1 release and produce deprecation notices. Migrate to `FIRECRAWL_API_KEY`,
`SERPAPI_API_KEY`, and `PROSPECTSIFT_LLM_PROVIDER`.

## Validation

```bash
prospectsift config show
prospectsift config validate
```

`config show` prints non-sensitive typed settings only. It never prints API
keys, tokens, passwords, or keyring values.

## UI Settings

The web app stores non-sensitive settings under the user's `.prospectsift`
application directory. It never writes credentials there. With the optional
keyring extra, credentials are stored by the operating system:

```bash
pip install "prospectsift[keyring]"
```

Without keyring, credentials entered in Settings remain in memory for the
current process. Server and Docker installations should prefer environment
variables.
