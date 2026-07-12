# Architecture

ProspectSift separates a reusable, typed analysis core from optional interfaces
and external providers.

## Layers

### Public API

`src/prospectsift/api.py` exposes domain analysis, multi-domain analysis,
discovery, extraction, scoring, and explicit export. The CLI and web application
consume the same models and provider interfaces.

### Configuration And Secrets

`config.py` owns immutable settings and source precedence. `secrets.py` resolves
credentials independently through environment, keyring, and memory stores. A
setting can identify a provider without exposing its credential.

### Providers

- `providers/discovery/`: turns a natural-language query into official domains.
- `providers/extraction/`: returns public page content from live sites or archives.
- `providers/llm/`: optional semantic research, message generation, and Chat.
- `providers/registry.py`: metadata and low-cost health checks for interfaces.

Provider failures cross a documented boundary and become typed or redacted errors.
The core pipeline does not contain vendor-specific branches.

### Research And Scoring

HTML parsing and link selection live in `extraction/`. Signal detectors use public
page evidence. `scoring/` converts those signals into a deterministic breakdown
and category. AI may populate configured research fields and messages but does
not replace the default score.

### Storage

The `StorageBackend` protocol supports memory and SQLite implementations. Typed
`ResearchResult` objects define the persistence and export contract. SQLite
deserialization handles current and legacy payload shapes.

### Web Application

`prospectsift/web/` contains:

- FastAPI routes and provider orchestration in `app.py`;
- local organizations, users, password hashes, and sessions in `auth.py`;
- concurrency-safe process-local Chat and run state in `state.py`;
- packaged Jinja templates and static assets.

Analysis runs execute in a bounded thread pool. Results can persist through the
configured storage backend; run metadata and Chat threads do not persist in 0.1.0.

Chat has two modes. A prospect thread emphasizes one result, while a workspace
thread has compact context for every saved result. Both treat extracted text as
untrusted and include at most the last eight conversation messages.

## Dependency Direction

```text
web / CLI
    -> public API, config, providers, storage
        -> typed models, extraction, signals, scoring
```

The reusable core does not depend on FastAPI, Jinja, local authentication, or a
specific AI provider. New interfaces should depend inward rather than moving UI
or framework concerns into the core.

## Extension Points

- Implement extraction providers through the existing extraction protocol.
- Implement AI generation and `complete_text` for Chat-capable providers.
- Implement `StorageBackend` for alternative result persistence.
- Add scoring profiles without changing provider code.
- Add research fields through configuration rather than schema forks.
