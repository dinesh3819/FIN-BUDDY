"""AI tutor chat: failure-aware NLU decision → (optional) LLM phrasing → validation.

The NLU engine decides *what* to do (ANSWER / ASK / LIMITS / HAND_OFF) and
produces a grounded knowledge-base reply. If a Gemini key is configured the
reply may be re-phrased for the user's language and literacy tier, but the
re-phrased text must pass response validation against the KB answer, otherwise
the grounded KB text is used. The LLM never decides the action and never sees
unmasked sensitive data.
"""
from __future__ import annotations

from ..nlu.engine import ANSWER, Decision
from ..nlu.registry import get_engine
from ..nlu.validation import validate
from .llm import complete, llm_available

USER_RESOLVED = {"user_selected", "confirmation", "slot_followup"}

LANGUAGE_NAMES = {"en": "English", "hi": "Hindi", "ta": "Tamil", "te": "Telugu", "bn": "Bengali", "mr": "Marathi"}

REPHRASE_SYSTEM = (
    "You are FinBuddy, a patient financial-literacy tutor. Rewrite the ANSWER below for a user whose "
    "literacy tier is '{tier}', in {language}. Use simple words. Use ONLY the facts in the ANSWER: do not "
    "add numbers, products, advice or promises that are not in it. Keep it under 120 words."
)


def confidence_level(decision: Decision) -> str:
    if decision.action != ANSWER:
        return "low"
    if decision.intent_source in USER_RESOLVED:
        return "high"  # the user picked, confirmed or supplied it explicitly
    c = decision.confidence
    return "high" if c >= 0.85 else "medium" if c >= 0.70 else "low"


def caveat_for(decision: Decision) -> str | None:
    if decision.failure_category == "UNSUPPORTED_ADVICE":
        return "not_advice"
    if decision.action != ANSWER:
        return "low_confidence"
    return "verify" if confidence_level(decision) == "medium" else None


def _rephrase(decision: Decision, language: str, tier: str) -> None:
    """Optional LLM pass for ANSWER replies; keeps the KB text if validation fails."""
    if decision.action != ANSWER or not llm_available():
        return
    if language == "en" and tier in ("advanced", "expert"):
        return  # the KB wording is already appropriate
    system = REPHRASE_SYSTEM.format(tier=tier or "low", language=LANGUAGE_NAMES.get(language, "English"))
    candidate = complete(system, f"QUESTION: {decision.masked_text}\nANSWER: {decision.reply}", max_tokens=400)
    if not candidate:
        return
    # Grounding is only meaningful in the same language; for other languages the
    # safety checks still run (sensitive data, unsafe claims, length).
    reference = decision.reply if language == "en" else None
    result = validate(candidate, reference)
    decision.validation["llm"] = {"used": result.valid, **result.as_dict()}
    if result.valid:
        decision.reply = candidate.strip()


def chat_reply(message: str, language: str, tier: str, history: list[dict],
               intent_hint: str | None = None) -> Decision:
    decision = get_engine().analyze(message, history=history, intent_hint=intent_hint)
    _rephrase(decision, language, tier)
    return decision
