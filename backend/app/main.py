import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse

from .config import settings
from .database import SessionLocal, engine, ensure_schema
from .middleware import RateLimitMiddleware, SecurityHeadersMiddleware
from .models import NGOProfile, User
from .nlu import registry as nlu_registry
from .routers import admin, assessment, auth, bank, chat, fraud, learning, ngo, nlu, planner, profile, stocks, wallet
from .schemas import humanize_error
from .security import hash_password
from .services import neo4j_ok, redis_ok

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("finbuddy")


def seed(db):
    """Bootstrap accounts: one SUPER_ADMIN and one demo certified NGO mentor
    (NGO accounts are admin-provisioned only: there is no public NGO signup).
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
    log.info("Optional services. Gemini: %s | Neo4j: %s | Redis: %s",
             bool(settings.gemini_api_key), bool(settings.neo4j_uri), bool(settings.redis_url))
    ensure_schema()  # create_all: auto-creates tables on an empty database
    with SessionLocal() as db:
        seed(db)
    # Load (or on first run, train) the NLU models now so the first chat isn't slow.
    nlu_registry.configure(settings.intent_backend)
    engine_ = nlu_registry.get_engine()
    log.info("NLU engine ready: intent backend: %s", engine_.clf.name)
    log.info("Startup complete")
    yield


# The interactive API explorer is a development convenience; production hides the schema.
_docs = {} if not settings.is_production else {"docs_url": None, "redoc_url": None, "openapi_url": None}
app = FastAPI(title="FinBuddy API", version="1.1.0", lifespan=lifespan, **_docs)

# Middleware runs outermost-last: CORS → security headers → rate limit → gzip → app.
app.add_middleware(GZipMiddleware, minimum_size=1000)
app.add_middleware(RateLimitMiddleware)
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """422 with a readable message the UI can show as-is, plus per-field errors."""
    errors = [humanize_error(e) for e in exc.errors()]
    fields = {}
    for e in exc.errors():
        loc = [p for p in e.get("loc", []) if p != "body" and not isinstance(p, int)]
        if loc:
            fields.setdefault(str(loc[-1]), humanize_error(e).split(": ", 1)[-1])
    return JSONResponse(status_code=422, content={"detail": "; ".join(dict.fromkeys(errors)), "fields": fields})


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    """Never leak stack traces to clients; log the detail server-side."""
    log.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})


for r in (auth, profile, assessment, learning, planner, wallet,
          bank, fraud, stocks, chat, nlu, ngo, admin):
    app.include_router(r.router)


@app.get("/api/health")
def health():
    """Liveness: always cheap, no external calls."""
    return {"status": "ok", "service": "finbuddy-api", "version": app.version,
            "environment": settings.environment}


def _nlu_status() -> str:
    try:
        return nlu_registry.get_engine().clf.name
    except Exception:  # readiness must report, not raise
        log.exception("NLU engine unavailable")
        return "down"


@app.get("/api/ready")
def ready():
    """Readiness: verifies the database and reports optional-service status."""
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
        "nlu": _nlu_status(),
    }
    ok = db_ok and payload["nlu"] != "down"
    return JSONResponse(status_code=200 if ok else 503, content={"ready": ok, "checks": payload})
