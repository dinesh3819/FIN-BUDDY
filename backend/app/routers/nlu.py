"""Stateless NLU endpoints: inspect the failure-handling pipeline directly.

Used by the "Failure Analyzer" page, the evaluation harness (throughput test)
and anyone integrating the engine. No data is stored. Text is length-capped
and the history window is bounded, so a request's cost is bounded too.
"""
from typing import Literal, Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, field_validator

from ..nlu import knowledge as kb
from ..nlu.registry import get_engine, model_info

router = APIRouter(prefix="/api/nlu", tags=["nlu"])


class TurnMemory(BaseModel):
    """The context an assistant turn carries forward (Decision.memory()). Typed so a
    client cannot inject arbitrary state into the engine."""
    action: Optional[Literal["ANSWER", "ASK", "LIMITS", "HAND_OFF"]] = None
    intent: Optional[str] = Field(None, max_length=64)
    topic: Optional[str] = Field(None, max_length=32)
    product: Optional[str] = Field(None, max_length=40)
    pending_confirmation: Optional[str] = Field(None, max_length=64)
    awaiting_slots: Optional[Literal["emi_calculation", "fixed_deposit"]] = None
    slot_values: dict[Literal["amount", "rate", "tenure"], float] = Field(default_factory=dict)
    counts_as_failure: bool = False
    failure_category: Optional[str] = Field(None, max_length=40)

    @field_validator("intent")
    @classmethod
    def _known_intent(cls, v):
        if v is not None and v not in kb.KB:
            raise ValueError("unknown intent")
        return v

    @field_validator("pending_confirmation")
    @classmethod
    def _risky_only(cls, v):
        if v is not None and not (v in kb.KB and kb.KB[v].risky):
            raise ValueError("only risky intents can await confirmation")
        return v


class Turn(BaseModel):
    role: Literal["user", "assistant"]
    text: str = Field("", max_length=2000)
    analysis: TurnMemory = Field(default_factory=TurnMemory)


class AnalyzeIn(BaseModel):
    text: str = Field(..., max_length=1000)
    history: list[Turn] = Field(default_factory=list, max_length=20)
    intent_hint: Optional[str] = Field(None, max_length=64)
    # full = proposed system; no_context = ablation; baseline = confidence-only (report §7.2)
    mode: Literal["full", "no_context", "baseline"] = "full"


@router.post("/analyze")
def analyze(body: AnalyzeIn):
    if body.intent_hint is not None and body.intent_hint not in kb.KB:
        raise HTTPException(422, "Unknown intent_hint")
    engine = get_engine()
    if body.mode == "baseline":
        d = engine.confidence_only(body.text)
    else:
        d = engine.analyze(body.text, [t.model_dump(exclude_none=True) for t in body.history], body.intent_hint,
                           use_context=body.mode == "full")
    out = d.as_dict()
    out["memory"] = d.memory()
    return out


@router.get("/info")
def info():
    data = model_info()
    ev = data.get("evaluation")
    if ev:  # drop per-case rows; keep summaries for the dashboard
        for mode in ev.get("failure_handling", {}).values():
            mode.pop("cases", None)
    return data


@router.get("/intents")
def intents():
    labels = set(get_engine().clf.labels)
    return {"intents": [{"intent": k, "label": v.label, "topic": v.topic, "risky": v.risky, "urgent": v.urgent}
                        for k, v in sorted(kb.KB.items()) if k in labels]}
