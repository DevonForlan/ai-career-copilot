"""Secrets: Windows Credential Manager via `keyring`; OAuth token sets Fernet-encrypted in SQLite.

- API keys / client secrets (small) → keyring entries under service "ai-career-copilot".
- OAuth token sets (can exceed the 2560-byte Credential Manager blob) → encrypted in `oauth_token`;
  only the Fernet key is in keyring (DECISION_LOG D-013).
- No plaintext fallback: if keyring is unavailable, secret operations raise SecretStoreUnavailable.
Tests inject an in-memory backend via `use_backend()`.
"""
from __future__ import annotations

import json
import sqlite3

SERVICE = "ai-career-copilot"
KNOWN = {
    "anthropic_api_key": "Anthropic API key",
    "openai_api_key": "OpenAI API key",
    "linkedin_client_id": "LinkedIn Client ID",
    "linkedin_client_secret": "LinkedIn Client Secret",
}
_FERNET_NAME = "fernet_key"
_backend = None


class SecretStoreUnavailable(RuntimeError):
    pass


class MemoryBackend:
    def __init__(self):
        self.data = {}

    def get_password(self, service, name):
        return self.data.get((service, name))

    def set_password(self, service, name, value):
        self.data[(service, name)] = value

    def delete_password(self, service, name):
        self.data.pop((service, name), None)


def use_backend(backend) -> None:
    global _backend
    _backend = backend


def _kr():
    if _backend is not None:
        return _backend
    try:
        import keyring
        from keyring.backends import fail
        if isinstance(keyring.get_keyring(), fail.Keyring):
            raise SecretStoreUnavailable("no keyring backend available")
        return keyring
    except ImportError as e:
        raise SecretStoreUnavailable("keyring not installed") from e


def get(name: str) -> str | None:
    return _kr().get_password(SERVICE, name)


def set(name: str, value: str) -> None:  # noqa: A001 — mirrors keyring API
    if not value:
        raise ValueError("empty secret")
    _kr().set_password(SERVICE, name, value)


def delete(name: str) -> None:
    try:
        _kr().delete_password(SERVICE, name)
    except Exception:  # noqa: BLE001 — deleting a missing entry is fine
        pass


def status() -> dict[str, bool]:
    """Which secrets are configured — never returns values."""
    try:
        return {k: bool(get(k)) for k in KNOWN}
    except SecretStoreUnavailable:
        return {k: False for k in KNOWN}


def masked(name: str) -> str:
    v = get(name)
    return "" if not v else (v[:4] + "…" + v[-2:] if len(v) > 10 else "••••")


def _fernet():
    from cryptography.fernet import Fernet
    key = get(_FERNET_NAME)
    if not key:
        key = Fernet.generate_key().decode()
        set(_FERNET_NAME, key)
    return Fernet(key.encode())


def save_token(conn: sqlite3.Connection, provider: str, token: dict, subject: str | None = None,
               expires_at: str | None = None) -> None:
    ct = _fernet().encrypt(json.dumps(token).encode())
    conn.execute("""INSERT INTO oauth_token(provider, ciphertext, scope, subject, expires_at) VALUES (?,?,?,?,?)
                    ON CONFLICT(provider) DO UPDATE SET ciphertext=excluded.ciphertext, scope=excluded.scope,
                    subject=excluded.subject, expires_at=excluded.expires_at,
                    created_at=strftime('%Y-%m-%dT%H:%M:%SZ','now')""",
                 (provider, ct, token.get("scope"), subject, expires_at))


def load_token(conn: sqlite3.Connection, provider: str) -> dict | None:
    row = conn.execute("SELECT ciphertext FROM oauth_token WHERE provider=?", (provider,)).fetchone()
    if not row:
        return None
    return json.loads(_fernet().decrypt(row["ciphertext"]))


def token_info(conn: sqlite3.Connection, provider: str) -> dict | None:
    row = conn.execute("SELECT scope, subject, expires_at, created_at FROM oauth_token WHERE provider=?", (provider,)).fetchone()
    return dict(row) if row else None
