from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..agents.graphs import ai_chat_reply
from ..database import get_db
from ..models import ChatMessage, ConceptStruggle, MentorAssignment, User
from ..security import get_current_user
from ..services import log_event

router = APIRouter(prefix="/api/chat", tags=["chat"])


class MessageIn(BaseModel):
    text: str


def _msg_out(m: ChatMessage) -> dict:
    out = {"id": m.id, "sender_type": m.sender_type, "text": m.text,
           "at": m.created_at.isoformat()}
    if m.sender_type == "ai":
        out["confidence"] = m.confidence
        out["confidence_level"] = m.confidence_level or None
        out["caveat"] = m.caveat or None
    return out


# ------------------------------------------------------------ AI assistant
@router.post("/ai")
def ai_chat(body: MessageIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not body.text.strip():
        raise HTTPException(400, "Empty message")
    db.add(ChatMessage(user_id=user.id, channel="ai", sender_type="user", text=body.text))
    struggles = [{"concept": r.concept, "attempts": r.attempts}
                 for r in db.query(ConceptStruggle).filter(ConceptStruggle.user_id == user.id).all()]
    result = ai_chat_reply(body.text, user.language, user.literacy_tier, struggles)
    msg = ChatMessage(user_id=user.id, channel="ai", sender_type="ai", text=result["reply"],
                      confidence=result["confidence"], confidence_level=result["level"],
                      caveat=result["caveat"] or "")
    db.add(msg)
    log_event(db, user.id, "ai_chat",
              {"chars": len(body.text), "confidence": result["confidence"],
               "level": result["level"], "caveat": result["caveat"]})
    db.commit()
    return {"reply": _msg_out(msg)}


@router.get("/ai/history")
def ai_history(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (db.query(ChatMessage)
            .filter(ChatMessage.user_id == user.id, ChatMessage.channel == "ai")
            .order_by(ChatMessage.created_at.asc()).limit(100).all())
    return {"messages": [_msg_out(m) for m in rows]}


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
    msg = ChatMessage(user_id=user.id, channel="ngo", sender_type="user", text=body.text)
    db.add(msg)
    db.commit()
    return {"message": _msg_out(msg)}


@router.get("/ngo/history")
def ngo_history(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (db.query(ChatMessage)
            .filter(ChatMessage.user_id == user.id, ChatMessage.channel == "ngo")
            .order_by(ChatMessage.created_at.asc()).limit(100).all())
    return {"messages": [_msg_out(m) for m in rows]}
