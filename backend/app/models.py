import uuid
from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base


def uid() -> str:
    return uuid.uuid4().hex


def now() -> datetime:
    return datetime.utcnow()


class User(Base):
    __tablename__ = "users"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=uid)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(20), default="USER")  # USER | NGO_MENTOR | SUPER_ADMIN
    name: Mapped[str] = mapped_column(String(120))
    gender: Mapped[str] = mapped_column(String(20), default="")
    age: Mapped[int] = mapped_column(Integer, default=0)
    language: Mapped[str] = mapped_column(String(10), default="en")
    literacy_tier: Mapped[str] = mapped_column(String(20), default="unassessed")  # low|intermediate|advanced|expert
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class FinancialProfile(Base):
    __tablename__ = "financial_profiles"
    user_id: Mapped[str] = mapped_column(String(32), ForeignKey("users.id"), primary_key=True)
    profession: Mapped[str] = mapped_column(String(120), default="")
    income_bracket: Mapped[str] = mapped_column(String(40), default="")   # e.g. "<10k", "10k-30k", ...
    income_stability: Mapped[str] = mapped_column(String(20), default="")  # stable | seasonal | irregular
    goals: Mapped[list] = mapped_column(JSON, default=list)               # [{"goal": str, "horizon_years": int}]
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=now, onupdate=now)


class ConsentRecord(Base):
    __tablename__ = "consents"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=uid)
    user_id: Mapped[str] = mapped_column(String(32), ForeignKey("users.id"), index=True)
    consent_type: Mapped[str] = mapped_column(String(40))  # ngo_share
    granted: Mapped[bool] = mapped_column(Boolean)
    version: Mapped[str] = mapped_column(String(10), default="1.0")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class TierHistory(Base):
    __tablename__ = "tier_history"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=uid)
    user_id: Mapped[str] = mapped_column(String(32), ForeignKey("users.id"), index=True)
    tier: Mapped[str] = mapped_column(String(20))
    score: Mapped[float] = mapped_column(Float, default=0)
    reason: Mapped[str] = mapped_column(String(255), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class AssessmentSession(Base):
    __tablename__ = "assessment_sessions"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=uid)
    user_id: Mapped[str] = mapped_column(String(32), ForeignKey("users.id"), index=True)
    questions: Mapped[list] = mapped_column(JSON, default=list)
    answers: Mapped[list] = mapped_column(JSON, default=list)
    score: Mapped[float] = mapped_column(Float, default=0)
    tier: Mapped[str] = mapped_column(String(20), default="")
    completed: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class LearningPlan(Base):
    __tablename__ = "learning_plans"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=uid)
    user_id: Mapped[str] = mapped_column(String(32), ForeignKey("users.id"), index=True)
    modules: Mapped[list] = mapped_column(JSON, default=list)  # [{id,title,concepts,lessons:[lesson_id,...]}]
    status: Mapped[str] = mapped_column(String(20), default="active")  # active | superseded
    generated_reason: Mapped[str] = mapped_column(String(255), default="initial")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class QuizAttempt(Base):
    __tablename__ = "quiz_attempts"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=uid)
    user_id: Mapped[str] = mapped_column(String(32), ForeignKey("users.id"), index=True)
    lesson_id: Mapped[str] = mapped_column(String(64), index=True)
    answers: Mapped[list] = mapped_column(JSON, default=list)
    correct: Mapped[int] = mapped_column(Integer, default=0)
    total: Mapped[int] = mapped_column(Integer, default=0)
    points_delta: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class Wallet(Base):
    __tablename__ = "wallets"
    user_id: Mapped[str] = mapped_column(String(32), ForeignKey("users.id"), primary_key=True)
    coins: Mapped[int] = mapped_column(Integer, default=0)
    xp: Mapped[int] = mapped_column(Integer, default=0)


