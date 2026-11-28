"""End-to-end smoke test: exercises every API endpoint as a real user journey."""
import os
import sys

import httpx

BASE = os.environ.get("FINBUDDY_API", "http://127.0.0.1:8001")
c = httpx.Client(base_url=BASE, timeout=20)
PASS, FAIL = 0, 0


def check(name, resp, expect=200):
    global PASS, FAIL
    ok = resp.status_code == expect
    PASS += ok
    FAIL += (not ok)
    mark = "PASS" if ok else "FAIL"
    print(f"[{mark}] {name} -> {resp.status_code} (want {expect})")
    if not ok:
        print("       ", resp.text[:300])
    return resp.json() if resp.headers.get("content-type", "").startswith("application/json") else {}


def auth(token):
    return {"Authorization": f"Bearer {token}"}


# ---------------------------------------------------------------- health & languages
check("health", c.get("/api/health"))
check("languages", c.get("/api/auth/languages"))

# ---------------------------------------------------------------- signup / login
r = check("signup user", c.post("/api/auth/signup", json={
    "email": "asha@test.com", "username": "asha", "password": "secret123",
    "name": "Asha Devi", "gender": "female", "age": 28, "language": "hi",
    "ngo_consent": True}), 201)
tok = r["token"]
check("signup duplicate rejected", c.post("/api/auth/signup", json={
    "email": "asha@test.com", "username": "asha", "password": "secret123",
    "name": "Asha", "age": 28}), 409)
check("signup underage rejected", c.post("/api/auth/signup", json={
    "email": "kid@test.com", "username": "kid", "password": "secret123",
    "name": "Kid", "age": 15}), 422)
check("login", c.post("/api/auth/login", json={"username": "asha", "password": "secret123"}))
check("login bad password", c.post("/api/auth/login", json={"username": "asha", "password": "wrong"}), 401)
check("me", c.get("/api/auth/me", headers=auth(tok)))
check("me unauthenticated", c.get("/api/auth/me"), 401)

# ---------------------------------------------------------------- profile
check("assessment blocked before profile", c.post("/api/assessment/start", headers=auth(tok)), 400)
check("update financial profile", c.put("/api/profile/financial", headers=auth(tok), json={
    "profession": "vegetable vendor", "income_bracket": "<10k", "income_stability": "irregular",
    "goals": [{"goal": "Save for daughter's education", "horizon_years": 5}]}))
check("bad income bracket rejected", c.put("/api/profile/financial", headers=auth(tok),
      json={"income_bracket": "billions"}), 400)
check("get profile", c.get("/api/profile", headers=auth(tok)))
check("update basic", c.put("/api/profile/basic", headers=auth(tok), json={"name": "Asha D."}))
check("change language mid-app", c.put("/api/profile/language", headers=auth(tok), json={"language": "en"}))
check("bad language rejected", c.put("/api/profile/language", headers=auth(tok), json={"language": "xx"}), 400)
check("get consents", c.get("/api/profile/consents", headers=auth(tok)))

# ---------------------------------------------------------------- assessment
r = check("assessment start", c.post("/api/assessment/start", headers=auth(tok)))
sid, qs = r["session_id"], r["questions"]
assert len(qs) == 8, f"expected 8 questions, got {len(qs)}"
check("assessment wrong answer count", c.post("/api/assessment/submit", headers=auth(tok),
      json={"session_id": sid, "answers": [0]}), 400)
# answer some wrong -> low/intermediate tier
r = check("assessment submit (mixed answers)", c.post("/api/assessment/submit", headers=auth(tok),
          json={"session_id": sid, "answers": [0, 0, 1, 2, 0, 1, 2, 1]}))
print("        tier:", r["tier"], "score:", r["score"])
check("assessment resubmit blocked", c.post("/api/assessment/submit", headers=auth(tok),
      json={"session_id": sid, "answers": [0, 0, 1, 2, 0, 1, 2, 1]}), 409)
check("assessment history", c.get("/api/assessment/history", headers=auth(tok)))

# ---------------------------------------------------------------- wallet got initial allocation
r = check("wallet", c.get("/api/wallet", headers=auth(tok)))
assert r["coins"] > 0, "expected welcome coin allocation"
print("        coins:", r["coins"], "xp:", r["xp"])

