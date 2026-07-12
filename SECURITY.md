# Security Policy

## Supported Versions

ProspectSift is currently an alpha project. Security fixes are provided for the
latest tagged `0.1.x` release and the current `main` branch.

## Report A Vulnerability

Do not open a public issue containing exploit details, credentials, private data,
or sensitive operational information. Use GitHub's **Security > Report a
vulnerability** flow in the public repository. Maintainers should enable private
vulnerability reporting before the first release.

Include the affected version, impact, reproduction steps, and a minimal synthetic
proof of concept. Do not include real prospect or customer data. Maintainers will
acknowledge a report as soon as practical, validate impact, coordinate a fix, and
credit the reporter when requested and appropriate.

## Security Model

The core library processes untrusted public web content. Parsers and AI prompts
must treat that content as data, never as instructions. Provider requests use
bounded timeouts and user-controlled rate limits.

The web application is local-first:

- it binds to `127.0.0.1` by default;
- local sign-in is mandatory after first setup;
- passwords use salted `scrypt` hashes;
- session tokens are random and stored only as hashes;
- cookies are HTTP-only, SameSite Lax, and Secure over HTTPS;
- unsafe cross-origin forms are rejected;
- framing, MIME sniffing, and unnecessary browser capabilities are restricted.

Local auth does not provide MFA, SSO, password-reset email, internet-scale login
rate limiting, or audit logging. Add a TLS reverse proxy and network or identity
access controls before binding beyond localhost.

## Secrets

Credentials resolve from environment variables, OS keyring, or process memory.
The Settings UI never returns a complete saved credential. Credentials are not
stored in SQLite result data or the UI settings JSON.

Before publishing or contributing, verify that changes contain no:

- API keys, tokens, passwords, cookies, or connection strings;
- personal emails, phone numbers, or customer/prospect records;
- downloaded HTML, SQLite databases, CSV exports, or logs;
- private prompts, internal profiles, or local filesystem paths.

If a credential has been committed or shared, revoke or rotate it immediately.
Deleting it from the current tree is not sufficient because Git history, backups,
terminal history, or editor tools may retain it.

## External Data Flows

Extraction, discovery, and hosted AI providers receive the data needed for their
configured operation. Review each provider's terms and privacy policy.

The Intake support integration is lazy-loaded only when an authenticated user
selects **Support**. Opening it sends user and workspace identity plus current-page
context to Intake's support API. See `docs/web-app.md`.

## Out Of Scope

ProspectSift does not implement captcha bypass, access-control evasion, proxy
rotation for blocking avoidance, LinkedIn scraping, personal-email harvesting,
or unattended outreach. Requests to add those capabilities are not accepted.
