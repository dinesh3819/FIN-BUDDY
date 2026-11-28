from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..agents.chat_agent import caveat_for, chat_reply, confidence_level
from ..database import get_db
from ..models import ChatMessage, MentorAssignment, User
from ..nlu import knowledge as kb
from ..nlu.engine import HAND_OFF
from ..nlu.text import mask_sensitive, normalize
from ..security import get_current_user
from ..services import has_ngo_consent, log_event, open_mentor_case

router = APIRouter(prefix="/api/chat", tags=["chat"])

HISTORY_TURNS = 12
MAX_MESSAGE_CHARS = 1000


class MessageIn(BaseModel):
    text: str = Field(..., max_length=MAX_MESSAGE_CHARS)


class AiMessageIn(MessageIn):
    # Set when the user taps a clarification option: resolves the intent exactly.
    intent_hint: Optional[str] = Field(None, max_length=64)


def _msg_out(m: ChatMessage) -> dict:
    out = {"id": m.id, "sender_type": m.sender_type, "text": m.text,
           "at": m.created_at.isoformat()}
    if m.sender_type == "ai":
        a = m.analysis or {}
        out.update({
            "confidence": m.confidence, "confidence_level": m.confidence_level or None,
            "caveat": m.caveat or None, "action": m.action or "ANSWER",
            "failure_category": m.failure_category or "NONE", "entities": m.entities or {},
            "options": a.get("options", []), "analysis": a,
        })
    return out


def _history(db: Session, user_id: str) -> list[dict]:
    """Recent turns, oldest first, in the engine's context format."""
    rows = (db.query(ChatMessage)
            .filter(ChatMessage.user_id == user_id, ChatMessage.channel == "ai")
            .order_by(ChatMessage.created_at.desc()).limit(HISTORY_TURNS).all())
    turns = []
    for m in reversed(rows):
        if m.sender_type == "user":
            turns.append({"role": "user", "text": m.text})
        elif m.sender_type == "ai":
            turns.append({"role": "assistant", "text": m.text, "analysis": (m.analysis or {}).get("memory", {})})
    return turns


# ------------------------------------------------------------ AI assistant
@router.post("/ai")
def ai_chat(body: AiMessageIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not body.text.strip():
        raise HTTPException(400, "Empty message")
    if body.intent_hint is not None and body.intent_hint not in kb.KB:
        raise HTTPException(422, "Unknown intent_hint")
    history = _history(db, user.id)
    decision = chat_reply(body.text, user.language, user.literacy_tier, history, body.intent_hint)

    case_opened = False
    if decision.action == HAND_OFF:
        recent = [t["text"] for t in history if t["role"] == "user"][-5:] + [decision.masked_text]
        case = open_mentor_case(db, user, f"AI chat hand-off: {decision.failure_category.replace('_', ' ').lower()}",
                                {"failure": decision.failure_category},
                                {"chat_handoff": {"reason": decision.reason, "recent_messages": recent}})
        case_opened = case is not None
        if not case_opened:
            decision.reply = (f"{decision.reason} A human mentor can help, but mentor sharing is switched off for "
                              "your account. Turn it on in Settings → Mentor sharing and I'll connect you. For "
                              "urgent account problems, call your bank's official helpline.")
            decision.options = []

    # The user's text is stored masked: card numbers / OTPs never reach the database.
    db.add(ChatMessage(user_id=user.id, channel="ai", sender_type="user", text=decision.masked_text or body.text))
    analysis = decision.as_dict()
    analysis["memory"] = decision.memory()
    analysis["mentor_case_opened"] = case_opened
    msg = ChatMessage(user_id=user.id, channel="ai", sender_type="ai", text=decision.reply,
                      confidence=round(decision.confidence, 4), confidence_level=confidence_level(decision),
                      caveat=caveat_for(decision) or "", action=decision.action,
                      failure_category=decision.failure_category, entities=decision.entities, analysis=analysis)
    db.add(msg)
    log_event(db, user.id, "ai_chat", {
        "action": decision.action, "failure": decision.failure_category, "intent": decision.intent,
        "confidence": round(decision.confidence, 4), "ms": decision.timings_ms.get("total"),
        "mentor_case_opened": case_opened})
    db.commit()
    return {"reply": _msg_out(msg), "mentor_case_opened": case_opened,
            "mentor_sharing_enabled": has_ngo_consent(db, user.id)}


@router.get("/ai/history")
def ai_history(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (db.query(ChatMessage)
            .filter(ChatMessage.user_id == user.id, ChatMessage.channel == "ai")
            .order_by(ChatMessage.created_at.asc()).limit(100).all())
    return {"messages": [_msg_out(m) for m in rows]}


@router.delete("/ai/history")
def ai_clear(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Start a fresh conversation (clears context such as pending confirmations)."""
    n = (db.query(ChatMessage)
         .filter(ChatMessage.user_id == user.id, ChatMessage.channel == "ai").delete())
    log_event(db, user.id, "ai_chat_cleared", {"messages": n})
    db.commit()
    return {"deleted": n}


# ------------------------------------------------------------ NGO mentor line
@router.get("/ngo/status")
def ngo_status(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    assignment = (db.query(MentorAssignment)
                  .filter(MentorAssignment.user_id == user.id,
                          MentorAssignment.status.in_(["open", "active"]))
                  .first())
    return {"has_case": assignment is not None,
            "status": assignment.status if assignment else None,
            "reason": assignment.trigger_reason if assignment else None}


@router.post("/ngo")
def ngo_send(body: MessageIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    assignment = (db.query(MentorAssignment)
                  .filter(MentorAssignment.user_id == user.id,
                          MentorAssignment.status.in_(["open", "active"]))
                  .first())
    if assignment is None:
        raise HTTPException(403, "The mentor line opens when a mentor case is active for you")
    if not body.text.strip():
        raise HTTPException(400, "Empty message")
    masked, _ = mask_sensitive(normalize(body.text))
    msg = ChatMessage(user_id=user.id, channel="ngo", sender_type="user", text=masked)
    db.add(msg)
    db.commit()
    return {"message": _msg_out(msg)}


@router.get("/ngo/history")
def ngo_history(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (db.query(ChatMessage)
            .filter(ChatMessage.user_id == user.id, ChatMessage.channel == "ngo")
            .order_by(ChatMessage.created_at.asc()).limit(100).all())
    return {"messages": [_msg_out(m) for m in rows]}
