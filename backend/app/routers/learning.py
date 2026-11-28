from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..agents.graphs import generate_learning_plan
from ..content import LESSONS
from ..database import get_db
from ..models import ConceptStruggle, FinancialProfile, LearningPlan, QuizAttempt, User
from ..schemas import Choice
from ..security import get_current_user
from ..services import adjust_wallet, check_escalation, clear_struggle, log_event, record_struggle

router = APIRouter(prefix="/api/learning", tags=["learning"])


class QuizIn(BaseModel):
    answers: list[Choice] = Field(max_length=20)


def _struggles(db: Session, user_id: str) -> list:
    rows = db.query(ConceptStruggle).filter(ConceptStruggle.user_id == user_id).all()
    return [{"concept": r.concept, "attempts": r.attempts} for r in rows]


def _completed_lessons(db: Session, user_id: str) -> set:
    rows = (db.query(QuizAttempt)
            .filter(QuizAttempt.user_id == user_id, QuizAttempt.correct == QuizAttempt.total)
            .all())
    return {r.lesson_id for r in rows}


def _plan_out(plan: LearningPlan, done: set) -> dict:
    modules = []
    for i, m in enumerate(plan.modules, start=1):
        lessons = [{"id": lid, "title": LESSONS[lid]["title"], "concept": LESSONS[lid]["concept"],
                    "completed": lid in done} for lid in m["lessons"] if lid in LESSONS]
        modules.append({"id": m["id"], "title": m["title"], "chapter": f"Chapter {i}",
                        "lessons": lessons})
    total = sum(len(m["lessons"]) for m in modules) or 1
    done_count = sum(1 for m in modules for lesson in m["lessons"] if lesson["completed"])
    return {"plan_id": plan.id, "modules": modules, "generated_reason": plan.generated_reason,
            "progress_pct": round(100 * done_count / total)}


@router.get("/plan")
def get_plan(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if user.literacy_tier == "unassessed":
        raise HTTPException(400, "Complete the assessment first (POST /api/assessment/start)")
    plan = (db.query(LearningPlan)
            .filter(LearningPlan.user_id == user.id, LearningPlan.status == "active")
            .order_by(LearningPlan.created_at.desc()).first())
    if plan is None:
        fp = db.get(FinancialProfile, user.id)
        gen = generate_learning_plan(user.literacy_tier, user.language,
                                     fp.goals if fp else [], _struggles(db, user.id))
        plan = LearningPlan(user_id=user.id, modules=gen["modules"], generated_reason=gen["reason"])
        db.add(plan)
        log_event(db, user.id, "learning_plan_generated", {"reason": gen["reason"]})
        db.commit()
    return _plan_out(plan, _completed_lessons(db, user.id))


@router.post("/plan/regenerate")
def regenerate_plan(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Called after profile changes or repeated struggles: re-adapts the plan."""
    if user.literacy_tier == "unassessed":
        raise HTTPException(400, "Complete the assessment first")
    (db.query(LearningPlan)
     .filter(LearningPlan.user_id == user.id, LearningPlan.status == "active")
     .update({"status": "superseded"}))
    fp = db.get(FinancialProfile, user.id)
    gen = generate_learning_plan(user.literacy_tier, user.language,
                                 fp.goals if fp else [], _struggles(db, user.id))
    plan = LearningPlan(user_id=user.id, modules=gen["modules"], generated_reason=gen["reason"])
    db.add(plan)
    log_event(db, user.id, "learning_plan_regenerated", {"reason": gen["reason"]})
    db.commit()
    return _plan_out(plan, _completed_lessons(db, user.id))


@router.get("/lesson/{lesson_id}")
def get_lesson(lesson_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    lesson = LESSONS.get(lesson_id)
    if lesson is None:
        raise HTTPException(404, "Lesson not found")
    log_event(db, user.id, "lesson_opened", {"lesson_id": lesson_id})
    db.commit()
    quiz = [{"q": q["q"], "options": q["options"]} for q in lesson["quiz"]]
    return {"id": lesson["id"], "title": lesson["title"], "concept": lesson["concept"],
            "story": lesson.get("story", ""),  # narrative hook. Meena's journey
            "body": lesson["body"], "quiz": quiz,
            "audio_available": True,  # frontend uses browser SpeechSynthesis for TTS
            "video_available": False}  # deferred: async cached AI-video generation


@router.post("/lesson/{lesson_id}/quiz")
def submit_quiz(lesson_id: str, body: QuizIn,
                user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    lesson = LESSONS.get(lesson_id)
    if lesson is None:
        raise HTTPException(404, "Lesson not found")
    if len(body.answers) != len(lesson["quiz"]):
        raise HTTPException(400, f"Expected {len(lesson['quiz'])} answers")

    correct = sum(1 for q, a in zip(lesson["quiz"], body.answers, strict=False) if a == q["correct"])
    total = len(lesson["quiz"])
    passed = correct == total
    points = correct * 10 - (total - correct) * 5

    db.add(QuizAttempt(user_id=user.id, lesson_id=lesson_id, answers=body.answers,
                       correct=correct, total=total, points_delta=points))
    adjust_wallet(db, user.id, coins=max(points, 0), xp=points,
                  reason=f"Quiz {lesson['title']}: {correct}/{total}")

    escalated = False
    if passed:
        clear_struggle(db, user.id, lesson["concept"])
    else:
        record_struggle(db, user.id, lesson["concept"])
        assignment = check_escalation(db, user, lesson["concept"])
        escalated = assignment is not None
    log_event(db, user.id, "quiz_submitted",
              {"lesson_id": lesson_id, "correct": correct, "total": total})
    db.commit()

    review = None if passed else [
        {"q": q["q"], "correct_answer": q["options"][q["correct"]]}
        for q, a in zip(lesson["quiz"], body.answers, strict=False) if a != q["correct"]
    ]
    return {"correct": correct, "total": total, "passed": passed, "points_delta": points,
            "escalated_to_mentor": escalated, "review": review}
