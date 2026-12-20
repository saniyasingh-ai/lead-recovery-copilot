"""Route-level authentication checks using mocked owner storage."""

import os

os.environ.setdefault("MONGO_URL", "mongodb://127.0.0.1:27017")
os.environ.setdefault("DB_NAME", "lead_recovery_auth_tests")
os.environ.setdefault("JWT_SECRET", "route-test-secret-that-is-at-least-32-chars")

import pytest
from fastapi import HTTPException, Response
from starlette.requests import Request

from lib.auth import get_current_owner, hash_password
from models.auth import LoginRequest
from routers import auth as auth_routes


def _request() -> Request:
    return Request(
        {
            "type": "http",
            "http_version": "1.1",
            "method": "POST",
            "scheme": "http",
            "path": "/api/auth/login",
            "raw_path": b"/api/auth/login",
            "query_string": b"",
            "headers": [],
            "client": ("127.0.0.1", 50123),
            "server": ("testserver", 80),
        }
    )


@pytest.mark.asyncio
async def test_login_sets_session_cookie_for_valid_credentials(monkeypatch):
    owner = {
        "id": "owner-route-test",
        "email": "owner@example.com",
        "password_hash": hash_password("a-strong-test-password"),
        "session_version": 0,
    }

    async def find_one(query):
        assert query == {"email": "owner@example.com"}
        return owner

    class FakeOwners:
        async def find_one(self, query):
            return await find_one(query)

    class FakeDB:
        owners = FakeOwners()

    monkeypatch.setattr(auth_routes, "db", FakeDB())
    response = Response()

    result = await auth_routes.login(
        LoginRequest(email="owner@example.com", password="a-strong-test-password"),
        _request(),
        response,
    )

    assert result.id == owner["id"]
    assert any(key.lower() == b"set-cookie" for key, _ in response.raw_headers)


@pytest.mark.asyncio
async def test_login_rejects_invalid_credentials(monkeypatch):
    async def find_one(_query):
        return None

    class FakeOwners:
        async def find_one(self, query):
            return await find_one(query)

    class FakeDB:
        owners = FakeOwners()

    monkeypatch.setattr(auth_routes, "db", FakeDB())

    with pytest.raises(HTTPException) as exc:
        await auth_routes.login(
            LoginRequest(email="owner@example.com", password="wrong-password"),
            _request(),
            Response(),
        )

    assert exc.value.status_code == 401


@pytest.mark.asyncio
async def test_protected_dependency_rejects_missing_session():
    with pytest.raises(HTTPException) as exc:
        await get_current_owner(_request())

    assert exc.value.status_code == 401


@pytest.mark.asyncio
async def test_logout_increments_session_version(monkeypatch):
    updates = []

    class Owners:
        async def update_one(self, query, update):
            updates.append((query, update))

    class FakeDB:
        owners = Owners()

    monkeypatch.setattr(auth_routes, "db", FakeDB())
    response = Response()

    await auth_routes.logout(
        response,
        {"id": "owner-route-test", "session_version": 0},
    )

    assert updates == [
        ({"id": "owner-route-test"}, {"$inc": {"session_version": 1}})
    ]
    assert any(key.lower() == b"set-cookie" for key, _ in response.raw_headers)
