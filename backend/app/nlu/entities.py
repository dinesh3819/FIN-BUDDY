"""Rule-based financial entity recognition and validation (report §4.2, REQ-F05).

A domain NER model would need annotated customer messages that do not exist for
this project, so entities are extracted with precise, unit-tested patterns. The
output is used for missing-information checks (e.g. an EMI needs amount, rate
and tenure), for context tracking (which product is being discussed) and to
compute real answers (EMI / FD maturity) instead of guessing.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

_NUM = r"\d{1,3}(?:,\d{2,3})+(?:\.\d+)?|\d+(?:\.\d+)?"
_MULT = {"k": 1e3, "thousand": 1e3, "lakh": 1e5, "lakhs": 1e5, "lac": 1e5, "lacs": 1e5,
         "l": 1e5, "crore": 1e7, "crores": 1e7, "cr": 1e7, "million": 1e6, "mn": 1e6}

_AMOUNT_RE = re.compile(
    rf"(?:(?P<cur1>₹|rs\.?|inr|\$|usd|€|eur|£|gbp)\s*(?P<n1>{_NUM})\s*(?P<m1>k|thousand|lakhs?|lacs?|crores?|cr|million|mn)?\b)"
    rf"|(?:\b(?P<n2>{_NUM})\s*(?P<m2>k|thousand|lakhs?|lacs?|l|crores?|cr|million|mn)?\s*(?P<cur2>rupees?|rs|inr|dollars?|usd|euros?|eur|pounds?|gbp)\b)"
    rf"|(?:\b(?P<n3>{_NUM})\s*(?P<m3>k|thousand|lakhs?|lacs?|crores?|cr|million)\b)",
    re.I,
)
_RATE_RE = re.compile(rf"\b(?P<n>{_NUM})\s*(?:%|percent|per\s*cent|pc)"
                      r"(?:\s*(?:p\.?a\.?|per annum|annual(?:ly)?))?", re.I)
_TENURE_RE = re.compile(rf"\b(?P<n>{_NUM})\s*(?P<u>years?|yrs?|months?|mos?|days?)\b", re.I)
_DATE_RE = re.compile(
    r"\b(today|yesterday|tomorrow|last (?:week|month|night)|this (?:week|month|morning)|"
    r"\d+ (?:days?|weeks?|hours?) ago|\d{1,2}[/-]\d{1,2}(?:[/-]\d{2,4})?)\b", re.I)

_LOAN_TYPES = {
    "home": "home_loan", "housing": "home_loan", "mortgage": "home_loan", "personal": "personal_loan",
    "car": "car_loan", "vehicle": "car_loan", "auto": "car_loan", "bike": "two_wheeler_loan",
    "two wheeler": "two_wheeler_loan", "education": "education_loan", "student": "education_loan",
    "gold": "gold_loan", "business": "business_loan", "mudra": "mudra_loan", "crop": "agri_loan",
    "kisan": "agri_loan",
}
_LOAN_RE = re.compile(r"\b(" + "|".join(sorted(_LOAN_TYPES, key=len, reverse=True)) + r")\s+loans?\b", re.I)
_ACCOUNT_RE = re.compile(r"\b(savings?|current|salary|joint|zero balance|jan dhan|nri|recurring)\s+"
                         r"(?:bank\s+)?account\b"
                         r"|\b(fixed deposit|fd|recurring deposit|rd|ppf)\b", re.I)
_CARD_RE = re.compile(r"\b(debit|credit|virtual|physical|disposable|prepaid|visa|mastercard|rupay)\s*cards?\b", re.I)
_RAIL_RE = re.compile(r"\b(upi|neft|rtgs|imps|swift|sepa|cheque|check|cash|bank transfer|direct debit|"
                      r"apple pay|google pay)\b", re.I)
_CURRENCY_RE = re.compile(r"\b(usd|eur|gbp|inr|aed|jpy|cad|aud|dollars?|euros?|pounds?|rupees?|dirhams?|yen)\b", re.I)
_CURRENCY_CANON = {"dollar": "USD", "dollars": "USD", "euro": "EUR", "euros": "EUR", "pound": "GBP",
                   "pounds": "GBP", "rupee": "INR", "rupees": "INR", "dirham": "AED", "dirhams": "AED",
                   "yen": "JPY"}
_CUR_SYMBOL = {"₹": "INR", "rs": "INR", "rs.": "INR", "inr": "INR", "$": "USD", "usd": "USD",
               "€": "EUR", "eur": "EUR", "£": "GBP", "gbp": "GBP"}


@dataclass
class Entities:
    amounts: list[dict] = field(default_factory=list)      # {"value": float, "currency": str, "text": str}
    rates: list[float] = field(default_factory=list)       # percent per annum
    tenures_months: list[float] = field(default_factory=list)
    loan_types: list[str] = field(default_factory=list)
    account_types: list[str] = field(default_factory=list)
    card_types: list[str] = field(default_factory=list)
    payment_rails: list[str] = field(default_factory=list)
    currencies: list[str] = field(default_factory=list)
    dates: list[str] = field(default_factory=list)
    masked: list[str] = field(default_factory=list)
    issues: list[str] = field(default_factory=list)        # validation problems

    def as_dict(self) -> dict:
        return {k: v for k, v in self.__dict__.items() if v}

    @property
    def product(self) -> str | None:
        """The financial product the message is about, for context tracking."""
        if self.loan_types:
            return self.loan_types[0]
        if self.account_types:
            return self.account_types[0]
        if self.card_types:
            return self.card_types[0]
        return None


def _to_number(raw: str) -> float:
    return float(raw.replace(",", ""))


def _uniq(items: list) -> list:
    return list(dict.fromkeys(items))


def extract(text: str, masked: list[str] | None = None) -> Entities:
    ents = Entities(masked=list(masked or []))
    rate_spans = [m.span() for m in _RATE_RE.finditer(text)]
    tenure_spans = [m.span() for m in _TENURE_RE.finditer(text)]

    def overlaps(span, spans):
        return any(span[0] < e and s < span[1] for s, e in spans)

    for m in _AMOUNT_RE.finditer(text):
        if overlaps(m.span(), rate_spans + tenure_spans):
            continue
        n = m.group("n1") or m.group("n2") or m.group("n3")
        mult = (m.group("m1") or m.group("m2") or m.group("m3") or "").lower()
        cur_raw = (m.group("cur1") or m.group("cur2") or "").lower()
        currency = _CUR_SYMBOL.get(cur_raw) or _CURRENCY_CANON.get(cur_raw) or "INR"
        value = _to_number(n) * _MULT.get(mult, 1)
        ents.amounts.append({"value": value, "currency": currency, "text": m.group(0).strip()})

    for m in _RATE_RE.finditer(text):
        ents.rates.append(_to_number(m.group("n")))
    for m in _TENURE_RE.finditer(text):
        n, unit = _to_number(m.group("n")), m.group("u").lower()
        months = n * 12 if unit.startswith(("y",)) else n if unit.startswith("mo") else n / 30
        ents.tenures_months.append(round(months, 2))

    ents.loan_types = _uniq(_LOAN_TYPES[m.group(1).lower()] for m in _LOAN_RE.finditer(text))
    for m in _ACCOUNT_RE.finditer(text):
        raw = (m.group(1) or m.group(2)).lower()
        canon = {"saving": "savings", "fd": "fixed deposit", "rd": "recurring deposit"}.get(raw, raw)
        ents.account_types.append(canon.replace(" ", "_") + ("" if m.group(2) else "_account"))
    ents.account_types = _uniq(ents.account_types)
    ents.card_types = _uniq(m.group(1).lower() + "_card" for m in _CARD_RE.finditer(text))
    ents.payment_rails = _uniq(m.group(1).lower() for m in _RAIL_RE.finditer(text))
    ents.currencies = _uniq(_CURRENCY_CANON.get(c.lower(), c.upper()) for c in _CURRENCY_RE.findall(text))
    ents.dates = _uniq(d.lower() for d in _DATE_RE.findall(text))
    _validate(ents)
    return ents


def _validate(ents: Entities) -> None:
    """Entity validation: flag values that cannot be right so the engine asks
    instead of computing nonsense (e.g. a 250 % interest rate)."""
    for a in ents.amounts:
        if a["value"] <= 0:
            ents.issues.append("amount_not_positive")
        elif a["value"] > 1e10:
            ents.issues.append("amount_implausible")
    for r in ents.rates:
        if not 0 < r <= 60:
            ents.issues.append("rate_implausible")
    for t in ents.tenures_months:
        if not 0 < t <= 600:
            ents.issues.append("tenure_implausible")
    ents.issues = _uniq(ents.issues)


# ------------------------------------------------------------------ calculators
def emi(principal: float, annual_rate_pct: float, months: float) -> float:
    """Standard reducing-balance EMI: P·r·(1+r)^n / ((1+r)^n − 1)."""
    n = max(1, round(months))
    r = annual_rate_pct / 12 / 100
    if r == 0:
        return principal / n
    f = (1 + r) ** n
    return principal * r * f / (f - 1)


def fd_maturity(principal: float, annual_rate_pct: float, months: float, compounding_per_year: int = 4) -> float:
    """Quarterly-compounded fixed deposit maturity value (the common Indian convention)."""
    years = months / 12
    return principal * (1 + annual_rate_pct / 100 / compounding_per_year) ** (compounding_per_year * years)
