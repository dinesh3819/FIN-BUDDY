"""Bank operations simulator: a session-based stage engine driving the sub-agents.

Flow: start -> (respond -> respond -> ...) -> complete. Each respond scores the
user's action through the Behavior agent (coins/xp + struggle signal feeding the
Learning agent), and the Document / Compliance / Loan agents supply the realistic
content at document, compliance and loan-offer stages.
"""
import random
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..agents.bank_agents import ScenarioManager, assess_loan, assess_reaction, compliance_agent, document_agent
from ..content_bank import BANK_FLOWS, COMPLIANCE_OPTIONS, DOC_ACTIONS
from ..database import get_db
from ..models import BankSession, User
from ..nlu.entities import fd_maturity
from ..schemas import Choice
from ..security import get_current_user
from ..services import adjust_wallet, check_escalation, clear_struggle, log_event, record_struggle, update_behavior

router = APIRouter(prefix="/api/bank", tags=["bank-simulator"])


class RespondIn(BaseModel):
    choice: Optional[Choice] = None
    value: Optional[str] = Field(None, max_length=200)


def _flow(flow_id: str) -> dict:
    f = BANK_FLOWS.get(flow_id)
    if f is None:
        raise HTTPException(404, "Unknown bank flow")
    return f


def _stage_map(flow: dict) -> dict:
    return {s["id"]: s for s in flow["stages"]}


def _current(session: BankSession, flow: dict):
    if session.cursor >= len(session.plan):
        return None
    return _stage_map(flow)[session.plan[session.cursor]]


# ----------------------------------------------------- dynamic content (agents)
def _loan_offers(data: dict) -> dict:
    return assess_loan(
        income=data.get("income", 0), rent=data.get("rent", 0),
        existing_emi=data.get("existing_emi", 0), other_expenses=0,
        credit_score=data.get("credit_score", 700),
        requested_amount=data.get("requested_amount", 0),
        tenure_years=data.get("tenure_years", 5))


def _compliance_view(data: dict):
    """Returns (action_finding_or_None, all_findings). The first 'action' finding
    becomes an interactive choice; otherwise the stage is informational."""
    result = compliance_agent(data)
    action = next((f for f in result["findings"] if f["severity"] == "action"), None)
    return action, result["findings"]


def _public_stage(session: BankSession, flow: dict) -> dict:
    stage = _current(session, flow)
    if stage is None:
        return {"finished": True}
    kind = stage["kind"]
    view = {"stage_id": stage["id"], "category": stage.get("category"),
            "progress": session.cursor, "total": len(session.plan)}
    if session.cursor == 0:
        view["mood_note"] = session.context.get("mood_note")

    if kind == "narration":
        view.update(kind="narration", speaker=stage.get("speaker", "Bank"), text=stage["text"])
    elif kind == "complete":
        view.update(kind="complete", text=stage["text"])
    elif kind == "input":
        view.update(kind="input", prompt=stage["prompt"], numeric=stage.get("numeric", False))
    elif kind == "choice":
        view.update(kind="choice", prompt=stage["prompt"],
                    options=[{"text": o["text"]} for o in stage["options"]])
    elif kind == "document":
        verdict = document_agent(stage["doc_type"], stage.get("defect"))
        view.update(kind="choice", prompt=stage["prompt"],
                    context_note=f"🔍 Verification: {verdict['reason']} (confidence {int(verdict['confidence']*100)}%)",
                    options=[{"text": DOC_ACTIONS[a]} for a in ("accept", "reupload", "clarify", "reject")])
    elif kind == "compliance":
        action, findings = _compliance_view(session.data)
        notes = " ".join(f"• {f['message']}" for f in findings) or "All compliance checks cleared."
        if action:
            correct_label, distractors = COMPLIANCE_OPTIONS[action["correct_action"]]
            opts = [correct_label] + distractors
            random.Random(stage["id"] + session.id).shuffle(opts)
            view.update(kind="choice", prompt=f"{action['message']} What should you do?",
                        context_note=f"⚖️ Compliance: {notes}", options=[{"text": o} for o in opts])
        else:
            view.update(kind="narration", speaker="Compliance", text=f"⚖️ {notes}")
    elif kind == "loan_offer":
        offers = _loan_offers(session.data)
        opts = []
        for o in offers["offers"]:
            opts.append({"text": f"₹{int(o['amount']):,} · EMI ₹{int(o['emi']):,}/mo · {o['tenure_years']} yrs "
                                 f"· total interest ₹{int(o['total_interest']):,}"})
        opts.append({"text": "Decline for now. I'll reconsider"})
        view.update(kind="choice", prompt=stage["prompt"],
                    context_note=f"📊 Assessment: {offers['explanation']}", options=opts)
    return view


