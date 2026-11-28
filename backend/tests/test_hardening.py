"""Security and performance hardening: headers, rate limits, login timing, compression, caching."""
import uuid
from unittest.mock import patch

from sqlalchemy import inspect

from app.config import settings
from app.middleware import RateLimiter, limiter


def test_security_headers_on_api_responses(client):
    h = client.get("/api/health").headers
    assert h["x-content-type-options"] == "nosniff"
    assert h["x-frame-options"] == "DENY"
    assert h["referrer-policy"] == "no-referrer"
    assert "default-src 'none'" in h["content-security-policy"]


def test_personal_data_responses_are_not_cached(client, user_headers):
    r = client.get("/api/chat/ai/history", headers=user_headers)
    assert r.headers["cache-control"] == "no-store"


def test_large_responses_are_gzipped(client, user_headers):
    for q in ("How do I check my balance?", "what are the charges?", "calculate my emi"):
        client.post("/api/chat/ai", headers=user_headers, json={"text": q})
    r = client.get("/api/chat/ai/history", headers={**user_headers, "Accept-Encoding": "gzip"})
    assert r.headers.get("content-encoding") == "gzip"


def test_rate_limiter_blocks_then_recovers():
    rl = RateLimiter()
    limit = settings.api_rate_limit
    for _ in range(limit):
        assert rl.allow("compute", "1.2.3.4", now=100.0)[0]
    allowed, retry_after = rl.allow("compute", "1.2.3.4", now=100.0)
    assert not allowed and retry_after >= 1
    assert rl.allow("compute", "5.6.7.8", now=100.0)[0]             # other clients unaffected
    assert rl.allow("compute", "1.2.3.4", now=100.0 + settings.auth_rate_window_sec + 1)[0]


def test_rate_limiter_forgets_idle_clients():
    rl = RateLimiter()
    rl.allow("auth", "9.9.9.9", now=0.0)
    rl.allow("auth", "8.8.8.8", now=settings.auth_rate_window_sec * 3)
    assert ("auth", "9.9.9.9") not in rl._hits


def test_compute_endpoints_return_429_when_exceeded(client):
    limiter.reset()
    with patch.object(settings, "api_rate_limit", 3):
        codes = [client.post("/api/nlu/analyze", json={"text": "hello"}).status_code for _ in range(5)]
    limiter.reset()
    assert codes[:3] == [200, 200, 200] and codes[3:] == [429, 429]


def test_login_runs_bcrypt_even_for_unknown_users(client):
    with patch("app.routers.auth.verify_password", return_value=False) as verify:
        r = client.post("/api/auth/login", json={"username": "no-such-user-" + uuid.uuid4().hex, "password": "x"})
    assert r.status_code == 401 and verify.call_count == 1


def test_short_passwords_rejected(client):
    name = uuid.uuid4().hex[:10]
    r = client.post("/api/auth/signup", json={"email": f"{name}@t.com", "username": name, "password": "1234567",
                                              "name": "x", "age": 30})
    assert r.status_code == 422


def test_chat_history_index_exists():
    from app.database import engine

    names = {ix["name"] for ix in inspect(engine).get_indexes("chat_messages")}
    assert "ix_chat_user_channel_time" in names


def test_repeated_queries_hit_the_cache(engine):
    engine.clear_caches()
    engine.analyze("How do I check my balance?")
    engine.analyze("How do I check my balance?")
    assert engine._classify.cache_info().hits >= 1
    assert engine._similar.cache_info().hits >= 1


def test_cached_results_are_not_shared_mutable_state(engine):
    a = engine.analyze("How do I check my balance?")
    a.prediction["confidence"] = -1
    b = engine.analyze("How do I check my balance?")
    assert b.prediction["confidence"] > 0