class WalletTransaction(Base):
    __tablename__ = "wallet_transactions"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=uid)
    user_id: Mapped[str] = mapped_column(String(32), ForeignKey("users.id"), index=True)
    coins_delta: Mapped[int] = mapped_column(Integer, default=0)
    xp_delta: Mapped[int] = mapped_column(Integer, default=0)
    reason: Mapped[str] = mapped_column(String(255), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class Event(Base):
    """Immutable behavioral event log: feeds the Behavior Agent and the
    Neo4j projector. Everything meaningful the user does lands here."""
    __tablename__ = "events"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=uid)
    user_id: Mapped[str] = mapped_column(String(32), ForeignKey("users.id"), index=True)
    event_type: Mapped[str] = mapped_column(String(60), index=True)
    payload: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class SuggestedPlan(Base):
    __tablename__ = "suggested_plans"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=uid)
    user_id: Mapped[str] = mapped_column(String(32), ForeignKey("users.id"), index=True)
    archetype: Mapped[str] = mapped_column(String(30))  # conservative | balanced | growth_oriented
    title: Mapped[str] = mapped_column(String(160))
    steps: Mapped[list] = mapped_column(JSON, default=list)
    monthly_target: Mapped[float] = mapped_column(Float, default=0)
    goal: Mapped[str] = mapped_column(String(255), default="")
    # suggested | following | dismissed | superseded
    status: Mapped[str] = mapped_column(String(20), default="suggested")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class PlanCheckin(Base):
    __tablename__ = "plan_checkins"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=uid)
    plan_id: Mapped[str] = mapped_column(String(32), ForeignKey("suggested_plans.id"), index=True)
    user_id: Mapped[str] = mapped_column(String(32), ForeignKey("users.id"), index=True)
    note: Mapped[str] = mapped_column(String(500), default="")
    amount_saved: Mapped[float] = mapped_column(Float, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class BankSimProgress(Base):
    __tablename__ = "bank_sim_progress"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=uid)
    user_id: Mapped[str] = mapped_column(String(32), ForeignKey("users.id"), index=True)
    scenario_id: Mapped[str] = mapped_column(String(60), index=True)
    current_step: Mapped[int] = mapped_column(Integer, default=0)
    failed_attempts: Mapped[int] = mapped_column(Integer, default=0)
    completed: Mapped[bool] = mapped_column(Boolean, default=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=now, onupdate=now)


class BankSession(Base):
    """A run through a detailed bank operations flow. Holds the activated stage
    plan (Scenario Manager rolls events once at start), a cursor, collected
    customer data, and the per-stage behavior signals."""
    __tablename__ = "bank_sessions"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=uid)
    user_id: Mapped[str] = mapped_column(String(32), ForeignKey("users.id"), index=True)
    flow: Mapped[str] = mapped_column(String(40), index=True)
    plan: Mapped[list] = mapped_column(JSON, default=list)       # ordered active stage ids
    cursor: Mapped[int] = mapped_column(Integer, default=0)
    data: Mapped[dict] = mapped_column(JSON, default=dict)       # collected customer inputs
    signals: Mapped[list] = mapped_column(JSON, default=list)    # [{stage, category, correct}]
    context: Mapped[dict] = mapped_column(JSON, default=dict)    # difficulty, mood
    status: Mapped[str] = mapped_column(String(20), default="active")  # active | completed
    coins_earned: Mapped[int] = mapped_column(Integer, default=0)
    xp_earned: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class BehaviorProfile(Base):
    """Rolling behavioral summary the Behavior agent maintains and the Learning
    agent (and NGO dossier) read. Per-category correct/wrong tallies plus notes."""
    __tablename__ = "behavior_profiles"
    user_id: Mapped[str] = mapped_column(String(32), ForeignKey("users.id"), primary_key=True)
    categories: Mapped[dict] = mapped_column(JSON, default=dict)  # {cat: {correct, wrong}}
    strengths: Mapped[list] = mapped_column(JSON, default=list)
    weaknesses: Mapped[list] = mapped_column(JSON, default=list)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=now, onupdate=now)


class FraudCheck(Base):
    __tablename__ = "fraud_checks"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=uid)
    user_id: Mapped[str] = mapped_column(String(32), ForeignKey("users.id"), index=True)
    content: Mapped[str] = mapped_column(Text)
    verdict: Mapped[str] = mapped_column(String(20))  # dangerous | suspicious | likely_safe
    signals: Mapped[list] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class FraudInboxMessage(Base):
    """In-app simulated inbox (honeypot stays INSIDE the app: never real SMS)."""
    __tablename__ = "fraud_inbox"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=uid)
    user_id: Mapped[str] = mapped_column(String(32), ForeignKey("users.id"), index=True)
    sender: Mapped[str] = mapped_column(String(60))
    body: Mapped[str] = mapped_column(Text)
    is_fraud: Mapped[bool] = mapped_column(Boolean)
    resolved: Mapped[bool] = mapped_column(Boolean, default=False)
    user_action: Mapped[str] = mapped_column(String(20), default="")  # clicked | reported | ignored
    outcome: Mapped[str] = mapped_column(String(255), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class StockHolding(Base):
    __tablename__ = "stock_holdings"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=uid)
    user_id: Mapped[str] = mapped_column(String(32), ForeignKey("users.id"), index=True)
    symbol: Mapped[str] = mapped_column(String(20), index=True)
    quantity: Mapped[int] = mapped_column(Integer, default=0)
    avg_price: Mapped[float] = mapped_column(Float, default=0)


