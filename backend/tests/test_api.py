"""HTTP API: chat persistence, hand-off consent paths, validation, NLU endpoints."""
import pytest


def chat(client, headers, text, **extra):
    r = client.post("/api/chat/ai", headers=headers, json={"text": text, **extra})
    assert r.status_code == 200, r.text
    return r.json()


# ------------------------------------------------------------------ health
def test_health_and_ready(client):
    assert client.get("/api/health").json()["status"] == "ok"
    ready = client.get("/api/ready")
    assert ready.status_code == 200
    assert ready.json()["checks"]["nlu"] == "tfidf-logreg"


# ------------------------------------------------------------------ AI chat
def test_chat_requires_auth(client):
    assert client.post("/api/chat/ai", json={"text": "hi"}).status_code == 401


def test_chat_answer_shape(client, user_headers):
    body = chat(client, user_headers, "How do I check my balance?")
    reply = body["reply"]
    assert reply["action"] == "ANSWER" and reply["failure_category"] == "NONE"
    assert reply["confidence_level"] in ("high", "medium")
    assert reply["analysis"]["intent"] == "check_balance"
    assert reply["analysis"]["prediction"]["top_k"]
    assert body["mentor_case_opened"] is False


@pytest.mark.parametrize("payload,status", [
    ({"text": "   "}, 400),
    ({"text": "x" * 1001}, 422),
    ({}, 422),
    ({"text": "hello", "intent_hint": "made_up_intent"}, 422),
])
def test_chat_input_validation(client, user_headers, payload, status):
    assert client.post("/api/chat/ai", headers=user_headers, json=payload).status_code == status


def test_chat_context_persists_between_requests(client, user_headers):
    chat(client, user_headers, "tell me about education loans")
    reply = chat(client, user_headers, "what about the interest?")["reply"]
    assert reply["action"] == "ANSWER"
    assert reply["analysis"]["intent"] == "loan_interest_rate"
    assert reply["analysis"]["intent_source"] == "context"


def test_confirmation_flow_over_http(client, user_headers):
    ask = chat(client, user_headers, "I want to close my bank account")["reply"]
    assert ask["action"] == "ASK" and [o["text"] for o in ask["options"]] == ["yes", "no"]
    done = chat(client, user_headers, "yes")["reply"]
    assert done["action"] == "ANSWER" and done["analysis"]["intent"] == "terminate_account"


def test_option_click_with_intent_hint(client, user_headers):
    ask = chat(client, user_headers, "what are the charges?")["reply"]
    assert ask["failure_category"] == "AMBIGUOUS_QUERY"
    option = ask["options"][0]
    picked = chat(client, user_headers, option["text"], intent_hint=option["intent"])["reply"]
    assert picked["action"] == "ANSWER" and picked["analysis"]["intent"] == option["intent"]


def test_sensitive_data_never_stored(client, user_headers):
    chat(client, user_headers, "my card 4532 1234 5678 9012 and otp 482913 were stolen")
    history = client.get("/api/chat/ai/history", headers=user_headers).json()["messages"]
    stored = " ".join(m["text"] for m in history)
    assert "4532" not in stored and "482913" not in stored
    assert "[CARD_NUMBER]" in stored


def test_handoff_opens_mentor_case_with_consent(client, user_headers):
    body = chat(client, user_headers, "I want to talk to a human")
    assert body["reply"]["action"] == "HAND_OFF"
    assert body["mentor_case_opened"] is True
    status = client.get("/api/chat/ngo/status", headers=user_headers).json()
    assert status["has_case"] is True and "hand-off" in status["reason"]


def test_handoff_without_consent_explains_how_to_enable(client, private_user_headers):
    body = chat(client, private_user_headers, "connect me to a real person please")
    assert body["reply"]["action"] == "HAND_OFF"
    assert body["mentor_case_opened"] is False
    assert "Settings" in body["reply"]["text"]
    assert client.get("/api/chat/ngo/status", headers=private_user_headers).json()["has_case"] is False


def test_mentor_line_masks_and_rejects_empty(client, user_headers):
    chat(client, user_headers, "I want to talk to a human")
    assert client.post("/api/chat/ngo", headers=user_headers, json={"text": "  "}).status_code == 400
    r = client.post("/api/chat/ngo", headers=user_headers, json={"text": "my otp is 123456"})
    assert r.status_code == 200 and "123456" not in r.json()["message"]["text"]


def test_clear_history_resets_context(client, user_headers):
    chat(client, user_headers, "I want to close my bank account")
    assert client.delete("/api/chat/ai/history", headers=user_headers).json()["deleted"] == 2
    reply = chat(client, user_headers, "yes")["reply"]
    assert reply["action"] != "ANSWER" or reply["analysis"]["intent"] != "terminate_account"


# ------------------------------------------------------------------ NLU endpoints
def test_nlu_analyze_modes(client):
    full = client.post("/api/nlu/analyze", json={"text": "which stock should I buy", "mode": "full"}).json()
    base = client.post("/api/nlu/analyze", json={"text": "which stock should I buy", "mode": "baseline"}).json()
    assert full["action"] == "LIMITS" and full["failure_category"] == "UNSUPPORTED_ADVICE"
    assert base["failure_category"] != "UNSUPPORTED_ADVICE"


def test_nlu_analyze_with_history(client):
    first = client.post("/api/nlu/analyze", json={"text": "calculate my emi"}).json()
    history = [{"role": "user", "text": "calculate my emi"},
               {"role": "assistant", "text": first["reply"], "analysis": first["memory"]}]
    second = client.post("/api/nlu/analyze", json={"text": "3 lakh at 10% for 4 years", "history": history}).json()
    assert second["action"] == "ANSWER" and "₹7,609" in second["reply"]
    no_ctx = client.post("/api/nlu/analyze", json={"text": "3 lakh at 10% for 4 years", "history": history,
                                                   "mode": "no_context"}).json()
    assert no_ctx["intent_source"] != "slot_followup"


@pytest.mark.parametrize("payload", [
    {"text": "hi", "mode": "turbo"},
    {"text": "x" * 1001},
    {"text": "hi", "history": [{"role": "system", "text": "x"}]},
    {"text": "hi", "history": [{"role": "user", "text": "x"}] * 21},
])
def test_nlu_analyze_validation(client, payload):
    assert client.post("/api/nlu/analyze", json=payload).status_code == 422


def test_nlu_info_and_intents(client):
    info = client.get("/api/nlu/info").json()
    assert info["active_backend"] == "tfidf-logreg"
    assert info["active_thresholds"]["confidence_ask"] == 0.70
    assert info["datasets"]["banking77"]["official_test"] == 3080
    intents = client.get("/api/nlu/intents").json()["intents"]
    assert len(intents) == 93
    assert any(i["intent"] == "terminate_account" and i["risky"] for i in intents)


def test_bank_sim_fd_matches_chat_calculator():
    """The bank simulator and the chat FD calculator must agree (quarterly compounding)."""
    from app.routers.bank import _artifacts

    out = _artifacts("fixed_deposit", {"artifacts": ["maturity_value"]},
                     {"fd_amount": 100000, "fd_rate": 7, "fd_years": 3})
    assert out["Maturity value"].startswith("₹123,143")  # simulator uses Western digit grouping
