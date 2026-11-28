"""Shared request field types. Every user-supplied field in the API uses one of these,
so length limits, patterns and ranges are defined once and mirrored by the frontend
(frontend/src/lib/validation.js)."""
from __future__ import annotations

import re
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, BeforeValidator, Field, StringConstraints

USERNAME_RE = r"^[A-Za-z0-9_.-]{3,32}$"
NAME_RE = r"^[^\d<>{}\[\]\\/@#$%^*=+|~`]+$"   # letters (any script), spaces, ' . -
CERT_RE = r"^[A-Z0-9][A-Z0-9-]{3,39}$"


def _password_rules(v: str) -> str:
    if not re.search(r"[A-Za-z]", v) or not re.search(r"\d", v):
        raise ValueError("must contain at least one letter and one number")
    return v


def _not_blank(v: str) -> str:
    if not v.strip():
        raise ValueError("cannot be empty")
    return v


Username = Annotated[str, StringConstraints(strip_whitespace=True, pattern=USERNAME_RE)]
Password = Annotated[str, StringConstraints(min_length=8, max_length=128), AfterValidator(_password_rules)]
PersonName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=80, pattern=NAME_RE)]
Gender = Literal["", "female", "male", "other", "prefer_not_to_say"]
Language = Literal["en", "hi", "mr", "ta", "te", "bn"]
Age = Annotated[int, Field(ge=18, le=100)]
ShortText = Annotated[str, StringConstraints(strip_whitespace=True, max_length=120)]
Note = Annotated[str, StringConstraints(strip_whitespace=True, max_length=280)]
Message = Annotated[str, StringConstraints(max_length=1000), AfterValidator(_not_blank)]
LongText = Annotated[str, StringConstraints(max_length=2000), AfterValidator(_not_blank)]
# Normalised *before* the pattern check, so "ngo-ind-2026-0001" is accepted and stored upper-case.
CertificationId = Annotated[str, BeforeValidator(lambda v: v.strip().upper() if isinstance(v, str) else v),
                            StringConstraints(pattern=CERT_RE)]
OrgName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=120)]
ObjectId = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=64,
                                            pattern=r"^[A-Za-z0-9_-]+$")]
Choice = Annotated[int, Field(ge=0, le=20)]


class Goal(BaseModel):
    goal: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=160)]
    horizon_years: Annotated[int, Field(ge=1, le=40)] = 5


# ------------------------------------------------------------------ error formatting
FIELD_LABELS = {
    "username": "Username", "password": "Password", "email": "Email", "name": "Name", "age": "Age",
    "gender": "Gender", "language": "Language", "text": "Message", "content": "Message", "note": "Note",
    "amount_saved": "Amount", "quantity": "Quantity", "goal": "Goal", "horizon_years": "Years",
    "profession": "Profession", "ngo_name": "NGO name", "certification_id": "Certification ID",
    "languages": "Languages", "answers": "Answers", "choice": "Choice", "value": "Answer",
}


def humanize_error(err: dict) -> str:
    """One readable sentence per validation error: 'Password: must contain ...'."""
    loc = [p for p in err.get("loc", []) if p not in ("body", "query", "path") and not isinstance(p, int)]
    field = FIELD_LABELS.get(str(loc[-1]), str(loc[-1]).replace("_", " ").capitalize()) if loc else "Request"
    kind, ctx, msg = err.get("type", ""), err.get("ctx") or {}, err.get("msg", "is invalid")
    if kind == "string_too_short":
        text = f"must be at least {ctx.get('min_length')} characters"
    elif kind == "string_too_long":
        text = f"must be at most {ctx.get('max_length')} characters"
    elif kind == "string_pattern_mismatch":
        text = {"Username": "use 3-32 letters, numbers, dots, dashes or underscores",
                "Name": "use letters and spaces only",
                "Certification ID": "use capital letters, numbers and dashes (e.g. NGO-IND-2026-0001)"
                }.get(field, "has an invalid format")
    elif kind in ("greater_than_equal", "greater_than"):
        text = f"must be at least {ctx.get('ge', ctx.get('gt'))}"
    elif kind in ("less_than_equal", "less_than"):
        text = f"must be at most {ctx.get('le', ctx.get('lt'))}"
    elif kind == "literal_error":
        text = f"must be one of: {ctx.get('expected', '')}".replace("'", "")
    elif kind == "missing":
        text = "is required"
    elif kind == "too_long":
        text = f"has too many items (max {ctx.get('max_length')})"
    elif kind == "value_error":
        text = msg.removeprefix("Value error, ")
        if field == "Email":
            text = "is not a valid email address"
    else:
        text = msg[:1].lower() + msg[1:]
    return f"{field}: {text}"
