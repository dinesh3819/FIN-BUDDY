"""Cross-cutting services: event log, wallet, behavior/escalation, Neo4j projector."""
import logging
from datetime import datetime
from typing import Optional

from sqlalchemy.orm import Session

from .config import settings
from .models import (
    BehaviorProfile,
    ConceptStruggle,
    ConsentRecord,
    Event,
    MentorAssignment,
    QuizAttempt,
    User,
    Wallet,
    WalletTransaction,
)

ESCALATION_THRESHOLD = 3

log = logging.getLogger("finbuddy.services")

# ------------------------------------------------------------------ Neo4j (optional)
_neo4j_driver = None
if settings.neo4j_uri:
    try:
        from neo4j import GraphDatabase
        _neo4j_driver = GraphDatabase.driver(
            settings.neo4j_uri, auth=(settings.neo4j_user, settings.neo4j_password))
        log.info("Neo4j driver initialised for %s", settings.neo4j_uri)
    except Exception as e:  # never let an optional service block startup
        log.warning("Neo4j init failed, continuing without graph projection: %s", e)
        _neo4j_driver = None


def project_to_graph(query: str, **params):
    """Best-effort projection into Neo4j. The relational store is the source
    of truth; the graph enriches agent reasoning when available."""
    if _neo4j_driver is None:
        return
    try:
        with _neo4j_driver.session() as s:
            s.run(query, **params)
    except Exception:
        pass


# ------------------------------------------------------------------ Redis (optional)
_redis_client = None
if settings.redis_url:
    try:
        import redis
        _redis_client = redis.from_url(settings.redis_url, decode_responses=True,
                                       socket_connect_timeout=3)
        _redis_client.ping()
        log.info("Redis connected")
    except Exception as e:
        log.warning("Redis init failed, continuing without cache: %s", e)
        _redis_client = None


def redis_ok() -> bool:
    if _redis_client is None:
        return False
    try:
        return bool(_redis_client.ping())
    except Exception:
        return False


def neo4j_ok() -> bool:
    if _neo4j_driver is None:
        return False
    try:
        _neo4j_driver.verify_connectivity()
        return True
    except Exception:
        return False


# ------------------------------------------------------------------ events
def log_event(db: Session, user_id: str, event_type: str, payload: Optional[dict] = None):
    db.add(Event(user_id=user_id, event_type=event_type, payload=payload or {}))
    project_to_graph(
        "MERGE (u:User {id:$uid}) "
        "CREATE (e:Event {type:$etype, at:datetime()}) "
        "CREATE (u)-[:DID]->(e)",
        uid=user_id, etype=event_type,
    )


# ------------------------------------------------------------------ wallet
def ensure_wallet(db: Session, user_id: str) -> Wallet:
    w = db.get(Wallet, user_id)
    if w is None:
        w = Wallet(user_id=user_id, coins=0, xp=0)
        db.add(w)
        db.flush()
    return w


def adjust_wallet(db: Session, user_id: str, coins: int = 0, xp: int = 0, reason: str = "") -> Wallet:
    w = ensure_wallet(db, user_id)
    w.coins = max(0, w.coins + coins)
    w.xp = max(0, w.xp + xp)
    db.add(WalletTransaction(user_id=user_id, coins_delta=coins, xp_delta=xp, reason=reason))
    return w


def initial_coin_allocation(income_bracket: str, income_stability: str) -> int:
    """Lower financial background -> smaller, budgeting-focused sim wallet."""
    base = {"<10k": 5000, "10k-30k": 10000, "30k-60k": 20000, "60k-100k": 35000,
            ">100k": 50000}.get(income_bracket, 10000)
    if income_stability in ("irregular", "seasonal"):
        base = int(base * 0.8)
    return base


# ------------------------------------------------------------------ behavior / escalation
def has_ngo_consent(db: Session, user_id: str) -> bool:
    rec = (db.query(ConsentRecord)
           .filter(ConsentRecord.user_id == user_id, ConsentRecord.consent_type == "ngo_share")
           .order_by(ConsentRecord.created_at.desc())
           .first())
    return bool(rec and rec.granted)


def record_struggle(db: Session, user_id: str, concept: str) -> ConceptStruggle:
    row = (db.query(ConceptStruggle)
           .filter(ConceptStruggle.user_id == user_id, ConceptStruggle.concept == concept)
           .first())
    if row is None:
        row = ConceptStruggle(user_id=user_id, concept=concept, attempts=0)
        db.add(row)
    row.attempts += 1
    row.last_failed_at = datetime.utcnow()
    project_to_graph(
        "MERGE (u:User {id:$uid}) MERGE (c:Concept {name:$concept}) "
        "MERGE (u)-[r:STRUGGLED_WITH]->(c) "
        "ON CREATE SET r.attempts = 1 ON MATCH SET r.attempts = r.attempts + 1",
        uid=user_id, concept=concept,
    )
    return row


