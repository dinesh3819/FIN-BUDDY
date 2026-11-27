import logging
import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .config import settings
from .database import SessionLocal, engine, ensure_schema
from .models import NGOProfile, User
from .routers import (admin, assessment, auth, bank, chat, fraud, learning, ngo,
                      planner, profile, stocks, wallet)
from .security import hash_password
from .services import neo4j_ok, redis_ok

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("finbuddy")


def seed(db):
    """Bootstrap accounts: one SUPER_ADMIN and one demo certified NGO mentor
    (NGO accounts are admin-provisioned only — there is no public NGO signup).
    Credentials come from env so production can set real ones."""
    if db.query(User).filter(User.role == "SUPER_ADMIN").first() is None:
        db.add(User(email=settings.seed_admin_email, username=settings.seed_admin_username,
                    password_hash=hash_password(settings.seed_admin_password),
                    role="SUPER_ADMIN", name="FinBuddy Admin", age=30))
        log.info("Seeded SUPER_ADMIN '%s'", settings.seed_admin_username)
    if db.query(User).filter(User.role == "NGO_MENTOR").first() is None:
        mentor = User(email=settings.seed_mentor_email, username=settings.seed_mentor_username,
                      password_hash=hash_password(settings.seed_mentor_password),
                      role="NGO_MENTOR", name="Rahul Sharma", age=35)
        db.add(mentor)
        db.flush()
        db.add(NGOProfile(mentor_id=mentor.id, ngo_name="Gramin Shakti Foundation",
                          certification_id="NGO-IND-2026-8849", languages=["en", "hi", "mr"]))
        log.info("Seeded NGO_MENTOR '%s'", settings.seed_mentor_username)
    db.commit()


@asynccontextmanager
async def lifespan(app: FastAPI):
    log.info("Starting FinBuddy API in %s mode", settings.environment)
    if settings.is_production:
        settings.assert_production_ready()  # fail fast on insecure config
    log.info("Database: %s", "SQLite (dev)" if settings.uses_sqlite else "PostgreSQL")
    log.info("Optional services — Gemini: %s | Neo4j: %s | Redis: %s",
             bool(settings.gemini_api_key), bool(settings.neo4j_uri), bool(settings.redis_url))
    ensure_schema()  # create_all: auto-creates tables on an empty database
    with SessionLocal() as db:
        seed(db)
    log.info("Startup complete")
    yield


app = FastAPI(title="FinBuddy API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---- lightweight per-IP rate limiter on auth endpoints (brute-force guard) ----
# In-process (per worker). For multi-instance scale, back this with Redis — see
# DEPLOYMENT.md. Good enough to blunt credential stuffing on a demo.
_hits: dict[str, deque] = defaultdict(deque)


_RATE_LIMITED = {"/api/auth/login", "/api/auth/signup"}


@app.middleware("http")
async def rate_limit_auth(request: Request, call_next):
    if request.url.path in _RATE_LIMITED:
        ip = request.client.host if request.client else "unknown"
        now = time.time()
        window = settings.auth_rate_window_sec
        q = _hits[ip]
        while q and q[0] < now - window:
            q.popleft()
        if len(q) >= settings.auth_rate_limit:
            return JSONResponse(status_code=429,
                                content={"detail": "Too many requests — please slow down."})
        q.append(now)
    return await call_next(request)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    """Never leak stack traces to clients; log the detail server-side."""
    log.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})


for r in (auth, profile, assessment, learning, planner, wallet,
          bank, fraud, stocks, chat, ngo, admin):
    app.include_router(r.router)


@app.get("/api/health")
def health():
    """Liveness — always cheap, no external calls."""
    return {"status": "ok", "service": "finbuddy-api", "version": app.version,
            "environment": settings.environment}


@app.get("/api/ready")
def ready():
    """Readiness — verifies the database and reports optional-service status."""
    db_ok = True
    try:
        with engine.connect() as conn:
            conn.exec_driver_sql("SELECT 1")
    except Exception:
        db_ok = False
    payload = {
        "database": "ok" if db_ok else "down",
        "neo4j": "ok" if neo4j_ok() else ("not_configured" if not settings.neo4j_uri else "down"),
        "redis": "ok" if redis_ok() else ("not_configured" if not settings.redis_url else "down"),
        "gemini": "configured" if settings.gemini_api_key else "not_configured",
    }
    status = 200 if db_ok else 503
    return JSONResponse(status_code=status, content={"ready": db_ok, "checks": payload})
