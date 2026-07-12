# Providers

`ProviderRegistry` is the catalogue for provider metadata, required credentials,
documentation, and low-cost connection checks.

## Extraction

| Provider | Credential | Use |
| --- | --- | --- |
| Requests | None | Current public HTML with robots and rate-limit settings |
| Common Crawl | None | Archived HTML fallback using a configured index |
| Firecrawl | `FIRECRAWL_API_KEY` | Hosted extraction through the user's account |

Extraction order is configurable. A provider failure can fall through to the next
provider; partial evidence and errors remain visible in the result.

## Discovery

Manual domains and files require no provider. Natural-language discovery uses
SerpAPI and `SERPAPI_API_KEY`. Discovery filters duplicate and non-official domains
before starting normal analysis.

## AI

AI is disabled by default. Deterministic extraction and scoring remain complete
without it.

| Mode | Typical use | Credential |
| --- | --- | --- |
| Ollama | Local model | None |
| AI API / OpenAI | OpenAI models | `PROSPECTSIFT_AI_API_KEY` or `OPENAI_API_KEY` |
| AI API / Anthropic | Claude models | `PROSPECTSIFT_AI_API_KEY` or `ANTHROPIC_API_KEY` |
| AI API / Gemini | Gemini models | `PROSPECTSIFT_AI_API_KEY` or `GEMINI_API_KEY` |
| OpenAI-compatible | Custom compatible endpoint | `PROSPECTSIFT_OPENAI_COMPATIBLE_API_KEY` |

The AI API adapter translates requests and responses for supported vendors. A
custom endpoint must match the configured protocol; choosing a vendor name alone
does not make an arbitrary endpoint compatible.

## Health Checks

```bash
prospectsift providers list
prospectsift providers check
prospectsift providers check firecrawl
```

Checks use short timeouts and do not start research jobs. Status values are
`Connected`, `Configured`, `Not configured`, `Unavailable`, `Invalid credentials`,
or `Misconfigured`. Errors are redacted before reaching CLI or UI.

## Implementing A Provider

Extraction providers implement `extract(domain, config)`. AI providers implement
`generate(prompt)` and Chat-capable providers also implement
`complete_text(prompt)`. Register UI and health metadata with a
`ProviderDefinition` rather than adding conditionals to the pipeline.

Use a narrow HTTP timeout, identify retry behavior, redact provider errors, and
add synthetic tests for success, timeout, invalid responses, and authentication
failure.
