"""Owner authentication routes — session cookie only, no tokens in JSON."""

from fastapi import APIRouter, Depends, HTTPException, Request, Response

from lib.auth import (
    clear_session_cookie,
    create_session_token,
    session_owner,
    set_session_cookie,
    verify_password,
)
from lib.db import db
from lib.rate_limit import limit_login
from models.auth import LoginRequest, Owner, SessionInfo

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=Owner)
async def login(payload: LoginRequest, request: Request, response: Response):
    await limit_login(request)
    owner = await db.owners.find_one({"email": payload.email.lower()})
    if not owner or not verify_password(payload.password, owner.get("password_hash", "")):
        raise HTTPException(status_code=401, detail="Incorrect email or password.")
    set_session_cookie(response, create_session_token(owner))
    return Owner(id=owner["id"], email=owner["email"])


@router.get("/me", response_model=SessionInfo)
async def me(owner: dict | None = Depends(session_owner)):
    """Answers 200 either way so an anonymous visitor never sees an error."""
    if not owner:
        return SessionInfo(authenticated=False)
    return SessionInfo(authenticated=True, owner=Owner(id=owner["id"], email=owner["email"]))


@router.post("/logout", status_code=204)
async def logout(
    response: Response,
    owner: dict | None = Depends(session_owner),
):
    """Revoke this owner's existing sessions, then clear the browser cookie."""
    if owner:
        await db.owners.update_one(
            {"id": owner["id"]},
            {"$inc": {"session_version": 1}},
        )
    clear_session_cookie(response)
    return None
