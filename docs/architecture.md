# Architecture

ProspectSift is split into a side-effect-free core and optional applications.

- `src/prospectsift/api.py` exposes the public Python API.
- `domains/` normalizes inputs.
- `extraction/` parses HTML and selects relevant links.
- `providers/` contains extraction and LLM provider interfaces plus implementations.
- `config.py` owns typed settings and source precedence through `SettingsResolver`.
- `secrets.py` separates environment, keyring, and session-only credentials.
- `providers/registry.py` owns provider metadata and health checks.
- `signals/` detects public signals from extracted pages.
- Configurable research fields define structured company information requested from AI.
- `scoring/` turns signals into a transparent score.
- `storage/` provides optional persistence.
- `exporters/` writes explicit exports.
- `prospectsift/web/` is an optional packaged FastAPI/Jinja application that
  consumes the public API; `examples/web_app/` provides a development wrapper.

The core does not depend on FastAPI, Jinja2, SQLite, or a local LLM. Those are optional layers.

The UI never imports extraction internals directly except to select a public
provider implementation for an explicit run. Configuration and secret storage
remain reusable outside the web application.
