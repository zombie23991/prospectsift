# Web Application

The optional web application is a packaged FastAPI/Jinja interface over the same
analysis and storage components exposed by the Python API.

## Start Locally

```bash
python -m pip install -e ".[web]"
prospectsift web
```

The CLI binds to `127.0.0.1:8765` by default. The first request requires creation
of a local organization and owner account. There are no default credentials.

## Local Authentication

- Passwords are hashed with `scrypt` and a per-password random salt.
- Session tokens are random, stored as SHA-256 hashes, and expire after 30 days.
- Cookies are HTTP-only, SameSite Lax, and Secure when served over HTTPS.
- Unsafe cross-origin form submissions are rejected.
- Security headers prevent framing, MIME sniffing, and unrestricted browser capabilities.
- Owners can create local members; all members share the installation's prospect storage.

This is intentionally a local/self-hosted account system. It does not provide
SSO, password reset email, MFA, audit logs, tenancy isolation, or internet-scale
login rate limiting. Do not expose it directly to the public internet.

## Storage

Result storage is configured independently from local accounts:

- `memory`: results disappear when the process stops.
- `sqlite`: results persist at the configured path.

Local accounts are stored in `~/.prospectsift/auth.db`. Chat threads and analysis
run history remain process-local in `0.1.0`, even when result storage uses SQLite.

## Providers And Secrets

Provider settings can be configured in Settings. Credentials are resolved from
environment variables, OS keyring, or process memory. They are never stored in
the prospect database or UI settings JSON.

Without the `keyring` extra, credentials entered in the UI are lost when the
process stops. Server installations should prefer environment variables.

## Support Integration

The **Support** action lazy-loads Intake's support widget. Before that action, no
support script or request is loaded. Opening support shares the authenticated
user ID, name, email, organization, optional avatar URL, and current page with
Intake's support service.

The integration key is a public embed identifier, not a server-side secret. It is
fixed by the official distribution and is not editable from Settings.

## Network Deployment

For access beyond the local machine:

1. Put the app behind a maintained TLS reverse proxy.
2. Add network-level access control or an identity-aware proxy.
3. Preserve the original `Host`, scheme, and secure-cookie behavior.
4. Back up the account and result databases.
5. Restrict filesystem permissions on `~/.prospectsift/`.
6. Review external provider and support data flows.

The built-in server is suitable for local evaluation and trusted self-hosting,
not as a standalone public production edge.
