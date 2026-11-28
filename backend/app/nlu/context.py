"""Conversation-context analysis (report §4.2, REQ-F06).

The engine is stateless; the caller passes the recent turns. Each assistant
turn carries the analysis it produced (intent, topic, product, pending
confirmation, slots it asked for), so context is reconstructed from history
rather than held in server memory, which keeps the API horizontally scalable.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

# Messages that only make sense with a referent from earlier in the chat.
_FOLLOW_UP_RE = re.compile(
    r"^\s*(?:and|but|so|also|ok|okay)?\s*(?:what|how)\s+about\b"          # "what about the interest?"
    r"|^\s*(?:and|also)\s+(?:the|its|it's|for)\b"                          # "and the fees?"
    r"|^\s*(?:same|that|this|it|those|these)\b.{0,25}$"                    # "that one", "it too?"
    r"|\b(?:for|on|of|with|about|in)\s+(?:it|that|this|them|those)\s*\??\s*$",  # "interest on it?"
    re.I,
)
# "Is it ...?" / "Does that ...?" are only follow-ups when short; "Is it safe to keep money
# in a fixed deposit?" is self-contained.
_SHORT_PRONOUN_RE = re.compile(r"^\s*(?:is|does|can|will|how long does|how much is)\s+(?:it|that|this)\b", re.I)
_AFFIRM_RE = re.compile(r"^\s*(?:yes|yeah|yep|yup|y|sure|ok(?:ay)?|confirm(?:ed)?|go ahead|proceed|do it|please do|"
                        r"haan|ha|correct|right)\b[\s.,!]*(?:please|confirm|go ahead|do it|continue)?[\s.,!]*$", re.I)
_DENY_RE = re.compile(r"^\s*(?:no|nope|nah|n|cancel|stop|don'?t|do not|never ?mind|nahi|wait)\b", re.I)

TOPIC_PHRASE = {
    "loan": "loan", "savings": "savings account", "fd": "fixed deposit", "card": "card",
    "transfer": "bank transfer", "cash": "atm cash withdrawal", "top_up": "top up",
    "exchange": "currency exchange", "account": "bank account", "identity": "identity verification",
    "credit": "credit score", "insurance": "insurance", "investment": "investment", "budget": "budget",
    "fraud": "fraud",
}
PRODUCT_PHRASE = {
    "home_loan": "home loan", "personal_loan": "personal loan", "car_loan": "car loan",
    "two_wheeler_loan": "two wheeler loan", "education_loan": "education loan", "gold_loan": "gold loan",
    "business_loan": "business loan", "mudra_loan": "mudra loan", "agri_loan": "crop loan",
    "savings_account": "savings account", "fixed_deposit": "fixed deposit", "recurring_deposit": "recurring deposit",
    "debit_card": "debit card", "credit_card": "credit card", "virtual_card": "virtual card",
}


@dataclass
class ContextState:
    last_intent: str | None = None
    last_topic: str | None = None
    last_product: str | None = None
    pending_confirmation: str | None = None     # risky intent awaiting yes/no
    awaiting_slots: str | None = None           # intent whose slots we asked for
    known_entities: dict = field(default_factory=dict)
    consecutive_failures: int = 0
    previous_user_texts: list[str] = field(default_factory=list)

    @property
    def has_topic(self) -> bool:
        return bool(self.last_topic and self.last_topic != "meta") or bool(self.last_product)

    def as_dict(self) -> dict:
        return {k: v for k, v in self.__dict__.items() if v not in (None, [], {}, 0)}


def build_state(history: list[dict] | None) -> ContextState:
    """history: oldest→newest list of {"role": "user"|"assistant", "text": str,
    "analysis": {...}} (analysis only on assistant turns)."""
    state = ContextState()
    for turn in history or []:
        if turn.get("role") == "user":
            state.previous_user_texts.append(turn.get("text", ""))
            continue
        a = turn.get("analysis") or {}
        if a.get("intent") and a.get("topic") != "meta":
            state.last_intent = a["intent"]
            state.last_topic = a.get("topic") or state.last_topic
        if a.get("product"):
            state.last_product = a["product"]
        state.pending_confirmation = a.get("pending_confirmation")
        state.awaiting_slots = a.get("awaiting_slots")
        if a.get("awaiting_slots"):
            state.known_entities = a.get("slot_values") or {}
        if a.get("counts_as_failure"):
            state.consecutive_failures += 1
        elif a.get("action"):
            state.consecutive_failures = 0
    state.previous_user_texts = state.previous_user_texts[-3:]
    return state


def is_follow_up(text: str) -> bool:
    if _FOLLOW_UP_RE.search(text):
        return True
    return bool(_SHORT_PRONOUN_RE.search(text)) and len(text.split()) <= 6


def resolve(text: str, state: ContextState) -> str | None:
    """Rewrite an elliptical follow-up using the active product/topic, e.g.
    'what about the interest?' after a home-loan turn → '... interest for home loan'."""
    phrase = PRODUCT_PHRASE.get(state.last_product or "") or TOPIC_PHRASE.get(state.last_topic or "")
    if not phrase:
        return None
    base = re.sub(r"\b(it|that|this|them|those|these)\b", phrase, text, flags=re.I)
    if phrase.lower() not in base.lower():
        base = f"{base.rstrip(' ?.!')} for {phrase}"
    return base


def is_affirmation(text: str) -> bool:
    return bool(_AFFIRM_RE.match(text))


def is_denial(text: str) -> bool:
    return bool(_DENY_RE.match(text))
