# Security

Do not report security issues in public issues if they include exploit details,
credentials, private data, or sensitive operational information.

Before publishing or contributing, verify that changes do not include:

- API keys, tokens, passwords, cookies or connection strings
- personal emails or phone numbers
- downloaded HTML or generated research data
- SQLite databases, CSV exports or logs
- private profiles or internal prompts
- local filesystem paths

If a credential has been committed or shared, revoke or rotate it immediately.

Before a public release, rotate any credential that has existed in a local
`.env` file even when Git history and the public export are clean. This reduces
the risk from terminal history, backups, editor extensions, and old local logs.

The Settings UI never returns a complete credential after saving. Without the
optional keyring extra, credentials are session-only and are not written to
SQLite or the UI settings file.

ProspectSift does not attempt to bypass captchas, rotate proxies to evade
blocking, scrape LinkedIn, or collect personal emails.