# ----------------------------------------------------- scoring / processing
def _apply_score(db: Session, user: User, session: BankSession, category: str,
                 correct: bool) -> dict:
    """Route a scored action through the Behavior agent → wallet + learning loop."""
    res = assess_reaction(category, correct, session.context.get("difficulty", "easy"))
    adjust_wallet(db, user.id, coins=res["coins"], xp=res["xp"],
                  reason=f"Bank sim: {category} ({'correct' if correct else 'mistake'})")
    session.coins_earned += res["coins"]
    session.xp_earned += res["xp"]
    update_behavior(db, user.id, category, correct)
    session.signals = session.signals + [{"stage": session.plan[session.cursor],
                                           "category": category, "correct": correct}]
    escalated = False
    if res["concept"]:
        if correct:
            clear_struggle(db, user.id, res["concept"])
        else:
            record_struggle(db, user.id, res["concept"])
            escalated = check_escalation(db, user, res["concept"]) is not None
    return {"coins_delta": res["coins"], "xp_delta": res["xp"], "escalated_to_mentor": escalated}


def _artifacts(flow_id: str, stage: dict, data: dict) -> dict:
    out = {}
    for a in stage.get("artifacts", []):
        if a == "account_number":
            out["Account number"] = f"{random.randint(10**10, 10**11 - 1)}"
        elif a == "customer_id":
            out["Customer ID"] = f"CIF{random.randint(10**6, 10**7 - 1)}"
        elif a == "ifsc":
            out["IFSC"] = "FINB0001234"
        elif a == "debit_card":
            out["Debit card"] = "Dispatched (arrives in 7 days)"
        elif a == "netbanking_id":
            out["Net-banking ID"] = f"user{random.randint(1000, 9999)}"
        elif a in ("deposit_receipt", "withdrawal_receipt", "fd_receipt", "sanction_letter"):
            out[a.replace("_", " ").title()] = f"#{random.randint(10**7, 10**8 - 1)}"
        elif a == "reference_number":
            out["Reference number"] = f"TXN{random.randint(10**8, 10**9 - 1)}"
        elif a == "updated_balance":
            out["Updated balance"] = "Reflected after processing"
        elif a == "fd_number":
            out["FD number"] = f"FD{random.randint(10**6, 10**7 - 1)}"
        elif a in ("maturity_date", "disbursement", "repayment_schedule", "cash"):
            out[a.replace("_", " ").title()] = "Issued"
        elif a == "maturity_value":
            amt = float(data.get("fd_amount", 0))
            rate = float(data.get("fd_rate", 6.5))
            yrs = float(data.get("fd_years", 1))
            value = fd_maturity(amt, rate, yrs * 12)  # quarterly compounding, same as the chat calculator
            out["Maturity value"] = f"₹{int(value):,} (after {yrs:g} yr @ {rate:g}%, compounded quarterly)"
    return out


def _process(db: Session, user: User, session: BankSession, flow: dict,
             stage: dict, body: RespondIn) -> dict:
    kind = stage["kind"]

    if kind == "narration":
        return {"ok": True}

    if kind == "input":
        val = (body.value or "").strip()
        if not val:
            return {"ok": False, "error": "This field is required: a missing field stalls the process."}
        if stage.get("numeric"):
            try:
                num = float(val.replace(",", ""))
            except ValueError:
                return {"ok": False, "error": "Please enter a valid number."}
            if num <= 0:
                return {"ok": False, "error": "Amount must be greater than zero."}
            session.data = {**session.data, stage["field"]: num}
        else:
            session.data = {**session.data, stage["field"]: val}
        return {"ok": True, **_apply_score(db, user, session, stage["category"], True)}

    if kind == "choice":
        opts = stage["options"]
        if body.choice is None or not (0 <= body.choice < len(opts)):
            return {"ok": False, "error": "Please choose an option."}
        chosen = opts[body.choice]
        if chosen.get("sets"):
            session.data = {**session.data, **chosen["sets"]}
        score = _apply_score(db, user, session, stage["category"], chosen["correct"])
        return {"ok": True, "correct": chosen["correct"], "explanation": chosen["explain"], **score}

    if kind == "document":
        verdict = document_agent(stage["doc_type"], stage.get("defect"))
        actions = ["accept", "reupload", "clarify", "reject"]
        if body.choice is None or not (0 <= body.choice < len(actions)):
            return {"ok": False, "error": "Choose how to handle the document."}
        correct = actions[body.choice] == verdict["correct_action"]
        explain = (f"Right call: the correct action here was to {verdict['correct_action']}." if correct
                   else f"Not ideal. Given: {verdict['reason']}: the right action was to {verdict['correct_action']}.")
        score = _apply_score(db, user, session, stage["category"], correct)
        return {"ok": True, "correct": correct, "explanation": explain, **score}

    if kind == "compliance":
        action, _ = _compliance_view(session.data)
        if action is None:
            return {"ok": True}  # informational, just advance
        correct_label, distractors = COMPLIANCE_OPTIONS[action["correct_action"]]
        opts = [correct_label] + distractors
        random.Random(stage["id"] + session.id).shuffle(opts)
        if body.choice is None or not (0 <= body.choice < len(opts)):
            return {"ok": False, "error": "Choose a compliance action."}
        correct = opts[body.choice] == correct_label
        explain = ("Correct: that satisfies the rule." if correct
                   else f"That doesn't satisfy the rule. The right step: {correct_label.lower()}.")
        score = _apply_score(db, user, session, stage["category"], correct)
        return {"ok": True, "correct": correct, "explanation": explain, **score}

    if kind == "loan_offer":
        offers = _loan_offers(session.data)["offers"]
        n = len(offers)
        if body.choice is None or not (0 <= body.choice <= n):  # n == decline
            return {"ok": False, "error": "Pick an offer or decline."}
        if body.choice == n:  # declined
            score = _apply_score(db, user, session, stage["category"], True)
            return {"ok": True, "correct": True,
                    "explanation": "Declining is always your right: no obligation to borrow.", **score}
        chosen = offers[body.choice]
        worst = max(offers, key=lambda o: o["total_interest"])
        poor = chosen is worst and n > 1
        session.data = {**session.data, "chosen_offer": chosen}
        explain = ("You picked the longest tenure: lowest EMI but the most total interest. "
                   "Shorter tenure saves money if you can afford the higher EMI." if poor
                   else f"Good balance. EMI ₹{int(chosen['emi']):,} with total interest "
                        f"₹{int(chosen['total_interest']):,}.")
        score = _apply_score(db, user, session, stage["category"], not poor)
        return {"ok": True, "correct": not poor, "explanation": explain, **score}

    return {"ok": True}


