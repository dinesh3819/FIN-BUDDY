"""Domain-scope checks: out-of-domain detection and prohibited financial advice.

FinBuddy explains financial concepts; it must never give personalised or
predictive investment advice ("which stock should I buy", "will gold go up").
Those requests receive a LIMITS response, however confident the classifier is.
"""
from __future__ import annotations

import re

from .text import tokens

_ADVICE_PATTERNS = [
    r"\bshould i (buy|sell|invest|put my money|trade)\b",
    r"\bwhich (stock|share|fund|mutual fund|crypto|coin|company)\b.*\b(buy|pick|choose|best|invest)\b",
    r"\b(recommend|suggest|pick|give me|best)\b.*\b(stocks?|shares?|funds?|crypto|coins?)\b",
    r"\bwill (the )?(price|market|stock|rupee|gold|bitcoin|sensex|nifty|it)\b.*\b(go up|rise|fall|crash|double|drop)\b",
    r"\b(guaranteed|assured|sure) (return|profit|money|shot)s?\b",
    r"\bdouble my money\b",
    r"\b(hot|best|sure) tips?\b",
    r"\btips? for (tomorrow|today|intraday|the market)\b",
]
_ADVICE_RE = [re.compile(p) for p in _ADVICE_PATTERNS]

# Words that, if present, mean the message is at least about money, so a low
# nearest-neighbour similarity alone should not label it out-of-domain.
FINANCE_LEXICON = {
    "account", "atm", "balance", "bank", "banking", "budget", "card", "cash", "cheque", "credit", "debit",
    "deposit", "emi", "exchange", "fee", "fees", "finance", "financial", "fraud", "fund", "funds", "insurance",
    "interest", "invest", "investment", "kyc", "loan", "loans", "money", "mortgage", "neft", "otp", "payment",
    "pin", "refund", "rupee", "rupees", "salary", "saving", "savings", "scam", "sip", "stock", "tax",
    "top", "transaction", "transfer", "upi", "wallet", "withdraw", "withdrawal", "cibil", "fd", "imps",
    "rtgs", "charge", "charged", "charges", "currency", "dollar", "pension", "premium", "mutual", "pay", "paid",
}


# Words that tie a message to banking even when FINANCE_LEXICON has no hit
# ("my phone with the app was stolen"). Used only by the under-specification check.
BANKING_CUES = FINANCE_LEXICON | {
    "app", "passcode", "password", "phone", "stolen", "lost", "branch", "statement", "passbook", "nominee",
    "aadhaar", "pan", "address", "details", "beneficiary", "merchant", "contactless", "visa", "mastercard",
    "rupay", "euro", "pound", "dollar", "cheque", "overdraft", "limit", "delivery", "deliver", "delivered",
    "currency", "currencie", "exchange", "country", "countrie", "age", "name", "purchase", "order", "information",
    "adress", "track", "spare", "extra", "virtual", "physical", "pending", "declined", "decline", "verify",
    "identity", "id", "document", "kyc", "fee", "cost", "charge", "abroad", "travel", "receipt",
}


def _stem(word: str) -> str:
    """Tiny normaliser for cue matching: card's → card, transfers → transfer, currencies → currencie."""
    word = word.removesuffix("'s").removesuffix("’s")
    if len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
        word = word[:-1]
    return word
# Strong off-topic cues (health, sport, food, tech, travel, school...).
OFF_TOPIC_CUES = {
    "medicine", "tablet", "doctor", "stomach", "headache", "fever", "hospital", "symptom", "disease",
    "recipe", "cook", "cooking", "curry", "biryani", "movie", "film", "song", "music", "cricket", "ipl",
    "football", "match", "weather", "rain", "python", "javascript", "code", "coding", "program", "install",
    "windows", "laptop", "wifi", "poem", "essay", "homework", "vacation", "holiday", "hill", "station",
    "trip", "drive", "driving", "population", "capital", "president", "minister", "joke", "story", "game",
}


def detect_prohibited_advice(text: str) -> bool:
    q = (text or "").lower()
    return any(rx.search(q) for rx in _ADVICE_RE)


def has_finance_vocabulary(text: str) -> bool:
    return bool(set(tokens(text)) & FINANCE_LEXICON)


def has_banking_cue(text: str) -> bool:
    words = set(tokens(text))
    return bool((words | {_stem(w) for w in words}) & BANKING_CUES)


# Attributes of a product rather than a product: "what about the interest?" still
# needs to know *which* product, so these words don't make a message self-contained.
ATTRIBUTE_WORDS = {
    "interest", "rate", "fee", "charge", "charged", "cost", "limit", "tenure", "emi", "price", "amount",
    "money", "pay", "paid", "payment", "extra", "information", "detail", "details", "name", "age", "track",
}
TOPIC_CUES = BANKING_CUES - ATTRIBUTE_WORDS


def names_topic(text: str) -> bool:
    """True if the message names its own banking subject (card, transfer, PIN, cash, salary...)."""
    words = set(tokens(text))
    return bool((words | {_stem(w) for w in words}) & TOPIC_CUES)


def has_off_topic_cue(text: str) -> bool:
    return bool(set(tokens(text)) & OFF_TOPIC_CUES)
