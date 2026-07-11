# Providers

Extraction providers implement:

```python
provider.extract(domain, config)
```

Built-in providers:

- `RequestsProvider`: fetches the current website with `requests`.
- `FirecrawlProvider`: optional hosted extraction when `FIRECRAWL_KEY` is set.
- `CommonCrawlProvider`: uses the Common Crawl index and byte-range WARC downloads.

LLM providers implement:

```python
provider.generate(prompt)
```

Built-in LLM providers:

- `NoopLLMProvider`: default, no model call.
- `OllamaProvider`: optional local model provider.

Users can pass their own providers to `analyze_domain(..., providers=[...])`.