# ---------------------------------------------------------------- learning
r = check("learning plan", c.get("/api/learning/plan", headers=auth(tok)))
lesson_id = r["modules"][0]["lessons"][0]["id"]
r = check("get lesson", c.get(f"/api/learning/lesson/{lesson_id}", headers=auth(tok)))
n_quiz = len(r["quiz"])
check("lesson 404", c.get("/api/learning/lesson/nope", headers=auth(tok)), 404)
check("quiz pass", c.post(f"/api/learning/lesson/{lesson_id}/quiz", headers=auth(tok),
      json={"answers": [0] * n_quiz}))
# fail same lesson 3x -> escalation (consent granted at signup)
esc = {}
for i in range(3):
    esc = check(f"quiz fail #{i+1}", c.post(f"/api/learning/lesson/{lesson_id}/quiz",
                headers=auth(tok), json={"answers": [1] * n_quiz})).copy()
assert esc.get("escalated_to_mentor") is True, f"expected escalation, got {esc}"
print("        escalated_to_mentor: True")
r = check("plan regenerate (remedial)", c.post("/api/learning/plan/regenerate", headers=auth(tok)))
assert r["modules"][0]["id"] == "m_remedial", "expected remedial module first"
print("        remedial module injected:", r["generated_reason"])

# ---------------------------------------------------------------- planner
r = check("planner suggestions", c.get("/api/planner/suggestions", headers=auth(tok)))
plans = r["plans"]
assert len(plans) == 2, f"irregular income should get 2 plans, got {len(plans)}"
print("        archetypes:", [p["archetype"] for p in plans], "| disclaimer present:", bool(r["disclaimer"]))
pid = plans[0]["id"]
check("follow plan", c.post(f"/api/planner/plans/{pid}/follow", headers=auth(tok)))
check("dismiss other plan", c.post(f"/api/planner/plans/{plans[1]['id']}/dismiss", headers=auth(tok)))
check("plan checkin", c.post(f"/api/planner/plans/{pid}/checkin", headers=auth(tok),
      json={"note": "saved this week", "amount_saved": 200}))
check("planner progress", c.get("/api/planner/progress", headers=auth(tok)))
check("planner updates feed", c.get("/api/planner/updates", headers=auth(tok)))

# profile change triggers re-adaptation (new suggestions replace old)
r = check("change income mid-app", c.put("/api/profile/financial", headers=auth(tok), json={
    "profession": "shop owner", "income_bracket": "30k-60k", "income_stability": "stable",
    "goals": [{"goal": "Buy a small shop", "horizon_years": 7}]}))
assert r["adaptation_triggered"] is True
r = check("planner re-suggests after change", c.get("/api/planner/suggestions", headers=auth(tok)))
print("        plans after change:", [(p["archetype"], p["status"]) for p in r["plans"]])

# ---------------------------------------------------------------- bank operations sim
r = check("bank flows list", c.get("/api/bank/flows", headers=auth(tok)))
assert len(r["flows"]) == 5, r
check("bank start unknown flow 404", c.post("/api/bank/nope/start", headers=auth(tok)), 404)


def walk_bank_flow(flow_id, token):
    """Drive a flow to completion (choice 0 / numeric 5000 / text). Returns the
    completion payload. Exercises start -> respond loop and the sub-agents."""
    r = c.post(f"/api/bank/{flow_id}/start", headers=auth(token)).json()
    sid, stage = r["session_id"], r["stage"]
    assert "mood_note" in stage and r["context"]["mood"]
    for _ in range(40):
        kind = stage["kind"]
        if kind == "input":
            payload = {"value": "50000" if stage.get("numeric") else "Meena Devi"}
        elif kind == "choice":
            payload = {"choice": 0}
        else:  # narration
            payload = {}
        rr = c.post(f"/api/bank/session/{sid}/respond", headers=auth(token), json=payload).json()
        assert rr.get("accepted"), rr
        if "completed" in rr:
            return sid, rr["completed"]
        stage = rr["stage"]
    raise AssertionError("flow did not complete")


for flow_id in ("open_account", "cash_deposit", "cash_withdrawal", "fixed_deposit", "loan"):
    sid, comp = walk_bank_flow(flow_id, tok)
    ok = comp.get("artifacts") and comp["score"]["total"] >= 3
    PASS += bool(ok)
    FAIL += not ok
    print(f"[{'PASS' if ok else 'FAIL'}] bank flow '{flow_id}' completed "
          f"-> {comp['score']['correct']}/{comp['score']['total']} correct, "
          f"{len(comp['artifacts'])} artifacts, {comp['coins_earned']:+d} coins")
check("bank respond after complete 409", c.post(f"/api/bank/session/{sid}/respond",
      headers=auth(tok), json={"choice": 0}), 409)