class StockOrder(Base):
    __tablename__ = "stock_orders"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=uid)
    user_id: Mapped[str] = mapped_column(String(32), ForeignKey("users.id"), index=True)
    symbol: Mapped[str] = mapped_column(String(20))
    side: Mapped[str] = mapped_column(String(4))  # buy | sell
    quantity: Mapped[int] = mapped_column(Integer)
    price: Mapped[float] = mapped_column(Float)
    market_phase: Mapped[str] = mapped_column(String(20), default="normal")  # normal | crash | recovery
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class MarketState(Base):
    __tablename__ = "market_state"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    tick: Mapped[int] = mapped_column(Integer, default=0)
    phase: Mapped[str] = mapped_column(String(20), default="normal")
    phase_ticks_left: Mapped[int] = mapped_column(Integer, default=0)
    prices: Mapped[dict] = mapped_column(JSON, default=dict)  # symbol -> price
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=now, onupdate=now)


class ChatMessage(Base):
    __tablename__ = "chat_messages"
    # Every chat read is "this user's messages on this channel, by time".
    __table_args__ = (Index("ix_chat_user_channel_time", "user_id", "channel", "created_at"),)
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=uid)
    user_id: Mapped[str] = mapped_column(String(32), ForeignKey("users.id"), index=True)
    channel: Mapped[str] = mapped_column(String(10), index=True)  # ai | ngo
    sender_type: Mapped[str] = mapped_column(String(10))  # user | ai | mentor | system
    sender_id: Mapped[str] = mapped_column(String(32), default="")
    text: Mapped[str] = mapped_column(Text)
    # Hallucination guard: confidence of AI replies (0 for human/user messages).
    confidence: Mapped[float] = mapped_column(Float, default=0)
    confidence_level: Mapped[str] = mapped_column(String(10), default="")  # high|medium|low
    caveat: Mapped[str] = mapped_column(String(20), default="")  # verify|low_confidence|not_advice
    action: Mapped[str] = mapped_column(String(12), default="")  # ANSWER|ASK|LIMITS|HAND_OFF
    failure_category: Mapped[str] = mapped_column(String(40), default="")
    entities: Mapped[dict] = mapped_column(JSON, default=dict)
    # Full failure-handling decision (signals, options, validation, timings) for AI turns.
    analysis: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class NGOProfile(Base):
    __tablename__ = "ngo_profiles"
    mentor_id: Mapped[str] = mapped_column(String(32), ForeignKey("users.id"), primary_key=True)
    ngo_name: Mapped[str] = mapped_column(String(160))
    certification_id: Mapped[str] = mapped_column(String(80), unique=True)
    languages: Mapped[list] = mapped_column(JSON, default=list)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class MentorAssignment(Base):
    __tablename__ = "mentor_assignments"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=uid)
    user_id: Mapped[str] = mapped_column(String(32), ForeignKey("users.id"), index=True)
    mentor_id: Mapped[str] = mapped_column(String(32), ForeignKey("users.id"), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="open")  # open | active | resolved
    trigger_reason: Mapped[str] = mapped_column(String(255), default="")
    dossier: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class ConceptStruggle(Base):
    """Relational mirror of the Neo4j (:User)-[:STRUGGLED_WITH]->(:Concept)
    edge so escalation logic works even without Neo4j running."""
    __tablename__ = "concept_struggles"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=uid)
    user_id: Mapped[str] = mapped_column(String(32), ForeignKey("users.id"), index=True)
    concept: Mapped[str] = mapped_column(String(80), index=True)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    last_failed_at: Mapped[datetime] = mapped_column(DateTime, default=now)
