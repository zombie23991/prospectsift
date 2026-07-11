# Architecture

ProspectSift is split into a side-effect-free core and optional applications.

- `src/prospectsift/api.py` exposes the public Python API.
- `domains/` normalizes inputs.
- `extraction/` parses HTML and selects relevant links.
- `providers/` contains extraction and LLM provider interfaces plus implementations.
- `signals/` detects public signals from extracted pages.
- `scoring/` turns signals into a transparent score.
- `storage/` provides optional persistence.
- `exporters/` writes explicit exports.
- `examples/web_app/` is a FastAPI demo that consumes the public API.

The core does not depend on FastAPI, Jinja2, SQLite, or a local LLM. Those are optional layers.
