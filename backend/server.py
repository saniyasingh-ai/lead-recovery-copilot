import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI, APIRouter
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
import os
import logging
from pathlib import Path
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from typing import List
import uuid
from datetime import datetime


ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
from lib.db import client, db, ensure_indexes
from routers import ai, auth, business, leads
from lib.auth import _secret


# Startup runs before the yield, shutdown after it. Add your own setup/teardown here.
@asynccontextmanager
async def lifespan(app: FastAPI):
    _secret()  # Fail startup immediately if the session signing secret is missing or weak.
    await db.command("ping")  # Do not accept traffic until the database is reachable.
    await ensure_indexes()
    yield
    client.close()


# Create the main app without a prefix
app = FastAPI(lifespan=lifespan)

@app.get("/healthz", include_in_schema=False)
async def healthz():
    """Render health check: report healthy only when MongoDB responds."""
    try:
        await db.command("ping")
    except Exception:
        logger.exception("Health check could not reach MongoDB")
        return JSONResponse(status_code=503, content={"status": "unhealthy", "database": "unavailable"})
    return {"status": "ok", "database": "ok"}


# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")


# Define Models
class StatusCheck(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    client_name: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)

class StatusCheckCreate(BaseModel):
    client_name: str

# Add your routes to the router instead of directly to app
@api_router.get("/")
async def root():
    return {"message": "Missed Lead Recovery API", "status": "ok"}

@api_router.post("/status", response_model=StatusCheck)
async def create_status_check(input: StatusCheckCreate):
    status_dict = input.model_dump()
    status_obj = StatusCheck(**status_dict)
    _ = await db.status_checks.insert_one(status_obj.model_dump())
    return status_obj

@api_router.get("/status", response_model=List[StatusCheck])
async def get_status_checks():
    status_checks = await db.status_checks.find().to_list(1000)
    return [StatusCheck(**status_check) for status_check in status_checks]

# Feature routers: /api/auth, /api/business, /api/leads, /api/ai
api_router.include_router(auth.router)
api_router.include_router(business.router)
api_router.include_router(leads.router)
api_router.include_router(ai.router)

# Include the router in the main app
app.include_router(api_router)

# In production, serve the compiled React app from the same origin as /api.
# This keeps the httpOnly session cookie first-party and avoids cross-site cookie/CORS issues.
FRONTEND_DIST = ROOT_DIR.parent / "frontend" / "dist"
if FRONTEND_DIST.is_dir():
    app.mount("/", StaticFiles(directory=FRONTEND_DIST, html=True), name="frontend")

def _cors_origins() -> list[str]:
    """Return explicitly configured browser origins; never combine credentials with '*'.

    Leave CORS_ORIGINS empty for same-origin deployments. For a separate frontend,
    set a comma-separated list such as https://app.example.com.
    """
    raw_origins = os.environ.get("CORS_ORIGINS", "")
    origins = [origin.strip().rstrip("/") for origin in raw_origins.split(",") if origin.strip()]
    if "*" in origins:
        raise RuntimeError(
            "CORS_ORIGINS cannot contain '*' when credentialed session cookies are enabled. "
            "Configure explicit frontend origins instead."
        )
    return origins


app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=_cors_origins(),
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "X-Requested-With"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)
