"""Text preprocessing shared by every NLU component.

The first thing that happens to any user message is sensitive-number masking
(report §5.3 step 1): card/account numbers, OTPs, PINs, CVVs, Aadhaar/PAN, phone
numbers and e-mail addresses are replaced with placeholders *before* the text is
classified, logged or stored, so private data never reaches the model or the DB.
"""
from __future__ import annotations

import re
import unicodedata

# Order matters: the most specific patterns run first.
_MASKS: list[tuple[re.Pattern, str, str]] = [
    # credential keyword followed by digits: "otp 123456", "pin: 1234", "cvv=123"
    (re.compile(r"\b(otp|pin|cvv|mpin|upi pin|password)\b(\s*(?:is|:|=|-)?\s*)\d{3,8}\b", re.I),
     r"\1\2[SECRET]", "SECRET"),
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"), "[EMAIL]", "EMAIL"),
    # 13-19 digit card numbers, optionally grouped by spaces/dashes
    (re.compile(r"\b(?:\d[ -]?){12,18}\d\b"), "[CARD_NUMBER]", "CARD_NUMBER"),
    # Aadhaar: 4-4-4 digits
    (re.compile(r"\b\d{4}[ -]\d{4}[ -]\d{4}\b"), "[ID_NUMBER]", "ID_NUMBER"),
    # PAN: AAAAA9999A
    (re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b"), "[ID_NUMBER]", "ID_NUMBER"),
    # Indian mobile numbers (+91 optional)
    (re.compile(r"(?:\+91[ -]?)?\b[6-9]\d{9}\b"), "[PHONE]", "PHONE"),
    # long digit runs that look like account numbers (9-18 digits)
    (re.compile(r"\b\d{9,18}\b"), "[ACCOUNT_NUMBER]", "ACCOUNT_NUMBER"),
]

_TOKEN_RE = re.compile(r"[a-z][a-z0-9']*")


def normalize(text: str | None) -> str:
    """Unicode-normalise, strip control characters and collapse whitespace."""
    if not text:
        return ""
    text = unicodedata.normalize("NFKC", text)
    text = "".join(ch for ch in text if ch == "\n" or unicodedata.category(ch)[0] != "C")
    return " ".join(text.split())


def mask_sensitive(text: str) -> tuple[str, list[str]]:
    """Return (masked_text, list_of_mask_types_applied)."""
    applied: list[str] = []
    for pattern, repl, label in _MASKS:
        new = pattern.sub(repl, text)
        if new != text:
            applied.append(label)
            text = new
    return text, sorted(set(applied))


def tokens(text: str) -> list[str]:
    return _TOKEN_RE.findall(text.lower())


_PLACEHOLDER_RE = re.compile(r"\[(?:CARD_NUMBER|ACCOUNT_NUMBER|SECRET|PHONE|EMAIL|ID_NUMBER)\]")


def model_input(masked_text: str) -> str:
    """The string fed to classifiers. Placeholders are dropped: the words around
    them ("my card ... was used", "otp ...") already carry the meaning, and an
    inserted "card number" phrase skews predictions towards card-detail intents."""
    return " ".join(_PLACEHOLDER_RE.sub(" ", masked_text).split())
