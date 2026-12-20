"""Backward-compatible import path; canonical lead models live in models.leads."""

from models.leads import (
    INACTIVE_STATUSES,
    LEAD_STATUSES,
    Lead,
    LeadCreate,
    LeadStats,
    LeadStatus,
    LeadUpdate,
    Reminders,
    SeedResult,
    normalize_contact,
    now_utc,
)

__all__ = [
    "INACTIVE_STATUSES",
    "LEAD_STATUSES",
    "Lead",
    "LeadCreate",
    "LeadStats",
    "LeadStatus",
    "LeadUpdate",
    "Reminders",
    "SeedResult",
    "normalize_contact",
    "now_utc",
]
