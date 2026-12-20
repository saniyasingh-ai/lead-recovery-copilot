"""Focused unit tests for session-token and password-handling security.

These tests do not call MongoDB or mutate the shared preview database.
Run from backend/ with: pytest tests/test_auth_security.py
"""

import os
from datetime import datetime, timedelta, timezone

# lib.db requires these settings at import time. Unit tests below never connect to Mongo.
os.environ.setdefault("MONGO_URL", "mongodb://127.0.0.1:27017")
os.environ.setdefault("DB_NAME", "lead_recovery_auth_tests")

import jwt
from fastapi import Response
from starlette.requests import Request

from lib import auth


def _request_with_cookie(token: str) -> Request:
    return Request(
        {
            "type": "http",
            "http_version": "1.1",
            "method": "GET",
            "scheme": "http",
            "path": "/api/auth/me",
            "raw_path": b"/api/auth/me",
            "query_string": b"",
            "headers": [(b"cookie", f"{auth.SESSION_COOKIE}={token}".encode())],
            "client": ("testclient", 50000),
            "server": ("testserver", 80),
        }
    )


def test_secret_requires_a_configured_key(monkeypatch):
    monkeypatch.delenv("JWT_SECRET", raising=False)

    try:
        auth._secret()
    except RuntimeError as exc:
        assert "at least 32 characters" in str(exc)
    else:
        raise AssertionError("Missing JWT_SECRET must fail closed.")


def test_secret_rejects_short_key(monkeypatch):
    monkeypatch.setenv("JWT_SECRET", "too-short")

    try:
        auth._secret()
    except RuntimeError:
        pass
    else:
        raise AssertionError("A short JWT_SECRET must be rejected.")


def test_session_token_contains_owner_and_expiry(monkeypatch):
    monkeypatch.setenv("JWT_SECRET", "test-secret-that-is-at-least-32-chars")
    token = auth.create_session_token({"id": "owner-123", "email": "owner@example.com"})
    payload = jwt.decode(
        token,
        "test-secret-that-is-at-least-32-chars",
        algorithms=[auth.JWT_ALGORITHM],
    )

    assert payload["sub"] == "owner-123"
    assert payload["email"] == "owner@example.com"
    assert payload["exp"] > datetime.now(timezone.utc).timestamp()


def test_expired_session_is_rejected(monkeypatch):
    secret = "test-secret-that-is-at-least-32-chars"
    monkeypatch.setenv("JWT_SECRET", secret)
    expired = jwt.encode(
        {
            "sub": "owner-123",
            "email": "owner@example.com",
            "exp": datetime.now(timezone.utc) - timedelta(minutes=1),
        },
        secret,
        algorithm=auth.JWT_ALGORITHM,
    )

    assert auth._decode(_request_with_cookie(expired)) is None


def test_tampered_session_is_rejected(monkeypatch):
    monkeypatch.setenv("JWT_SECRET", "test-secret-that-is-at-least-32-chars")
    token = auth.create_session_token({"id": "owner-123", "email": "owner@example.com"})
    header, payload, signature = token.split(".")
    replacement = "a" if signature[0] != "a" else "b"
    tampered = ".".join((header, payload, replacement + signature[1:]))

    assert auth._decode(_request_with_cookie(tampered)) is None


def test_session_cookie_is_http_only_secure_and_same_site_lax(monkeypatch):
    monkeypatch.delenv("COOKIE_SECURE", raising=False)
    response = Response()
    auth.set_session_cookie(response, "example-token")
    cookie = next(value.decode() for key, value in response.raw_headers if key.lower() == b"set-cookie")

    assert "httponly" in cookie.lower()
    assert "secure" in cookie.lower()
    assert "samesite=lax" in cookie.lower()


def test_session_token_carries_owner_session_version(monkeypatch):
    monkeypatch.setenv("JWT_SECRET", "test-secret-that-is-at-least-32-chars")
    token = auth.create_session_token(
        {"id": "owner-123", "email": "owner@example.com", "session_version": 4}
    )
    payload = jwt.decode(
        token,
        "test-secret-that-is-at-least-32-chars",
        algorithms=[auth.JWT_ALGORITHM],
    )

    assert payload["ver"] == 4


def test_old_session_version_is_rejected_after_logout():
    assert auth._session_version_matches({"ver": 0}, {"session_version": 0})
    assert not auth._session_version_matches({"ver": 0}, {"session_version": 1})
    # Tokens issued before the version claim remain valid until the first revocation.
    assert auth._session_version_matches({}, {"session_version": 0})
    assert not auth._session_version_matches({}, {"session_version": 1})


def test_password_hash_verifies_and_malformed_hash_fails():
    password_hash = auth.hash_password("correct horse battery staple")

    assert auth.verify_password("correct horse battery staple", password_hash)
    assert not auth.verify_password("wrong password", password_hash)
    assert not auth.verify_password("not-a-valid-hash", "not-a-valid-hash")
