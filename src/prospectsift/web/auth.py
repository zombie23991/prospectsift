from __future__ import annotations

import hashlib
import hmac
import re
import secrets
import sqlite3
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from urllib.parse import urlsplit

EMAIL_PATTERN = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


@dataclass(frozen=True)
class LocalUser:
    id: int
    organization_id: int
    name: str
    email: str
    role: str
    avatar_url: str = ""


@dataclass(frozen=True)
class LocalOrganization:
    id: int
    name: str
    slug: str


class LocalAuthStore:
    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self._init_db()

    def has_users(self) -> bool:
        with self._connect() as connection:
            row = connection.execute("SELECT 1 FROM users LIMIT 1").fetchone()
        return row is not None

    def create_owner(
        self, organization_name: str, name: str, email: str, password: str
    ) -> tuple[LocalUser, LocalOrganization]:
        clean_org = _required_text(organization_name, "organization name", 80)
        clean_name = _required_text(name, "name", 80)
        clean_email = _email(email)
        password_hash, salt = _password_credentials(password)
        now = datetime.now(UTC).isoformat()
        with self._connect() as connection:
            if connection.execute("SELECT 1 FROM users LIMIT 1").fetchone():
                raise ValueError("This local workspace already has an owner")
            organization_id = connection.execute(
                "INSERT INTO organizations (name, slug, created_at) VALUES (?, ?, ?)",
                (clean_org, _slug(clean_org), now),
            ).lastrowid
            if organization_id is None:
                raise RuntimeError("Could not create organization")
            user_id = connection.execute(
                """
                INSERT INTO users (
                    organization_id, name, email, password_hash, password_salt, role, created_at
                ) VALUES (?, ?, ?, ?, ?, 'owner', ?)
                """,
                (organization_id, clean_name, clean_email, password_hash, salt, now),
            ).lastrowid
            if user_id is None:
                raise RuntimeError("Could not create user")
        return (
            LocalUser(user_id, organization_id, clean_name, clean_email, "owner"),
            LocalOrganization(organization_id, clean_org, _slug(clean_org)),
        )

    def create_member(
        self,
        organization_id: int,
        name: str,
        email: str,
        password: str,
        role: str = "member",
    ) -> LocalUser:
        clean_name = _required_text(name, "name", 80)
        clean_email = _email(email)
        clean_role = role if role in {"owner", "member"} else "member"
        password_hash, salt = _password_credentials(password)
        try:
            with self._connect() as connection:
                user_id = connection.execute(
                    """
                    INSERT INTO users (
                        organization_id, name, email, password_hash, password_salt, role, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        organization_id,
                        clean_name,
                        clean_email,
                        password_hash,
                        salt,
                        clean_role,
                        datetime.now(UTC).isoformat(),
                    ),
                ).lastrowid
        except sqlite3.IntegrityError as exc:
            raise ValueError("An account with this email already exists") from exc
        if user_id is None:
            raise RuntimeError("Could not create user")
        return LocalUser(user_id, organization_id, clean_name, clean_email, clean_role)

    def authenticate(self, email: str, password: str) -> LocalUser | None:
        try:
            clean_email = _email(email)
        except ValueError:
            return None
        with self._connect() as connection:
            row = connection.execute(
                """
                SELECT id, organization_id, name, email, password_hash, password_salt, role,
                       avatar_url
                FROM users WHERE email = ?
                """,
                (clean_email,),
            ).fetchone()
        if row is None or not _verify_password(password, row[4], row[5]):
            return None
        return _user(row)

    def create_session(self, user_id: int, days: int = 30) -> str:
        token = secrets.token_urlsafe(32)
        expires_at = (datetime.now(UTC) + timedelta(days=days)).isoformat()
        with self._connect() as connection:
            connection.execute(
                "INSERT INTO sessions (token_hash, user_id, expires_at) VALUES (?, ?, ?)",
                (_token_hash(token), user_id, expires_at),
            )
            connection.execute(
                "DELETE FROM sessions WHERE expires_at <= ?", (datetime.now(UTC).isoformat(),)
            )
        return token

    def user_for_session(self, token: str) -> LocalUser | None:
        if not token:
            return None
        now = datetime.now(UTC).isoformat()
        with self._connect() as connection:
            row = connection.execute(
                """
                SELECT users.id, users.organization_id, users.name, users.email,
                       users.password_hash, users.password_salt, users.role, users.avatar_url
                FROM sessions JOIN users ON users.id = sessions.user_id
                WHERE sessions.token_hash = ? AND sessions.expires_at > ?
                """,
                (_token_hash(token), now),
            ).fetchone()
        return _user(row) if row else None

    def delete_session(self, token: str) -> None:
        if not token:
            return
        with self._connect() as connection:
            connection.execute("DELETE FROM sessions WHERE token_hash = ?", (_token_hash(token),))

    def organization(self, organization_id: int) -> LocalOrganization | None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT id, name, slug FROM organizations WHERE id = ?", (organization_id,)
            ).fetchone()
        return LocalOrganization(*row) if row else None

    def update_organization(self, organization_id: int, name: str) -> LocalOrganization:
        clean_name = _required_text(name, "organization name", 80)
        slug = _slug(clean_name)
        with self._connect() as connection:
            connection.execute(
                "UPDATE organizations SET name = ?, slug = ? WHERE id = ?",
                (clean_name, slug, organization_id),
            )
        return LocalOrganization(organization_id, clean_name, slug)

    def update_user(
        self, user_id: int, name: str, email: str, avatar_url: str = ""
    ) -> LocalUser:
        clean_name = _required_text(name, "name", 80)
        clean_email = _email(email)
        clean_avatar = _avatar_url(avatar_url)
        try:
            with self._connect() as connection:
                connection.execute(
                    "UPDATE users SET name = ?, email = ?, avatar_url = ? WHERE id = ?",
                    (clean_name, clean_email, clean_avatar, user_id),
                )
                row = connection.execute(
                    """
                    SELECT id, organization_id, name, email, password_hash, password_salt, role,
                           avatar_url FROM users WHERE id = ?
                    """,
                    (user_id,),
                ).fetchone()
        except sqlite3.IntegrityError as exc:
            raise ValueError("An account with this email already exists") from exc
        if row is None:
            raise ValueError("Account not found")
        return _user(row)

    def change_password(self, user_id: int, current_password: str, new_password: str) -> None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT password_hash, password_salt FROM users WHERE id = ?", (user_id,)
            ).fetchone()
            if row is None or not _verify_password(current_password, str(row[0]), str(row[1])):
                raise ValueError("Current password is incorrect")
            password_hash, salt = _password_credentials(new_password)
            connection.execute(
                "UPDATE users SET password_hash = ?, password_salt = ? WHERE id = ?",
                (password_hash, salt, user_id),
            )

    def list_users(self, organization_id: int) -> list[LocalUser]:
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT id, organization_id, name, email, password_hash, password_salt, role,
                       avatar_url FROM users WHERE organization_id = ? ORDER BY role DESC, name
                """,
                (organization_id,),
            ).fetchall()
        return [_user(row) for row in rows]

    def _init_db(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS organizations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    slug TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    organization_id INTEGER NOT NULL REFERENCES organizations(id),
                    name TEXT NOT NULL,
                    email TEXT NOT NULL UNIQUE COLLATE NOCASE,
                    password_hash TEXT NOT NULL,
                    password_salt TEXT NOT NULL,
                    role TEXT NOT NULL DEFAULT 'member',
                    avatar_url TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS sessions (
                    token_hash TEXT PRIMARY KEY,
                    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    expires_at TEXT NOT NULL
                );
                """
            )

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.path, timeout=30)


def _password_credentials(password: str) -> tuple[str, str]:
    if len(password) < 10 or len(password) > 128:
        raise ValueError("Password must contain between 10 and 128 characters")
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1)
    return digest.hex(), salt.hex()


def _verify_password(password: str, expected_hash: str, salt: str) -> bool:
    try:
        digest = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=2**14, r=8, p=1)
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(digest.hex(), expected_hash)


def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _required_text(value: str, label: str, maximum: int) -> str:
    clean = " ".join(value.split())
    if not clean or len(clean) > maximum:
        raise ValueError(f"Enter a valid {label}")
    return clean


def _email(value: str) -> str:
    clean = value.strip().casefold()
    if len(clean) > 254 or not EMAIL_PATTERN.fullmatch(clean):
        raise ValueError("Enter a valid email address")
    return clean


def _slug(value: str) -> str:
    clean = re.sub(r"[^a-z0-9]+", "-", value.casefold()).strip("-")
    return clean[:60] or "workspace"


def _avatar_url(value: str) -> str:
    clean = value.strip()
    if not clean:
        return ""
    parsed = urlsplit(clean)
    local_http = parsed.scheme == "http" and parsed.hostname in {"127.0.0.1", "::1", "localhost"}
    if len(clean) > 500 or not parsed.netloc or (parsed.scheme != "https" and not local_http):
        raise ValueError("Avatar URL must use HTTPS or local HTTP")
    return clean


def _user(row: tuple[object, ...]) -> LocalUser:
    return LocalUser(
        id=int(str(row[0])),
        organization_id=int(str(row[1])),
        name=str(row[2]),
        email=str(row[3]),
        role=str(row[6]),
        avatar_url=str(row[7]),
    )
