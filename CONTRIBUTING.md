# Contributing

ProspectSift welcomes focused bug fixes, documentation improvements, provider
integrations, accessibility work, and well-tested product changes.

By submitting a contribution, you agree that it is licensed under Apache-2.0 and
that you have the right to submit it. Follow `CODE_OF_CONDUCT.md` in all project
spaces.

## Before Starting

Search existing issues and pull requests. For broad API changes, storage format
changes, new production dependencies, or major UI restructuring, open a proposal
before implementation.

Read `AGENTS.md` whether or not you use a coding assistant. It is the canonical
engineering, security, and validation guide.

## Development Setup

```bash
git clone https://github.com/zombie23991/prospectsift.git
cd prospectsift
python -m venv .venv
python -m pip install -e ".[dev,web,ollama,firecrawl,serpapi,keyring]"
```

Activate `.venv/bin/activate` on macOS/Linux or
`.venv\Scripts\Activate.ps1` on Windows.

## Tests

Run focused tests while iterating. Before opening a pull request:

```bash
ruff check src tests examples scripts
mypy src/prospectsift
pytest
python -m build
python scripts/export_public_repo.py --dry-run
```

After JavaScript changes:

```bash
node --check src/prospectsift/web/static/js/app.js
```

Frontend changes should also be checked with keyboard navigation, reduced motion,
and desktop/mobile browser viewports when browser automation is available.

## Fixtures And Data

Use synthetic HTML, reserved domains such as `example.com`, and temporary
directories. Do not commit real company research, customer data, generated CSV,
downloaded HTML, databases, logs, `.env`, tokens, or personal contact data.

Network integrations need mocked unit coverage and narrowly scoped integration
tests. Tests must not require paid accounts or mutate external services.

## Code Expectations

- Follow existing typed models and provider interfaces.
- Keep the core independent from the web framework.
- Add tests for fixes and public behavior.
- Preserve backward compatibility or document a deliberate break.
- Redact provider and authentication errors shown to users.
- Update README, changelog, and relevant docs with behavior changes.
- Keep UI controls accessible and use centralized design tokens.

## Pull Requests

Create a focused branch in your fork and open against `main`. The PR should state:

- the problem and chosen approach;
- user-visible and API behavior changes;
- tests run and results;
- security, data, migration, and accessibility considerations;
- screenshots for meaningful UI changes.

Do not mix unrelated refactors into a behavioral change. Maintainers may request
smaller commits or additional tests before review.

## Reporting Security Issues

Follow `SECURITY.md`. Never publish exploit details or credentials in an issue.