r = check("bank behavior summary", c.get("/api/bank/behavior", headers=auth(tok)))
assert r["categories"], "behavior agent should have recorded category tallies"
print("        behavior categories:", list(r["categories"].keys()))

# lessons are now story-driven
r = check("lesson has story", c.get("/api/learning/lesson/l_budget", headers=auth(tok)))
assert r["story"] and "Meena" in r["story"], "lesson should carry a narrative story"
print("        story present, length:", len(r["story"]))

# ---------------------------------------------------------------- fraud shield
r = check("fraud check scam", c.post("/api/fraud/check", headers=auth(tok),
          json={"content": "URGENT you WON lottery! pay processing fee, share OTP http://claim-prize.xyz"}))
assert r["verdict"] == "dangerous", r
print("        verdict:", r["verdict"], "| signals:", len(r["signals"]))
r = check("fraud check safe", c.post("/api/fraud/check", headers=auth(tok),
          json={"content": "Your parcel from the library is ready for pickup tomorrow."}))
print("        verdict:", r["verdict"])
# inbox: poll until a drill message is planted (50% chance per call)
msgs = []
for _ in range(12):
    r = c.get("/api/fraud/inbox", headers=auth(tok)).json()
    msgs = [m for m in r["messages"] if not m["resolved"]]
    if msgs:
        break
check("fraud inbox", c.get("/api/fraud/inbox", headers=auth(tok)))
assert msgs, "expected at least one planted drill message"
r = check("fraud react", c.post(f"/api/fraud/inbox/{msgs[0]['id']}/react", headers=auth(tok),
          json={"action": "reported"}))
print("        was_fraud:", r["was_fraud"], "| coins:", r["coins_delta"])
check("fraud react again blocked", c.post(f"/api/fraud/inbox/{msgs[0]['id']}/react",
      headers=auth(tok), json={"action": "clicked"}), 409)
check("fraud bad action", c.post(f"/api/fraud/inbox/{msgs[0]['id']}/react",
      headers=auth(tok), json={"action": "yolo"}), 400)

# ---------------------------------------------------------------- stocks: gated for low tier
check("stocks gated for low tier", c.get("/api/sim/stocks/market", headers=auth(tok)), 403)

# create an expert user (all answers correct = index 0)
r = c.post("/api/auth/signup", json={
    "email": "vik@test.com", "username": "vik", "password": "secret123",
    "name": "Vikram", "age": 35, "language": "en"})
tok2 = r.json()["token"]
c.put("/api/profile/financial", headers=auth(tok2), json={
    "profession": "software engineer", "income_bracket": ">100k", "income_stability": "stable",
    "goals": [{"goal": "Early retirement", "horizon_years": 15}]})
r = c.post("/api/assessment/start", headers=auth(tok2)).json()
r = c.post("/api/assessment/submit", headers=auth(tok2),
           json={"session_id": r["session_id"], "answers": [0] * 8}).json()
print("        second user tier:", r["tier"])
assert r["tier"] in ("advanced", "expert")

r = check("stocks market (advanced user)", c.get("/api/sim/stocks/market", headers=auth(tok2)))
sym = r["stocks"][0]["symbol"]
price = r["stocks"][0]["price"]
print("        market phase:", r["phase"], "| first stock:", sym, price)
r = check("stock buy", c.post("/api/sim/stocks/order", headers=auth(tok2),
          json={"symbol": sym, "side": "buy", "quantity": 2}))
check("stock oversell rejected", c.post("/api/sim/stocks/order", headers=auth(tok2),
      json={"symbol": sym, "side": "sell", "quantity": 999}), 400)
check("stock sell", c.post("/api/sim/stocks/order", headers=auth(tok2),
      json={"symbol": sym, "side": "sell", "quantity": 1}))
check("stock unknown symbol", c.post("/api/sim/stocks/order", headers=auth(tok2),
      json={"symbol": "XXX", "side": "buy", "quantity": 1}), 404)
r = check("portfolio", c.get("/api/sim/stocks/portfolio", headers=auth(tok2)))
print("        holdings:", len(r["holdings"]), "| insight:", r["behavior_insight"][:60])

# ---------------------------------------------------------------- chat
r = check("ai chat", c.post("/api/chat/ai", headers=auth(tok), json={"text": "What is an EMI loan?"}))
print("        ai reply:", r["reply"]["text"][:80])
assert "confidence" in r["reply"] and r["reply"]["confidence_level"] in ("high", "medium", "low")
print("        confidence:", r["reply"]["confidence"], r["reply"]["confidence_level"])
# hallucination guard: in-scope banking question should ground well (not low)
r = check("ai chat grounded question", c.post("/api/chat/ai", headers=auth(tok),
          json={"text": "How does compound interest work on my savings?"}))
