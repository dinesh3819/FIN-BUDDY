from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import ConsentRecord, FinancialProfile, SuggestedPlan, User
from ..schemas import Gender, Goal, PersonName, ShortText
from ..security import get_current_user
from ..services import log_event
from .auth import SUPPORTED_LANGUAGES, user_out

router = APIRouter(prefix="/api/profile", tags=["profile"])

INCOME_BRACKETS = ["<10k", "10k-30k", "30k-60k", "60k-100k", ">100k"]
STABILITY = ["stable", "seasonal", "irregular"]


class BasicProfileIn(BaseModel):
    name: Optional[PersonName] = None
    gender: Optional[Gender] = None
    age: Optional[int] = Field(default=None, ge=18, le=100)


class FinancialIn(BaseModel):
    profession: ShortText = ""
    income_bracket: str = Field("", max_length=16)
    income_stability: str = Field("", max_length=16)
    goals: list[Goal] = Field(default_factory=list, max_length=3)


class LanguageIn(BaseModel):
    language: str = Field(max_length=8)


class ConsentIn(BaseModel):
    consent_type: Literal["ngo_share"] = "ngo_share"
    granted: bool


def profile_out(fp: FinancialProfile) -> dict:
    return {"profession": fp.profession, "income_bracket": fp.income_bracket,
            "income_stability": fp.income_stability, "goals": fp.goals}


@router.get("")
def get_profile(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    fp = db.get(FinancialProfile, user.id)
    return {"user": user_out(user), "financial": profile_out(fp) if fp else None}


@router.put("/basic")
def update_basic(body: BasicProfileIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if body.name is not None:
        user.name = body.name
    if body.gender is not None:
        user.gender = body.gender
    if body.age is not None:
        user.age = body.age
    db.commit()
    return {"user": user_out(user)}


@router.put("/financial")
def update_financial(body: FinancialIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Users can change profession/income/goals at ANY time. Changing them
    supersedes current plan suggestions so agents re-adapt on next fetch."""
    if body.income_bracket and body.income_bracket not in INCOME_BRACKETS:
        raise HTTPException(400, f"income_bracket must be one of {INCOME_BRACKETS}")
    if body.income_stability and body.income_stability not in STABILITY:
        raise HTTPException(400, f"income_stability must be one of {STABILITY}")
    goals = [g.model_dump() for g in body.goals]
    fp = db.get(FinancialProfile, user.id)
    if fp is None:
        fp = FinancialProfile(user_id=user.id)
        db.add(fp)

    changed = (fp.profession != body.profession or fp.income_bracket != body.income_bracket
               or fp.income_stability != body.income_stability or fp.goals != goals)
    fp.profession = body.profession
    fp.income_bracket = body.income_bracket
    fp.income_stability = body.income_stability
    fp.goals = goals

    if changed:
        # Adaptation trigger: retire suggested (not followed) plans; keep
        # plans the user chose to follow, and flag learning for refresh.
        (db.query(SuggestedPlan)
         .filter(SuggestedPlan.user_id == user.id, SuggestedPlan.status == "suggested")
         .update({"status": "superseded"}))
        log_event(db, user.id, "profile_changed",
                  {"profession": body.profession, "income_bracket": body.income_bracket,
                   "income_stability": body.income_stability})
    db.commit()
    return {"financial": profile_out(fp), "adaptation_triggered": changed}


@router.put("/language")
def update_language(body: LanguageIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if body.language not in SUPPORTED_LANGUAGES:
        raise HTTPException(400, "Unsupported language")
    user.language = body.language
    log_event(db, user.id, "language_changed", {"language": body.language})
    db.commit()
    return {"user": user_out(user)}


@router.post("/consent")
def set_consent(body: ConsentIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.add(ConsentRecord(user_id=user.id, consent_type=body.consent_type, granted=body.granted))
    log_event(db, user.id, "consent_updated", {"type": body.consent_type, "granted": body.granted})
    db.commit()
    return {"consent_type": body.consent_type, "granted": body.granted}


@router.get("/consents")
def get_consents(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (db.query(ConsentRecord).filter(ConsentRecord.user_id == user.id)
            .order_by(ConsentRecord.created_at.desc()).all())
    latest: dict[str, dict] = {}
    for r in rows:
        if r.consent_type not in latest:
            latest[r.consent_type] = {"consent_type": r.consent_type, "granted": r.granted,
                                      "since": r.created_at.isoformat()}
    return {"consents": list(latest.values()),
            "history": [{"consent_type": r.consent_type, "granted": r.granted,
                         "at": r.created_at.isoformat()} for r in rows]}
