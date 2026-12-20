"""Seed the single owner account, the business profile and the demo leads.

Run: cd /app/backend && python seed.py
Idempotent — safe to re-run. Never deletes leads submitted through the public form.
"""

import asyncio
import os
import uuid

from lib.auth import hash_password
from lib.db import db, ensure_indexes
from lib.demo import build_demo_leads
from models.business import BUSINESS_ID, DEFAULT_SERVICES, Business
from models.leads import now_utc

def _owner_credentials() -> tuple[str, str]:
    """Require explicit seed credentials; never create a publicly known default account."""
    email = os.environ.get("OWNER_EMAIL", "").strip().lower()
    password = os.environ.get("OWNER_PASSWORD", "")
    if not email or not password:
        raise RuntimeError("Set OWNER_EMAIL and OWNER_PASSWORD before running seed.py.")
    if len(password) < 12 or len(password.encode("utf-8")) > 72:
        raise RuntimeError("OWNER_PASSWORD must be at least 12 characters and at most 72 UTF-8 bytes.")
    return email, password


async def main() -> None:
    owner_email, owner_password = _owner_credentials()
    await ensure_indexes()

    # This version is deliberately single-owner. Do not silently add another owner
    # who would share the same unscoped leads and business collections.
    owner_count = await db.owners.count_documents({})
    existing = await db.owners.find_one({"email": owner_email})
    if owner_count > 1 or (owner_count == 1 and not existing):
        raise RuntimeError(
            "This project currently supports exactly one owner account. "
            "Multi-business accounts require tenant-scoped data migration first."
        )
    if existing:
        await db.owners.update_one(
            {"id": existing["id"]}, {"$set": {"password_hash": hash_password(owner_password)}}
        )
        owner_id = existing["id"]
    else:
        owner_id = str(uuid.uuid4())
        await db.owners.insert_one(
            {
                "id": owner_id,
                "email": owner_email,
                "password_hash": hash_password(owner_password),
                "created_at": now_utc(),
            }
        )

    # Business profile — keep the owner's edits if they already changed it.
    if not await db.business.find_one({"id": BUSINESS_ID}):
        business = Business(services=list(DEFAULT_SERVICES))
        await db.business.insert_one(business.model_dump())

    # Demo leads — only top up when there are none, never overwrite real enquiries.
    demo_count = await db.leads.count_documents({"is_demo": True})
    inserted = 0
    if demo_count == 0:
        docs = [dict(doc) for doc in build_demo_leads()]
        await db.leads.insert_many(docs)
        inserted = len(docs)

    total = await db.leads.count_documents({})
    print("Seed complete")
    print(f"  owner:    id={owner_id} email={owner_email} (password not displayed)")
    print(f"  business: {await db.business.find_one({'id': BUSINESS_ID})}")
    print(f"  demo leads inserted: {inserted} (existing demo: {demo_count})")
    print(f"  leads in database: {total}")


if __name__ == "__main__":
    asyncio.run(main())
