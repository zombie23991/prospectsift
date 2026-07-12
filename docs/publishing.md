# Publishing

This document is a maintainer runbook. Publishing must use an independent,
allowlisted export. Do not make a repository public in place: hidden branches,
tags, pull requests, actions, and Git objects may retain internal history.

## Release Gate

Before creating an export:

- [ ] Working tree scope is understood and reviewed.
- [ ] Version matches `pyproject.toml`, `prospectsift.__version__`, sidebar, and changelog.
- [ ] `LICENSE` is the canonical Apache-2.0 text and `NOTICE` is included.
- [ ] README installation and security statements match current behavior.
- [ ] No credentials, real data, databases, CSV, logs, HTML captures, or local paths are tracked.
- [ ] Provider keys used during development have been rotated.
- [ ] `ruff`, `mypy`, `pytest`, build, and export dry run pass.
- [ ] Wheel and sdist contents have been inspected.
- [ ] Private vulnerability reporting is enabled on the destination repository.
- [ ] Branch protection and required CI checks are configured.

## Create The Export

```bash
python scripts/export_public_repo.py --dry-run
python scripts/export_public_repo.py --output ../prospectsift-release
```

The command refuses to replace an existing destination. Review it first. To
intentionally regenerate a disposable export:

```bash
python scripts/export_public_repo.py --output ../prospectsift-release --force
```

The export script copies only paths listed in `public-export.yml`, scans text for
internal references and sensitive patterns, and initializes a new `main` branch.
It never configures a remote or pushes.

## Validate The Export

From the exported directory:

```bash
python -m venv .venv
python -m pip install -e ".[dev,web]"
ruff check src tests examples scripts
mypy src/prospectsift
pytest
python -m build
prospectsift --help
```

Inspect package files:

```bash
python -m zipfile -l dist/prospectsift-0.1.0-py3-none-any.whl
tar -tf dist/prospectsift-0.1.0.tar.gz
```

## Publish GitHub

Create a new empty repository, configure protection on `main`, then add only that
repository as the export's remote:

```bash
git add -A
git commit -m "Release ProspectSift 0.1.0"
git remote add origin <PUBLIC_REPOSITORY_URL>
git push -u origin main
```

Never use `git push --all`, `git push --mirror`, or an unreviewed `git push --tags`
during migration.

## Publish PyPI

The `prospectsift` name should be checked again immediately before release. Use
PyPI Trusted Publishing from a protected GitHub environment instead of storing a
long-lived PyPI token. Test the wheel in a fresh environment before publishing.

Publishing artifacts is intentionally not automated until repository ownership,
the PyPI project, and the protected release environment are configured.

## Repository Settings

- Require pull requests and passing CI for `main`.
- Block force pushes and branch deletion.
- Require review conversation resolution.
- Enable Dependabot alerts and security updates.
- Enable secret scanning and push protection where available.
- Enable private vulnerability reporting.
- Delete merged branches automatically.
