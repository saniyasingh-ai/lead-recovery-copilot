"""CORS configuration tests for credentialed browser sessions."""

import os

os.environ.setdefault("MONGO_URL", "mongodb://127.0.0.1:27017")
os.environ.setdefault("DB_NAME", "lead_recovery_auth_tests")

import pytest

import server


def test_cors_is_disabled_for_unspecified_origins(monkeypatch):
    monkeypatch.delenv("CORS_ORIGINS", raising=False)

    assert server._cors_origins() == []


def test_cors_accepts_only_explicit_origins(monkeypatch):
    monkeypatch.setenv(
        "CORS_ORIGINS",
        " https://app.example.com/ , https://admin.example.com ",
    )

    assert server._cors_origins() == [
        "https://app.example.com",
        "https://admin.example.com",
    ]


def test_cors_rejects_wildcard_with_credentials(monkeypatch):
    monkeypatch.setenv("CORS_ORIGINS", "*")

    with pytest.raises(RuntimeError, match="cannot contain"):
        server._cors_origins()
