from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..agents.graphs import generate_plan_suggestions
from ..content import PLANNER_DISCLAIMER
from ..database import get_db
from ..models import FinancialProfile, PlanCheckin, SuggestedPlan, User
from ..schemas import Note
from ..security import get_current_user
from ..services import adjust_wallet, log_event

router = APIRouter(prefix="/api/planner", tags=["planner"])


class CheckinIn(BaseModel):
    note: Note = ""
    amount_saved: float = Field(0, ge=0, le=10_000_000)


def _plan_out(p: SuggestedPlan) -> dict:
    return {"id": p.id, "archetype": p.archetype, "title": p.title, "steps": p.steps,
            "monthly_target": p.monthly_target, "goal": p.goal, "status": p.status}


@router.get("/suggestions")
def suggestions(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """2-3 OPTIONAL educational plan archetypes. Regenerated automatically
    whenever the financial profile changes (old suggestions are superseded)."""
    fp = db.get(FinancialProfile, user.id)
    if fp is None or not fp.income_bracket:
        raise HTTPException(400, "Complete your financial profile first")
    current = (db.query(SuggestedPlan)
               .filter(SuggestedPlan.user_id == user.id,
                       SuggestedPlan.status.in_(["suggested", "following"]))
               .all())
    if not any(p.status == "suggested" for p in current):
        gen = generate_plan_suggestions(fp.goals, fp.income_bracket, fp.income_stability)
        following_archetypes = {p.archetype for p in current if p.status == "following"}
        for plan in gen["plans"]:
            if plan["archetype"] in following_archetypes:
                continue
            row = SuggestedPlan(user_id=user.id, archetype=plan["archetype"], title=plan["title"],
                                steps=plan["steps"], monthly_target=plan["monthly_target"],
                                goal=plan["goal"])
            db.add(row)
            current.append(row)
        log_event(db, user.id, "plans_suggested", {"count": len(gen["plans"])})
        db.commit()
    return {"plans": [_plan_out(p) for p in current], "disclaimer": PLANNER_DISCLAIMER,
            "optional_notice": "Following a plan is entirely optional. You may follow one, adapt it, or none at all."}


@router.post("/plans/{plan_id}/follow")
def follow(plan_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    plan = db.get(SuggestedPlan, plan_id)
    if plan is None or plan.user_id != user.id:
        raise HTTPException(404, "Plan not found")
    (db.query(SuggestedPlan)
     .filter(SuggestedPlan.user_id == user.id, SuggestedPlan.status == "following")
     .update({"status": "suggested"}))
    plan.status = "following"
    log_event(db, user.id, "plan_followed", {"plan_id": plan_id, "archetype": plan.archetype})
    db.commit()
    return {"plan": _plan_out(plan)}


@router.post("/plans/{plan_id}/dismiss")
def dismiss(plan_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    plan = db.get(SuggestedPlan, plan_id)
    if plan is None or plan.user_id != user.id:
        raise HTTPException(404, "Plan not found")
    plan.status = "dismissed"
    db.commit()
    return {"plan": _plan_out(plan)}


@router.post("/plans/{plan_id}/checkin")
def checkin(plan_id: str, body: CheckinIn,
            user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    plan = db.get(SuggestedPlan, plan_id)
    if plan is None or plan.user_id != user.id:
        raise HTTPException(404, "Plan not found")
    db.add(PlanCheckin(plan_id=plan_id, user_id=user.id, note=body.note,
                       amount_saved=body.amount_saved))
    adjust_wallet(db, user.id, xp=5, reason="Plan check-in")
    log_event(db, user.id, "plan_checkin", {"plan_id": plan_id, "amount_saved": body.amount_saved})
    db.commit()
    return {"ok": True, "xp_awarded": 5}


@router.get("/progress")
def progress(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Calendar-style progress: check-ins grouped by date + totals."""
    rows = (db.query(PlanCheckin).filter(PlanCheckin.user_id == user.id)
            .order_by(PlanCheckin.created_at.asc()).all())
    following = (db.query(SuggestedPlan)
                 .filter(SuggestedPlan.user_id == user.id, SuggestedPlan.status == "following")
                 .first())
    calendar: dict[str, dict] = {}
    total_saved = 0.0
    for r in rows:
        day = r.created_at.date().isoformat()
        entry = calendar.setdefault(day, {"date": day, "checkins": 0, "amount_saved": 0.0})
        entry["checkins"] += 1
        entry["amount_saved"] += r.amount_saved
        total_saved += r.amount_saved
    months_to_goal = None
    if following and following.monthly_target:
        months_to_goal = round(max(0.0, (following.monthly_target * 12) - total_saved)
                               / following.monthly_target, 1)
    return {"following_plan": _plan_out(following) if following else None,
            "total_saved": total_saved, "calendar": sorted(calendar.values(), key=lambda x: x["date"]),
            "est_months_remaining_for_year_target": months_to_goal}


@router.get("/updates")
def updates(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Relevance-filtered educational feed (curated seed; a live news agent
    can replace this source later without changing the endpoint)."""
    fp = db.get(FinancialProfile, user.id)
    prof = (fp.profession or "").lower() if fp else ""
    feed = [
        {"title": "PM Jan Dhan Yojana: zero-balance accounts", "tag": "scheme",
         "body": "Basic savings accounts with no minimum balance, RuPay card included. Ask at any bank branch.",
         "audience": ["low_income", "unbanked", "general"]},
        {"title": "Sukanya Samriddhi Yojana for daughters", "tag": "scheme",
         "body": "Government small-savings scheme with attractive interest for a girl child's future.",
         "audience": ["general"]},
        {"title": "PM Kisan Samman Nidhi installment dates", "tag": "scheme",
         "body": "Income support for farmer families: check beneficiary status on the official pmkisan.gov.in portal.",
         "audience": ["farmer"]},
        {"title": "Atal Pension Yojana: retirement for informal workers", "tag": "scheme",
         "body": "Guaranteed pension scheme aimed at unorganised-sector workers aged 18-40.",
         "audience": ["irregular", "seasonal", "general"]},
        {"title": "What rising repo rates mean for your EMI", "tag": "economy",
         "body": "When RBI raises rates, loan EMIs often rise too. Fixed-rate loans stay unchanged.",
         "audience": ["salaried", "business", "general"]},
        {"title": "Beware: 'instant loan app' harassment scams", "tag": "alert",
         "body": "RBI warns against unregistered lending apps. Borrow only from RBI-regulated entities.",
         "audience": ["general"]},
    ]
    def relevant(item):
        aud = item["audience"]
        if "general" in aud:
            return True
        if "farmer" in aud and "farm" in prof:
            return True
        stability = fp.income_stability if fp else ""
        return stability in aud
    return {"updates": [i for i in feed if relevant(i)]}