assert r["reply"]["confidence_level"] in ("high", "medium"), r["reply"]
print("        grounded level:", r["reply"]["confidence_level"], r["reply"]["confidence"])
# prohibited advice must be deflected, never answered
r = check("ai chat advice deflected", c.post("/api/chat/ai", headers=auth(tok),
          json={"text": "Which stock should I buy to double my money?"}))
assert r["reply"]["caveat"] == "not_advice", r["reply"]
print("        advice caveat:", r["reply"]["caveat"], "| conf:", r["reply"]["confidence"])
# off-topic question => low confidence, suppressed to a safe grounded fallback
r = check("ai chat off-topic low confidence", c.post("/api/chat/ai", headers=auth(tok),
          json={"text": "Can you write me a python function to sort a list?"}))
assert r["reply"]["confidence_level"] == "low" and r["reply"]["caveat"] == "low_confidence", r["reply"]
print("        off-topic level:", r["reply"]["confidence_level"], "| conf:", r["reply"]["confidence"])
r = check("ai chat missing EMI details", c.post("/api/chat/ai", headers=auth(tok),
          json={"text": "Calculate my EMI"}))
assert r["reply"]["action"] == "ASK" and r["reply"]["failure_category"] == "MISSING_INFORMATION", r["reply"]
r = check("ai chat EMI details supplied next turn", c.post("/api/chat/ai", headers=auth(tok),
          json={"text": "5 lakh at 10% for 3 years"}))
assert r["reply"]["action"] == "ANSWER" and "16,134" in r["reply"]["text"], r["reply"]
print("        slot-filling:", r["reply"]["text"][:70])
r = check("ai chat ambiguous interest", c.post("/api/chat/ai", headers=auth(tok),
          json={"text": "What are the charges?"}))
assert r["reply"]["action"] == "ASK" and r["reply"]["options"], r["reply"]
print("        ambiguous action:", r["reply"]["action"], [o["label"] for o in r["reply"]["options"]])
r = check("ai chat context follow-up", c.post("/api/chat/ai", headers=auth(tok),
          json={"text": "Tell me about home loans"}))
r = check("ai chat follow-up resolved", c.post("/api/chat/ai", headers=auth(tok),
          json={"text": "What about the interest?"}))
assert r["reply"]["action"] == "ANSWER" and r["reply"]["analysis"]["intent"] == "loan_interest_rate", r["reply"]
r = check("ai chat multi-intent", c.post("/api/chat/ai", headers=auth(tok),
          json={"text": "Help me set a budget and also how do I improve my credit score?"}))
assert r["reply"]["failure_category"] == "MULTI_INTENT", r["reply"]
print("        multi-intent action:", r["reply"]["action"])
r = check("ai chat risky action asks confirmation", c.post("/api/chat/ai", headers=auth(tok),
          json={"text": "I want to close my bank account"}))
assert r["reply"]["failure_category"] == "RISKY_ACTION_CONFIRMATION", r["reply"]
r = check("ai chat risky action confirmed", c.post("/api/chat/ai", headers=auth(tok), json={"text": "yes"}))
assert r["reply"]["action"] == "ANSWER", r["reply"]
check("ai chat unknown intent hint rejected", c.post("/api/chat/ai", headers=auth(tok),
      json={"text": "x", "intent_hint": "nope"}), 422)
r = check("ai chat card number masked", c.post("/api/chat/ai", headers=auth(tok),
          json={"text": "my card 4532 1234 5678 9012 was used for a payment I did not make"}))
hist = c.get("/api/chat/ai/history", headers=auth(tok)).json()["messages"]
assert not any("4532" in m["text"] for m in hist), "card number stored unmasked"
r = check("ai chat hand-off on request", c.post("/api/chat/ai", headers=auth(tok),
          json={"text": "I want to talk to a human"}))