# ----------------------------------------------------- endpoints
@router.get("/behavior")
def behavior(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """The Behavior agent's rolling read of the user: strengths, weaknesses, and
    per-category tallies. The Learning agent uses the same signals to adapt."""
    from ..services import behavior_summary
    return behavior_summary(db, user.id)


@router.get("/flows")
def flows(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    done = {s.flow for s in db.query(BankSession)
            .filter(BankSession.user_id == user.id, BankSession.status == "completed").all()}
    return {"flows": [{"id": fid, "title": f["title"], "description": f["description"],
                       "completed": fid in done} for fid, f in BANK_FLOWS.items()]}


@router.post("/{flow_id}/start")
def start(flow_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    flow = _flow(flow_id)
    difficulty = "medium" if user.literacy_tier in ("advanced", "expert") else "easy"
    ctx = ScenarioManager.roll_context(difficulty)
    plan = ScenarioManager.activate_events(flow["stages"], difficulty)
    data = {"age": user.age, "credit_score": random.randint(630, 790)}
    session = BankSession(user_id=user.id, flow=flow_id, plan=plan, cursor=0,
                          data=data, signals=[], context=ctx)
    db.add(session)
    log_event(db, user.id, "bank_sim_started", {"flow": flow_id, "mood": ctx["mood"]})
    db.commit()
    return {"session_id": session.id, "context": ctx, "stage": _public_stage(session, flow)}


@router.get("/session/{session_id}")
def get_session(session_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    session = db.get(BankSession, session_id)
    if session is None or session.user_id != user.id:
        raise HTTPException(404, "Session not found")
    flow = _flow(session.flow)
    return {"session_id": session.id, "status": session.status, "flow": session.flow,
            "stage": _public_stage(session, flow),
            "coins_earned": session.coins_earned, "xp_earned": session.xp_earned}


@router.post("/session/{session_id}/respond")
def respond(session_id: str, body: RespondIn,
            user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    session = db.get(BankSession, session_id)
    if session is None or session.user_id != user.id:
        raise HTTPException(404, "Session not found")
    if session.status == "completed":
        raise HTTPException(409, "This simulation is already complete")
    flow = _flow(session.flow)
    stage = _current(session, flow)
    if stage is None:
        raise HTTPException(409, "No active stage")

    result = _process(db, user, session, flow, stage, body)
    if not result.get("ok"):
        db.commit()
        return {"accepted": False, "error": result["error"], "stage": _public_stage(session, flow)}

    # advance
    session.cursor += 1
    completed = None
    nxt = _current(session, flow)
    if nxt is not None and nxt["kind"] == "complete":
        # auto-resolve the terminal stage: artifacts + completion bonus + summary
        session.cursor += 1
        session.status = "completed"
        adjust_wallet(db, user.id, coins=nxt["reward_coins"], xp=nxt["reward_xp"],
                      reason=f"Completed bank flow: {flow['title']}")
        session.coins_earned += nxt["reward_coins"]
        session.xp_earned += nxt["reward_xp"]
        clear_struggle(db, user.id, nxt.get("concept", ""))
        correct = sum(1 for s in session.signals if s["correct"])
        completed = {
            "text": nxt["text"],
            "artifacts": _artifacts(session.flow, nxt, session.data),
            "reward": {"coins": nxt["reward_coins"], "xp": nxt["reward_xp"]},
            "score": {"correct": correct, "total": len(session.signals)},
            "coins_earned": session.coins_earned, "xp_earned": session.xp_earned,
        }
        log_event(db, user.id, "bank_sim_completed",
                  {"flow": session.flow, "correct": correct, "total": len(session.signals)})

    db.commit()
    out = {"accepted": True,
           "feedback": {k: result[k] for k in ("correct", "explanation", "coins_delta",
                                               "xp_delta", "escalated_to_mentor") if k in result}}
    if completed:
        out["completed"] = completed
    else:
        out["stage"] = _public_stage(session, flow)
    return out
