# Providers

`ProviderRegistry` is the central catalogue for provider metadata, required
fields, documentation, and low-cost connection checks.

Extraction providers:

- `Requests`: direct public HTML extraction, no credentials
- `Firecrawl`: optional hosted extraction using the user's API key
- `Common Crawl`: open archive fallback, no credentials

Discovery providers:

- `Manual domains`: direct entry and file import
- `SerpAPI`: optional discovery using the user's API key

AI providers:

- AI is off by default; deterministic scoring remains fully available
- `Ollama`: local model endpoint
- `AI API`: OpenAI, Anthropic Claude, Google Gemini, or a custom
  OpenAI-compatible endpoint

## Health checks

```bash
prospectsift providers list
prospectsift providers check
prospectsift providers check firecrawl
```

Checks use a five-second timeout and do not run research jobs. Results are one
of `Connected`, `Configured`, `Not configured`, `Unavailable`,
`Invalid credentials`, or `Misconfigured`. Errors are redacted before they
reach the CLI or UI.

## Community providers

Extraction providers implement `extract(domain, config)`. AI providers
implement `generate(prompt)`. Providers used by Chat also implement
`complete_text(prompt)`. Register metadata with a `ProviderDefinition`
instead of adding provider-specific conditionals to the analysis pipeline.

Users can still pass implementations directly:

```python
result = analyze_domain("example.com", providers=[MyExtractionProvider()])
```