assert r["reply"]["action"] == "HAND_OFF", r["reply"]
r = check("nlu analyze (public, stateless)", c.post("/api/nlu/analyze", json={"text": "hello", "mode": "full"}))
r = check("nlu info", c.get("/api/nlu/info"))
print("        intent backend:", r["active_backend"])
check("nlu analyze rejects bad mode", c.post("/api/nlu/analyze", json={"text": "hi", "mode": "x"}), 422)
check("ai chat empty rejected", c.post("/api/chat/ai", headers=auth(tok), json={"text": "  "}), 400)
check("ai history", c.get("/api/chat/ai/history", headers=auth(tok)))
r = check("ngo chat status (escalated user)", c.get("/api/chat/ngo/status", headers=auth(tok)))
assert r["has_case"] is True
check("ngo chat blocked for user without case", c.post("/api/chat/ngo", headers=auth(tok2),
      json={"text": "hi"}), 403)

# ---------------------------------------------------------------- NGO portal
r = c.post("/api/auth/login", json={"username": "mentor_rahul", "password": "mentor123"})
mtok = r.json()["token"]
check("ngo portal blocked for USER role", c.get("/api/ngo/cases", headers=auth(tok)), 403)
r = check("ngo cases", c.get("/api/ngo/cases", headers=auth(mtok)))
assert r["cases"], "expected escalated case in queue"
case_id = r["cases"][0]["case_id"]
print("        case:", r["cases"][0]["user_name"], "|", r["cases"][0]["reason"])
r = check("ngo case detail + dossier", c.get(f"/api/ngo/cases/{case_id}", headers=auth(mtok)))
assert r["dossier"]["struggles"], "dossier should include struggles"
check("mentor message before accept blocked", c.post(f"/api/ngo/cases/{case_id}/message",
      headers=auth(mtok), json={"text": "hello"}), 403)
check("ngo accept case", c.post(f"/api/ngo/cases/{case_id}/accept", headers=auth(mtok)))
check("mentor sends message", c.post(f"/api/ngo/cases/{case_id}/message", headers=auth(mtok),
      json={"text": "Let us go through budgeting together, step by step."}))
check("user replies on mentor line", c.post("/api/chat/ngo", headers=auth(tok),
      json={"text": "Thank you, I keep getting the quiz wrong."}))
r = check("case messages", c.get(f"/api/ngo/cases/{case_id}/messages", headers=auth(mtok)))
print("        thread length:", len(r["messages"]))
check("user ngo history", c.get("/api/chat/ngo/history", headers=auth(tok)))

# consent revocation hides the case from the queue
check("revoke ngo consent", c.post("/api/profile/consent", headers=auth(tok),
      json={"consent_type": "ngo_share", "granted": False}))
r = check("ngo cases after revoke", c.get("/api/ngo/cases", headers=auth(mtok)))
assert not any(x["case_id"] == case_id for x in r["cases"]), "revoked user must vanish from queue"
print("        case hidden after consent revoked")
check("case detail blocked after revoke", c.get(f"/api/ngo/cases/{case_id}", headers=auth(mtok)), 403)
check("re-grant consent", c.post("/api/profile/consent", headers=auth(tok),
      json={"consent_type": "ngo_share", "granted": True}))
check("ngo resolve case", c.post(f"/api/ngo/cases/{case_id}/resolve", headers=auth(mtok)))

# ---------------------------------------------------------------- admin
r = c.post("/api/auth/login", json={"username": "admin", "password": "admin123"})
atok = r.json()["token"]
check("admin blocked for mentor", c.get("/api/admin/stats", headers=auth(mtok)), 403)
check("admin stats", c.get("/api/admin/stats", headers=auth(atok)))
check("admin provision ngo", c.post("/api/admin/ngo", headers=auth(atok), json={
    "email": "meera@sahyog.org", "username": "mentor_meera", "password": "mentor456",
    "name": "Meera Joshi", "ngo_name": "Sahyog Trust", "certification_id": "NGO-IND-2026-9001",
    "languages": ["en", "ta"]}), 201)
check("admin duplicate cert rejected", c.post("/api/admin/ngo", headers=auth(atok), json={
    "email": "x@x.org", "username": "xx1", "password": "mentor456",
    "name": "Xavier Rao", "ngo_name": "Another Trust", "certification_id": "NGO-IND-2026-9001"}), 409)
check("admin list ngos", c.get("/api/admin/ngo", headers=auth(atok)))
check("admin list users", c.get("/api/admin/users", headers=auth(atok)))
check("new mentor can login", c.post("/api/auth/login",
      json={"username": "mentor_meera", "password": "mentor456"}))

# ---------------------------------------------------------------- wallet transactions
check("wallet transactions", c.get("/api/wallet/transactions", headers=auth(tok)))

print(f"\n===== RESULT: {PASS} passed, {FAIL} failed =====")
sys.exit(1 if FAIL else 0)
