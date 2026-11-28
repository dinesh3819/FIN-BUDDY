from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..agents.graphs import generate_assessment, score_assessment
from ..database import get_db
from ..models import AssessmentSession, FinancialProfile, TierHistory, User
from ..schemas import Choice, ObjectId
from ..security import get_current_user
from ..services import adjust_wallet, initial_coin_allocation, log_event

router = APIRouter(prefix="/api/assessment", tags=["assessment"])


class SubmitIn(BaseModel):
    session_id: ObjectId
    answers: list[Choice] = Field(max_length=50)


@router.post("/start")
def start(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    fp = db.get(FinancialProfile, user.id)
    if fp is None or not fp.income_bracket:
        raise HTTPException(400, "Complete your financial profile first (PUT /api/profile/financial)")
    questions = generate_assessment(fp.profession, fp.income_bracket, fp.income_stability)
    session = AssessmentSession(user_id=user.id, questions=questions)
    db.add(session)
    log_event(db, user.id, "assessment_started", {"num_questions": len(questions)})
    db.commit()
    public_qs = [{"id": q["id"], "text": q["text"], "options": q["options"]} for q in questions]
    return {"session_id": session.id, "questions": public_qs}


@router.post("/submit")
def submit(body: SubmitIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    session = db.get(AssessmentSession, body.session_id)
    if session is None or session.user_id != user.id:
        raise HTTPException(404, "Assessment session not found")
    if session.completed:
        raise HTTPException(409, "Assessment already submitted")
    if len(body.answers) != len(session.questions):
        raise HTTPException(400, f"Expected {len(session.questions)} answers")

    result = score_assessment(session.questions, body.answers)
    session.answers = body.answers
    session.score = result["score"]
    session.tier = result["tier"]
    session.completed = True

    first_assessment = user.literacy_tier == "unassessed"
    user.literacy_tier = result["tier"]
    db.add(TierHistory(user_id=user.id, tier=result["tier"], score=result["score"],
                       reason="initial assessment" if first_assessment else "re-assessment"))

    if first_assessment:
        fp = db.get(FinancialProfile, user.id)
        coins = initial_coin_allocation(fp.income_bracket if fp else "", fp.income_stability if fp else "")
        adjust_wallet(db, user.id, coins=coins, xp=10, reason="Welcome allocation (based on profile)")

    log_event(db, user.id, "assessment_completed", {"score": result["score"], "tier": result["tier"]})
    db.commit()
    return {"score": result["score"], "tier": result["tier"], "recommendation": result["recommendation"]}


@router.get("/history")
def history(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    tiers = (db.query(TierHistory).filter(TierHistory.user_id == user.id)
             .order_by(TierHistory.created_at.asc()).all())
    return {"history": [{"tier": t.tier, "score": t.score, "reason": t.reason,
                         "at": t.created_at.isoformat()} for t in tiers]}
