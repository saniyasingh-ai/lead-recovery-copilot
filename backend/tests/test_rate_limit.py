"""Unit tests for request throttling and public-form spam controls."""

import os

os.environ.setdefault("MONGO_URL", "mongodb://127.0.0.1:27017")
os.environ.setdefault("DB_NAME", "lead_recovery_auth_tests")

import pytest
from fastapi import HTTPException

from lib.rate_limit import SlidingWindowLimiter
from models.leads import LeadCreate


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
