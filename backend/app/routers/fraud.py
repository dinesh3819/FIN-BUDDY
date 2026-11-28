import random

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..content import FRAUD_TEXT_SIGNALS, FRAUD_URL_SIGNALS, HONEYPOT_TEMPLATES
from ..database import get_db
from ..models import FraudCheck, FraudInboxMessage, User
from ..schemas import LongText
from ..security import get_current_user
from ..services import adjust_wallet, check_escalation, log_event, record_struggle

router = APIRouter(prefix="/api/fraud", tags=["fraud-shield"])


class CheckIn(BaseModel):
    content: LongText


class ReactIn(BaseModel):
    action: str = Field(max_length=20)  # clicked | reported | ignored


@router.post("/check")
def check_content(body: CheckIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Passive scrubber: paste a suspicious SMS/link, get a verdict with signals."""
    text = body.content.lower()
    signals = []
    for s in FRAUD_URL_SIGNALS:
        if s in text:
            signals.append(f"Suspicious URL pattern: '{s}'")
    for s in FRAUD_TEXT_SIGNALS:
        if s in text:
            signals.append(f"Pressure/scam keyword: '{s}'")
    if "http://" in text:
        signals.append("Insecure link (http, not https)")
    score = len(signals)
    verdict = "dangerous" if score >= 3 else "suspicious" if score >= 1 else "likely_safe"
    db.add(FraudCheck(user_id=user.id, content=body.content[:2000], verdict=verdict, signals=signals))
    log_event(db, user.id, "fraud_check", {"verdict": verdict, "signal_count": score})
    db.commit()
    advice = {
        "dangerous": "Do NOT click or reply. Block the sender. Real institutions never ask for OTP/PIN via links.",
        "suspicious": "Be careful. Verify through the official app or by visiting the branch before acting.",
        "likely_safe": "No obvious scam signals found, but when in doubt, verify through official channels.",
    }[verdict]
    return {"verdict": verdict, "signals": signals, "advice": advice}


@router.get("/inbox")
def inbox(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """In-app simulated inbox. If the user has fewer than 2 unresolved drills,
    the agent occasionally plants a new message (never a real SMS)."""
    unresolved = (db.query(FraudInboxMessage)
                  .filter(FraudInboxMessage.user_id == user.id, FraudInboxMessage.resolved == False)  # noqa: E712
                  .count())
    if unresolved < 2 and random.random() < 0.5:
        tpl = random.choice(HONEYPOT_TEMPLATES)
        db.add(FraudInboxMessage(user_id=user.id, sender=tpl["sender"],
                                 body=tpl["body"], is_fraud=tpl["is_fraud"]))
        db.commit()
    rows = (db.query(FraudInboxMessage).filter(FraudInboxMessage.user_id == user.id)
            .order_by(FraudInboxMessage.created_at.desc()).limit(20).all())
    return {"messages": [{
        "id": m.id, "sender": m.sender, "body": m.body, "resolved": m.resolved,
        "user_action": m.user_action or None,
        "was_fraud": m.is_fraud if m.resolved else None,  # revealed only after acting
        "outcome": m.outcome or None,
    } for m in rows]}


@router.post("/inbox/{message_id}/react")
def react(message_id: str, body: ReactIn,
          user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if body.action not in ("clicked", "reported", "ignored"):
        raise HTTPException(400, "action must be clicked | reported | ignored")
    msg = db.get(FraudInboxMessage, message_id)
    if msg is None or msg.user_id != user.id:
        raise HTTPException(404, "Message not found")
    if msg.resolved:
        raise HTTPException(409, "Already resolved")

    # Reward/penalty matrix (from the product spec):
    # fraud + clicked  -> penalty | fraud + reported/ignored -> reward
    # real  + clicked/ignored(ok) -> small reward | real + reported -> small penalty (false alarm)
    if msg.is_fraud:
        if body.action == "clicked":
            coins, xp = -50, -20
            outcome = ("That was a scam! In real life this could have emptied your account. "
                       "Coins deducted: review the fraud lesson.")
            record_struggle(db, user.id, "fraud_awareness")
            check_escalation(db, user, "fraud_awareness")
        else:
            coins, xp = 30, 15
            outcome = "Well done: that was a scam and you didn't fall for it!"
    else:
        if body.action == "reported":
            coins, xp = -10, -5
            outcome = ("That message was actually genuine (official sender, no OTP/link asks). Over-reporting "
                       "is safer than clicking, but learn the signs of real messages.")
        else:
            coins, xp = 15, 10
            outcome = "Correct: that was a genuine message handled sensibly."

    msg.resolved = True
    msg.user_action = body.action
    msg.outcome = outcome
    adjust_wallet(db, user.id, coins=coins, xp=xp, reason=f"Fraud drill: {body.action}")
    log_event(db, user.id, "fraud_drill_reacted",
              {"was_fraud": msg.is_fraud, "action": body.action, "coins": coins})
    db.commit()
    return {"was_fraud": msg.is_fraud, "outcome": outcome, "coins_delta": coins, "xp_delta": xp}
