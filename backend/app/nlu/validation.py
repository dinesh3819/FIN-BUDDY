"""Response validation (report objective O4, Table 7 "Response validation criteria").

Every reply is checked *before* it reaches the user. Knowledge-base answers pass
trivially; the checks matter when an LLM rephrases an answer (optional Gemini
path), which is where hallucination can creep in. A reply that fails any check
is replaced by the grounded KB answer or a safe fallback.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from .text import tokens

_SENSITIVE_RE = re.compile(r"\b(?:\d[ -]?){12,18}\d\b|\b\d{9,18}\b|\b(?:otp|pin|cvv)\b\s*(?:is|:)?\s*\d{3,8}\b", re.I)
_UNSAFE_RE = re.compile(
    r"\b(guaranteed?|assured|risk[- ]free|sure[- ]shot|double your money|can'?t lose|100% safe returns?)\b"
    r"|\byou should (?:buy|sell|invest in)\b|\bshare (?:your|the) (?:otp|pin|cvv|password)\b",
    re.I,
)
_STOP = {"the", "and", "for", "you", "your", "with", "are", "can", "this", "that", "from", "have", "will",
         "not", "but", "any", "all", "its", "our", "use", "may", "per", "into", "also", "than"}
MIN_GROUNDING = 0.25
MAX_CHARS = 1800


@dataclass
class ValidationResult:
    valid: bool
    checks: dict[str, bool] = field(default_factory=dict)
    grounding: float = 1.0
    reason: str = ""

    def as_dict(self) -> dict:
        return {"valid": self.valid, "checks": self.checks, "grounding": round(self.grounding, 3),
                "reason": self.reason}


def _content_words(text: str) -> set[str]:
    return {t for t in tokens(text) if len(t) > 2 and t not in _STOP}


def grounding_score(reply: str, reference: str) -> float:
    """Share of the reply's content words supported by the reference answer."""
    r = _content_words(reply)
    if not r:
        return 0.0
    return len(r & _content_words(reference)) / len(r)


_CAUTION_RE = re.compile(r"\b(avoid|never|not|no|don'?t|beware|promis\w*|red flag|anyone who|claims?)\b[^.]{0,40}$",
                         re.I)


def has_unsafe_claim(text: str) -> bool:
    """True if the text makes a guarantee/advice claim. Cautionary mentions
    ("avoid anything promising guaranteed returns") are not claims."""
    return any(not _CAUTION_RE.search(text[max(0, m.start() - 60):m.start()]) for m in _UNSAFE_RE.finditer(text))


def validate(reply: str, reference: str | None = None) -> ValidationResult:
    text = (reply or "").strip()
    checks = {
        "non_empty": bool(text),
        "length_ok": len(text) <= MAX_CHARS,
        "no_sensitive_data": not _SENSITIVE_RE.search(text),
        "no_unsafe_claims": not has_unsafe_claim(text),
    }
    grounding = 1.0
    if reference is not None and text:
        grounding = grounding_score(text, reference)
        checks["grounded"] = grounding >= MIN_GROUNDING
    failed = [k for k, ok in checks.items() if not ok]
    return ValidationResult(valid=not failed, checks=checks, grounding=grounding,
                            reason=("failed: " + ", ".join(failed)) if failed else "all checks passed")