def clear_struggle(db: Session, user_id: str, concept: str):
    (db.query(ConceptStruggle)
     .filter(ConceptStruggle.user_id == user_id, ConceptStruggle.concept == concept)
     .delete())


def update_behavior(db: Session, user_id: str, category: str, correct: bool) -> BehaviorProfile:
    """The Behavior agent's memory: rolling per-category correct/wrong tallies.
    Recomputes strengths (mostly right) and weaknesses (repeatedly wrong) so the
    Learning agent and the NGO dossier can read where the user thrives or struggles."""
    prof = db.get(BehaviorProfile, user_id)
    if prof is None:
        prof = BehaviorProfile(user_id=user_id, categories={}, strengths=[], weaknesses=[])
        db.add(prof)
        db.flush()
    cats = dict(prof.categories)
    entry = cats.get(category, {"correct": 0, "wrong": 0})
    entry["correct" if correct else "wrong"] += 1
    cats[category] = entry
    prof.categories = cats
    prof.strengths = [c for c, v in cats.items()
                      if v["correct"] >= 2 and v["correct"] > v["wrong"] * 2]
    prof.weaknesses = [c for c, v in cats.items() if v["wrong"] >= 2 and v["wrong"] >= v["correct"]]
    return prof


def behavior_summary(db: Session, user_id: str) -> dict:
    prof = db.get(BehaviorProfile, user_id)
    if prof is None:
        return {"categories": {}, "strengths": [], "weaknesses": []}
    return {"categories": prof.categories, "strengths": prof.strengths,
            "weaknesses": prof.weaknesses}


def build_dossier(db: Session, user: User) -> dict:
    struggles = (db.query(ConceptStruggle)
                 .filter(ConceptStruggle.user_id == user.id, ConceptStruggle.attempts >= 2)
                 .order_by(ConceptStruggle.attempts.desc()).all())
    recent_events = (db.query(Event).filter(Event.user_id == user.id)
                     .order_by(Event.created_at.desc()).limit(10).all())
    recent_quizzes = (db.query(QuizAttempt).filter(QuizAttempt.user_id == user.id)
                      .order_by(QuizAttempt.created_at.desc()).limit(5).all())
    return {
        "user": {"name": user.name, "language": user.language, "tier": user.literacy_tier},
        "struggles": [{"concept": s.concept, "attempts": s.attempts} for s in struggles],
        "behavior": behavior_summary(db, user.id),
        "recent_events": [{"type": e.event_type, "payload": e.payload} for e in recent_events],
        "recent_quizzes": [{"lesson": q.lesson_id, "score": f"{q.correct}/{q.total}"} for q in recent_quizzes],
    }


def check_escalation(db: Session, user: User, concept: str) -> Optional[MentorAssignment]:
    """Repeat-failure loop detector. >= threshold attempts on one concept:
    with consent -> open an NGO case; without -> the AI tutor fallback handles it."""
    row = (db.query(ConceptStruggle)
           .filter(ConceptStruggle.user_id == user.id, ConceptStruggle.concept == concept)
           .first())
    if row is None or row.attempts < ESCALATION_THRESHOLD:
        return None
    if not has_ngo_consent(db, user.id):
        log_event(db, user.id, "ai_tutor_fallback", {"concept": concept, "attempts": row.attempts})
        return None
    return open_mentor_case(db, user, f"Repeated difficulty with '{concept}' ({row.attempts} attempts)",
                            {"concept": concept, "attempts": row.attempts})


def open_mentor_case(db: Session, user: User, reason: str, details: Optional[dict] = None,
                     extra_dossier: Optional[dict] = None) -> Optional[MentorAssignment]:
    """Open (or reuse) a mentor case. Requires the user's NGO-sharing consent; without it
    nothing is shared and None is returned."""
    if not has_ngo_consent(db, user.id):
        return None
    existing = (db.query(MentorAssignment)
                .filter(MentorAssignment.user_id == user.id,
                        MentorAssignment.status.in_(["open", "active"]))
                .first())
    if existing:
        return existing
    dossier = build_dossier(db, user)
    if extra_dossier:
        dossier.update(extra_dossier)
    assignment = MentorAssignment(user_id=user.id, trigger_reason=reason[:255], dossier=dossier)
    db.add(assignment)
    log_event(db, user.id, "ngo_escalation_opened", {"reason": reason, **(details or {})})
    return assignment
