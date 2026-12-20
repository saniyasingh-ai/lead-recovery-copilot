"""Application health endpoint tests."""

import os

os.environ.setdefault("MONGO_URL", "mongodb://127.0.0.1:27017")
os.environ.setdefault("DB_NAME", "lead_recovery_health_tests")
os.environ.setdefault("JWT_SECRET", "health-test-secret-that-is-at-least-32-chars")

import httpx
import pytest

import server


@pytest.mark.asyncio
async def test_health_endpoint_reports_database_ready(monkeypatch):
    class FakeDB:
        async def command(self, command):
            assert command == "ping"
            return {"ok": 1}

    monkeypatch.setattr(server, "db", FakeDB())
    transport = httpx.ASGITransport(app=server.app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/healthz")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}


@pytest.mark.asyncio
async def test_health_endpoint_fails_when_database_is_unavailable(monkeypatch):
    class FakeDB:
        async def command(self, command):
            raise RuntimeError("database unavailable")

    monkeypatch.setattr(server, "db", FakeDB())
    transport = httpx.ASGITransport(app=server.app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/healthz")

    assert response.status_code == 503
    assert response.json()["status"] == "unhealthy"
