"""Unit tests for request throttling and public-form spam controls."""

import os

os.environ.setdefault("MONGO_URL", "mongodb://127.0.0.1:27017")
os.environ.setdefault("DB_NAME", "lead_recovery_auth_tests")

import pytest
from fastapi import HTTPException

from lib.rate_limit import SlidingWindowLimiter
from models.leads import LeadCreate
from routers import leads as leads_routes
from starlette.requests import Request


@pytest.mark.asyncio
async def test_sliding_window_allows_requests_up_to_limit():
    limiter = SlidingWindowLimiter()

    for _ in range(3):
        await limiter.check("test-client", limit=3, window_seconds=60)


@pytest.mark.asyncio
async def test_sliding_window_rejects_request_over_limit():
    limiter = SlidingWindowLimiter()

    for _ in range(2):
        await limiter.check("test-client", limit=2, window_seconds=60)

    with pytest.raises(HTTPException) as exc:
        await limiter.check("test-client", limit=2, window_seconds=60)

    assert exc.value.status_code == 429
    assert int(exc.value.headers["Retry-After"]) >= 1


@pytest.mark.asyncio
async def test_sliding_window_is_separate_per_client():
    limiter = SlidingWindowLimiter()
    await limiter.check("client-a", limit=1, window_seconds=60)
    await limiter.check("client-b", limit=1, window_seconds=60)


def test_public_enquiry_honeypot_is_optional_and_excluded_from_storage_payload():
    legitimate = LeadCreate(
        name="Alex Smith",
        contact="alex@example.com",
        service="Consultation",
        message="I would like to know more.",
    )
    spam = LeadCreate(
        name="Alex Smith",
        contact="alex@example.com",
        service="Consultation",
        message="I would like to know more.",
        website="https://spam.example",
    )

    assert legitimate.website == ""
    assert "website" not in legitimate.model_dump()
    assert "website" not in spam.model_dump()


def _public_request(host: str) -> Request:
    return Request(
        {
            "type": "http",
            "http_version": "1.1",
            "method": "POST",
            "scheme": "http",
            "path": "/api/leads",
            "raw_path": b"/api/leads",
            "query_string": b"",
            "headers": [],
            "client": (host, 50123),
            "server": ("testserver", 80),
        }
    )


@pytest.mark.asyncio
async def test_legitimate_public_enquiry_is_saved(monkeypatch):
    inserted = []

    class FakeLeads:
        async def insert_one(self, document):
            inserted.append(document)

    class FakeDB:
        leads = FakeLeads()

    monkeypatch.setattr(leads_routes, "db", FakeDB())
    payload = LeadCreate(
        name="Alex Smith",
        contact="alex@example.com",
        service="Consultation",
        message="Please contact me about your service.",
    )

    result = await leads_routes.create_lead(payload, _public_request("192.0.2.101"))

    assert result.name == "Alex Smith"
    assert len(inserted) == 1


@pytest.mark.asyncio
async def test_honeypot_submission_is_accepted_but_not_saved(monkeypatch):
    inserted = []

    class FakeLeads:
        async def insert_one(self, document):
            inserted.append(document)

    class FakeDB:
        leads = FakeLeads()

    monkeypatch.setattr(leads_routes, "db", FakeDB())
    payload = LeadCreate(
        name="Spam Bot",
        contact="bot@example.com",
        service="Consultation",
        message="Please contact me about your service.",
        website="https://spam.example",
    )

    result = await leads_routes.create_lead(payload, _public_request("192.0.2.102"))

    assert result.name == "Spam Bot"
    assert inserted == []
