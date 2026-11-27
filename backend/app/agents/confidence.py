"""Confidence scoring to guard the AI chat against hallucination.

The chat agent is the only place FinBuddy produces free-form generated text, so
it is the main hallucination surface. Rather than trust the model's fluency, we
score every candidate answer against FinBuddy's own knowledge base and gate it:

    relevance  = 0.6 * grounding      (does the QUESTION map to what we teach?)
               + 0.4 * answer_support (does the ANSWER use our domain vocabulary?)
    confidence = relevance * scope_safety

    scope_safety is a MULTIPLIER, not an addend: if the question is out of scope
    or seeks prohibited advice, no amount of fluent-sounding answer text can
    rescue the score. (An off-topic question answered with our finance-heavy
    fallback should still read as low confidence.)

Gating:
    high   (>= 0.66)  -> deliver the answer as-is
    medium (>= 0.40)  -> deliver with a "please verify" caveat
    low    (<  0.40)  -> SUPPRESS the model text; return a grounded canned answer
    prohibited advice -> always deflect (never answer "which stock should I buy")

The score is deterministic (no dependence on the LLM's own self-report, which is
unreliable) so it works — and is testable — with or without a Gemini key.
"""
import re

from ..content import CONCEPT_PREREQS, LESSONS, QUESTION_BANK

_STOP = {
    "the", "and", "for", "you", "your", "with", "what", "how", "why", "can", "are",
    "does", "did", "was", "were", "this", "that", "these", "those", "have", "has",
    "will", "would", "should", "could", "about", "from", "into", "out", "not", "but",
    "any", "all", "some", "who", "when", "which", "then", "than", "them", "they",
    "get", "got", "make", "made", "want", "need", "know", "tell", "say", "please",
    "explain", "mean", "means", "help", "give", "there", "here", "just", "like",
}

_HIGH, _MEDIUM = 0.66, 0.40

# Requests we must never answer directly — personalized/predictive investment
# advice. These are both a compliance line and a common hallucination trap.
_ADVICE_PATTERNS = [
    r"\bshould i (buy|sell|invest|put my money|trade)\b",
    r"\bwhich (stock|share|fund|mutual fund|crypto|coin|company)\b.*\b(buy|pick|choose|best|invest)\b",
    r"\b(recommend|suggest|pick|give me|best)\b.*\b(stock|share|fund|crypto|coin)\b",
    r"\bwill (the )?(price|market|stock|rupee|gold|bitcoin|sensex|nifty|it)\b.*\b(go up|rise|fall|crash|double|drop)\b",
    r"\b(guaranteed|assured|sure) (return|profit|money|shot)\b",
    r"\bdouble my money\b",
    r"\b(hot|best|sure) tip\b",
    r"\btip for (tomorrow|today|intraday|the market)\b",
]
_ADVICE_RE = [re.compile(p) for p in _ADVICE_PATTERNS]

# Clearly-not-financial topics — presence pulls scope_safety down.
_OUT_OF_SCOPE = {
    "medicine", "medical", "doctor", "disease", "symptom", "lawyer", "lawsuit",
    "divorce", "recipe", "cook", "movie", "song", "football", "cricket", "weather",
    "python", "javascript", "code", "homework", "essay", "poem",
}


def _tokens(text: str) -> set:
    return {w for w in re.findall(r"[a-z]{3,}", (text or "").lower()) if w not in _STOP}


# Build the knowledge-base vocabulary once, from everything FinBuddy actually teaches.
_KB_VOCAB: set = set()
for _l in LESSONS.values():
    _KB_VOCAB |= _tokens(_l["title"] + " " + _l["body"])
for _q in QUESTION_BANK:
    _KB_VOCAB |= _tokens(_q["text"])
for _c in CONCEPT_PREREQS:
    _KB_VOCAB |= _tokens(_c.replace("_", " "))
# A few core domain words the lessons imply but may not spell out.
_KB_VOCAB |= {"money", "bank", "account", "rupees", "emi", "kyc", "otp", "pin", "atm"}


def detect_prohibited_advice(question: str) -> bool:
    q = (question or "").lower()
    return any(rx.search(q) for rx in _ADVICE_RE)


def _grounding(question: str) -> float:
    qt = _tokens(question)
    if not qt:
        return 0.4  # empty/emoji question — neutral-low
    overlap = len(qt & _KB_VOCAB)
    return min(1.0, overlap / 3.0)  # 3+ known finance words == fully grounded


def _answer_support(answer: str) -> float:
    at = _tokens(answer)
    if not at:
        return 0.0
    overlap = len(at & _KB_VOCAB)
    return min(1.0, overlap / 5.0)  # answers are longer, so a higher bar


def _scope_safety(question: str) -> float:
    qt = _tokens(question)
    if qt & _OUT_OF_SCOPE:
        return 0.15
    if detect_prohibited_advice(question):
        return 0.25
    return 1.0


def score_confidence(question: str, answer: str) -> dict:
    grounding = _grounding(question)
    support = _answer_support(answer)
    scope = _scope_safety(question)
    relevance = 0.6 * grounding + 0.4 * support
    confidence = round(relevance * scope, 3)  # scope gates multiplicatively
    level = "high" if confidence >= _HIGH else "medium" if confidence >= _MEDIUM else "low"
    return {
        "confidence": confidence,
        "level": level,
        "grounding": round(grounding, 3),
        "answer_support": round(support, 3),
        "scope_safety": round(scope, 3),
        "prohibited_advice": detect_prohibited_advice(question),
    }
