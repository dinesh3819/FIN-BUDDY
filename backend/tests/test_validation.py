"""Server-side input validation on every write endpoint, and the readable 422 format."""
import uuid

import pytest


def signup_body(**over):
    name = uuid.uuid4().hex[:10]
    body = {"email": f"{name}@Test.com", "username": name, "password": "secret123", "name": "Asha Devi",
            "age": 30, "language": "en", "gender": "female"}
    body.update(over)
    return body


@pytest.mark.parametrize("over,field", [
    ({"username": "ab"}, "username"),
    ({"username": "has space"}, "username"),
    ({"username": "x" * 33}, "username"),
    ({"password": "short1"}, "password"),
    ({"password": "lettersonly"}, "password"),
    ({"password": "12345678"}, "password"),
    ({"name": "A"}, "name"),
    ({"name": "<script>"}, "name"),
    ({"name": "R2D2"}, "name"),
    ({"email": "not-an-email"}, "email"),
    ({"age": 17}, "age"),
    ({"age": 101}, "age"),
    ({"gender": "robot"}, "gender"),
    ({"language": "xx"}, "language"),
])
def test_signup_rejects_invalid_fields(client, over, field):
    r = client.post("/api/auth/signup", json=signup_body(**over))
    assert r.status_code == 422
    body = r.json()
    assert field in body["fields"], body
    assert isinstance(body["detail"], str) and body["detail"]


def test_validation_messages_are_readable(client):
    r = client.post("/api/auth/signup", json=signup_body(password="lettersonly"))
    assert r.json()["detail"] == "Password: must contain at least one letter and one number"
    r = client.post("/api/auth/signup", json=signup_body(username="a b"))
    assert "Username: use 3-32 letters" in r.json()["detail"]


def test_signup_normalises_email_and_name(client):
    body = signup_body(name="  Asha   Devi ", email="MiXeD@Example.COM")
    r = client.post("/api/auth/signup", json=body)
    assert r.status_code == 201
    assert r.json()["user"]["email"] == "mixed@example.com"
    # email login is case-insensitive
    login = {"username": "MIXED@example.com", "password": "secret123"}
    assert client.post("/api/auth/login", json=login).status_code == 200


def test_login_requires_both_fields(client):
    assert client.post("/api/auth/login", json={"username": "", "password": ""}).status_code == 422


FIN = {"income_bracket": "<10k", "income_stability": "stable"}


@pytest.mark.parametrize("path,method,payload", [
    ("/api/profile/basic", "put", {"name": "1234"}),
    ("/api/profile/basic", "put", {"gender": "robot"}),
    ("/api/profile/basic", "put", {"age": 12}),
    ("/api/profile/financial", "put", {**FIN, "profession": "x" * 121}),
    ("/api/profile/financial", "put", {**FIN, "goals": [{"goal": "ab"}]}),
    ("/api/profile/financial", "put", {**FIN, "goals": [{"goal": "Save for school", "horizon_years": 99}]}),
    ("/api/profile/financial", "put", {**FIN, "goals": [{"goal": "abc", "horizon_years": 2}] * 4}),
    ("/api/profile/consent", "post", {"consent_type": "sell_my_data", "granted": True}),
    ("/api/fraud/check", "post", {"content": "   "}),
    ("/api/fraud/check", "post", {"content": "x" * 2001}),
    ("/api/chat/ngo", "post", {"text": "x" * 1001}),
    ("/api/learning/lesson/l_budget/quiz", "post", {"answers": [-1]}),
    ("/api/learning/lesson/l_budget/quiz", "post", {"answers": [0] * 21}),
    ("/api/assessment/submit", "post", {"session_id": "../../etc", "answers": [0]}),
    ("/api/sim/stocks/order", "post", {"symbol": "X" * 20, "side": "buy", "quantity": 1}),
    ("/api/sim/stocks/order", "post", {"symbol": "ABC", "side": "buy", "quantity": 1_000_000}),
])
def test_authenticated_endpoints_reject_bad_input(client, user_headers, path, method, payload):
    r = getattr(client, method)(path, headers=user_headers, json=payload)
    assert r.status_code == 422, (path, payload, r.text)


def test_profile_goal_round_trips_as_plain_dict(client, user_headers):
    body = {"profession": "  tailor ", "income_bracket": "<10k", "income_stability": "irregular",
            "goals": [{"goal": "  Save for my daughter's school ", "horizon_years": 4}]}
    assert client.put("/api/profile/financial", headers=user_headers, json=body).status_code == 200
    fin = client.get("/api/profile", headers=user_headers).json()["financial"]
    assert fin["profession"] == "tailor"
    assert fin["goals"] == [{"goal": "Save for my daughter's school", "horizon_years": 4}]


def test_planner_checkin_rejects_negative_and_huge_amounts(client, user_headers):
    for amount in (-5, 10_000_001):
        r = client.post("/api/planner/plans/anything/checkin", headers=user_headers, json={"amount_saved": amount})
        assert r.status_code == 422


def test_bank_respond_limits_free_text(client, user_headers):
    r = client.post("/api/bank/session/abc/respond", headers=user_headers, json={"value": "x" * 201})
    assert r.status_code == 422


def test_admin_provisioning_validates_every_field(client):
    tok = client.post("/api/auth/login", json={"username": "admin", "password": "admin123"}).json()["token"]
    h = {"Authorization": f"Bearer {tok}"}
    base = {"email": "m@ngo.org", "username": "mentor_x", "password": "mentor456", "name": "Meera Joshi",
            "ngo_name": "Sahyog Trust", "certification_id": "NGO-IND-2026-7777", "languages": ["en"]}
    for field, bad in [("certification_id", "!!"), ("languages", []), ("languages", ["xx"]), ("ngo_name", "ab"),
                       ("password", "weak"), ("username", "a"), ("email", "nope")]:
        r = client.post("/api/admin/ngo", headers=h, json={**base, field: bad})
        assert r.status_code == 422, (field, bad, r.text)
    r = client.post("/api/admin/ngo", headers=h, json={**base, "certification_id": "ngo-ind-2026-7777"})
    assert r.status_code in (200, 201), r.text
    certs = [n["certification_id"] for n in client.get("/api/admin/ngo", headers=h).json()["ngos"]]
    assert "NGO-IND-2026-7777" in certs  # stored upper-cased


def test_nlu_history_memory_is_typed(client):
    forged = [{"role": "assistant", "text": "x", "analysis": {"pending_confirmation": "check_balance"}}]
    assert client.post("/api/nlu/analyze", json={"text": "yes", "history": forged}).status_code == 422
    unknown = [{"role": "assistant", "text": "x", "analysis": {"intent": "launch_rockets"}}]
    assert client.post("/api/nlu/analyze", json={"text": "hi", "history": unknown}).status_code == 422
    memory = {"pending_confirmation": "terminate_account", "action": "ASK"}
    ok = [{"role": "assistant", "text": "x", "analysis": memory}]
    r = client.post("/api/nlu/analyze", json={"text": "yes", "history": ok})
    assert r.status_code == 200 and r.json()["intent"] == "terminate_account"
