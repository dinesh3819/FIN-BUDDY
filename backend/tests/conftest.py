"""Shared fixtures. Environment is configured *before* the app is imported so the
tests run against a throwaway SQLite database and the deterministic TF-IDF backend."""
import os
import tempfile
import uuid
from pathlib import Path

_TMP = Path(tempfile.mkdtemp(prefix="finbuddy-tests-"))
os.environ["DATABASE_URL"] = f"sqlite:///{_TMP / 'test.db'}"
os.environ["INTENT_BACKEND"] = "tfidf"
os.environ["GEMINI_API_KEY"] = ""          # never call an external LLM from tests
os.environ["AUTH_RATE_LIMIT"] = "1000"
os.environ["ENVIRONMENT"] = "development"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402


@pytest.fixture(scope="session")
def engine():
    from app.nlu.registry import build_engine

    return build_engine("tfidf")


@pytest.fixture(scope="session")
def client():
    from app.main import app

    with TestClient(app) as c:
        yield c


def _signup(client, consent: bool) -> dict:
    name = uuid.uuid4().hex[:10]
    r = client.post("/api/auth/signup", json={
        "email": f"{name}@test.com", "username": name, "password": "secret123", "name": "Test User",
        "age": 30, "language": "en", "ngo_consent": consent})
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


@pytest.fixture
def user_headers(client):
    """A fresh user who consented to mentor sharing."""
    return _signup(client, consent=True)


@pytest.fixture
def private_user_headers(client):
    """A fresh user who did NOT consent to mentor sharing."""
    return _signup(client, consent=False)


def turn(decision, text: str) -> list[dict]:
    """Append-able history entries for one user→assistant exchange."""
    return [{"role": "user", "text": text},
            {"role": "assistant", "text": decision.reply, "analysis": decision.memory()}]


def converse(engine, messages: list[str], use_context: bool = True):
    """Run a multi-turn conversation; returns the list of decisions."""
    history: list[dict] = []
    out = []
    for m in messages:
        d = engine.analyze(m, history, use_context=use_context)
        history += turn(d, m)
        out.append(d)
    return out
