from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import ChatMessage, MentorAssignment, NGOProfile, User
from ..schemas import Message
from ..security import require_role
from ..services import has_ngo_consent, log_event

router = APIRouter(prefix="/api/ngo", tags=["ngo-portal"])

mentor_only = require_role("NGO_MENTOR", "SUPER_ADMIN")


class MessageIn(BaseModel):
    text: Message


@router.get("/cases")
def cases(mentor: User = Depends(mentor_only), db: Session = Depends(get_db)):
    rows = (db.query(MentorAssignment)
            .filter(MentorAssignment.status.in_(["open", "active"]))
            .order_by(MentorAssignment.created_at.desc()).all())
    out = []
    for a in rows:
        u = db.get(User, a.user_id)
        # Consent is checked live: a user who revoked consent disappears from the queue.
        if u is None or not has_ngo_consent(db, u.id):
            continue
        out.append({"case_id": a.id, "user_name": u.name, "language": u.language,
                    "tier": u.literacy_tier, "status": a.status,
                    "reason": a.trigger_reason, "mine": a.mentor_id == mentor.id,
                    "opened_at": a.created_at.isoformat()})
    return {"cases": out}


@router.get("/cases/{case_id}")
def case_detail(case_id: str, mentor: User = Depends(mentor_only), db: Session = Depends(get_db)):
    a = db.get(MentorAssignment, case_id)
    if a is None:
        raise HTTPException(404, "Case not found")
    u = db.get(User, a.user_id)
    if u is None or not has_ngo_consent(db, u.id):
        raise HTTPException(403, "User has revoked data-sharing consent")
    return {"case_id": a.id, "status": a.status, "reason": a.trigger_reason,
            "dossier": a.dossier,
            "user": {"name": u.name, "language": u.language, "tier": u.literacy_tier}}


@router.post("/cases/{case_id}/accept")
def accept_case(case_id: str, mentor: User = Depends(mentor_only), db: Session = Depends(get_db)):
    a = db.get(MentorAssignment, case_id)
    if a is None:
        raise HTTPException(404, "Case not found")
    if a.status == "resolved":
        raise HTTPException(409, "Case already resolved")
    a.mentor_id = mentor.id
    a.status = "active"
    profile = db.get(NGOProfile, mentor.id)
    intro = (f"Hi! I'm {mentor.name} from {profile.ngo_name if profile else 'your support NGO'}. "
             "I saw you've been finding a topic tricky: no problem at all, let's work through it together!")
    db.add(ChatMessage(user_id=a.user_id, channel="ngo", sender_type="mentor",
                       sender_id=mentor.id, text=intro))
    log_event(db, a.user_id, "mentor_case_accepted", {"mentor": mentor.name})
    db.commit()
    return {"case_id": a.id, "status": a.status}


@router.post("/cases/{case_id}/message")
def send_message(case_id: str, body: MessageIn,
                 mentor: User = Depends(mentor_only), db: Session = Depends(get_db)):
    a = db.get(MentorAssignment, case_id)
    if a is None:
        raise HTTPException(404, "Case not found")
    if a.mentor_id != mentor.id:
        raise HTTPException(403, "Accept the case first")
    if not has_ngo_consent(db, a.user_id):
        raise HTTPException(403, "User has revoked data-sharing consent")
    msg = ChatMessage(user_id=a.user_id, channel="ngo", sender_type="mentor",
                      sender_id=mentor.id, text=body.text)
    db.add(msg)
    db.commit()
    return {"message": {"id": msg.id, "text": msg.text, "at": msg.created_at.isoformat()}}


@router.get("/cases/{case_id}/messages")
def case_messages(case_id: str, mentor: User = Depends(mentor_only), db: Session = Depends(get_db)):
    a = db.get(MentorAssignment, case_id)
    if a is None:
        raise HTTPException(404, "Case not found")
    rows = (db.query(ChatMessage)
            .filter(ChatMessage.user_id == a.user_id, ChatMessage.channel == "ngo")
            .order_by(ChatMessage.created_at.asc()).limit(200).all())
    return {"messages": [{"id": m.id, "sender_type": m.sender_type, "text": m.text,
                          "at": m.created_at.isoformat()} for m in rows]}


@router.post("/cases/{case_id}/resolve")
def resolve(case_id: str, mentor: User = Depends(mentor_only), db: Session = Depends(get_db)):
    a = db.get(MentorAssignment, case_id)
    if a is None:
        raise HTTPException(404, "Case not found")
    if a.mentor_id != mentor.id:
        raise HTTPException(403, "Accept the case first")
    a.status = "resolved"
    log_event(db, a.user_id, "mentor_case_resolved", {"mentor": mentor.name})
    db.commit()
    return {"case_id": a.id, "status": "resolved"}
