"""Multi-dimensional failure detection and recovery (the report's core contribution).

    user query → preprocessing & masking → intent detection (+confidence, gap, entropy)
      → semantic similarity → entity recognition & validation → conversation context
      → ambiguity / multi-intent detection → sentiment & domain scope
      → FAILURE DETECTION → RECOVERY DECISION → response generation → RESPONSE VALIDATION

Decision states (report Appendix A):
    ANSWER    the query is understood and a validated answer is returned
    ASK       clarification, missing information, or confirmation of a risky action
    LIMITS    out of domain, prohibited advice, unavailable knowledge, unreliable response
    HAND_OFF  human support: explicit request, strong frustration, repeated failure

The policy is an ordered list of rules (first match wins), so every decision has
exactly one primary reason that can be logged, explained to the user and tested.
All signals are computed for every query and returned for transparency.
"""
from __future__ import annotations

import re
import time
from dataclasses import asdict, dataclass, field
from functools import lru_cache
from typing import Optional

from . import knowledge as kb
from .context import ContextState, build_state, is_affirmation, is_denial, is_follow_up, resolve
from .entities import Entities, emi, extract, fd_maturity
from .intent import IntentClassifier, IntentPrediction
from .scope import detect_prohibited_advice, has_banking_cue, has_finance_vocabulary, has_off_topic_cue, names_topic
from .sentiment import SentimentAnalyzer
from .similarity import SemanticIndex
from .text import mask_sensitive, model_input, normalize, tokens
from .validation import validate

ANSWER, ASK, LIMITS, HAND_OFF = "ANSWER", "ASK", "LIMITS", "HAND_OFF"
ACTIONS = (ANSWER, ASK, LIMITS, HAND_OFF)

# Failure categories (report §4.4 / Table 4)
NONE = "NONE"
EMPTY_INPUT = "EMPTY_INPUT"
UNSUPPORTED_ADVICE = "UNSUPPORTED_ADVICE"
HUMAN_REQUESTED = "HUMAN_REQUESTED"
NEGATIVE_SENTIMENT = "NEGATIVE_SENTIMENT"
REPEATED_FAILURE = "REPEATED_FAILURE"
CONTEXT_FAILURE = "CONTEXT_FAILURE"
DOMAIN_MISMATCH = "DOMAIN_MISMATCH"
MULTI_INTENT = "MULTI_INTENT"
AMBIGUOUS_QUERY = "AMBIGUOUS_QUERY"
UNCERTAIN_INTENT = "UNCERTAIN_INTENT"
SEMANTIC_MISMATCH = "SEMANTIC_MISMATCH"
MISSING_INFORMATION = "MISSING_INFORMATION"
INVALID_ENTITY = "INVALID_ENTITY"
RISKY_ACTION = "RISKY_ACTION_CONFIRMATION"
UNAVAILABLE_KNOWLEDGE = "UNAVAILABLE_KNOWLEDGE"
RESPONSE_UNRELIABLE = "RESPONSE_UNRELIABLE"

_NON_TOPICAL = {"out_of_domain", "greeting", "thanks_goodbye", "human_agent_request"}
# Multi-intent segmentation. Delimiters are captured so we know what joins each segment.
_DELIM_RE = re.compile(r"(\?+|[;!]+|\.\s+|\b(?:and also|and then|as well as|also|plus|and)\b)", re.I)
_STRONG_DELIM = {";", "and also", "as well as", "also", "plus"}
# A segment counts as a separate *request* only if it asks or instructs something;
# background statements ("I found my lost card.") are context for the real question.
_REQUEST_RE = re.compile(
    r"^\s*(how|what|what's|whats|why|when|where|which|who|can|could|would|will|is|are|do|does|did|should|may|"
    r"i want|i'd like|i would like|i need|i wanna|please|pls|tell|explain|help|show|give|calculate|cancel|"
    r"change|update|block|freeze|order|send|open|close|check)\b", re.I)
_STOPWORDS = {"i", "a", "an", "the", "is", "are", "am", "was", "were", "be", "my", "me", "you", "your", "it", "this",
              "that", "to", "of", "for", "on", "in", "at", "with", "and", "or", "do", "does", "did", "can", "could",
              "please", "pls", "what", "how", "why", "there", "some", "something", "just", "about", "have", "has"}
_CONCEPTUAL_RE = re.compile(r"\b(what is|what's|what does|how is|how does|formula|mean|meaning|explain|"
                            r"reduce|lower|better|pre.?emi|why)\b", re.I)
_FD_CALC_RE = re.compile(r"\b(maturity|worth|earn|grow|get back|how much will|calculat\w*|calculator)\b", re.I)
GENERIC_OPTIONS = [
    {"label": "A problem with my card", "text": "I have a problem with my card"},
    {"label": "Sending or receiving money", "text": "I have a question about a bank transfer"},
    {"label": "Loans and EMI", "text": "tell me about loans"},
    {"label": "Savings and deposits", "text": "how do I build savings"},
    {"label": "Fraud or a suspicious message", "text": "is this message a scam"},
]
CONTEXT_PRODUCTS = [("Loan", "loan"), ("Savings account", "savings"), ("Fixed deposit", "fd"), ("Card", "card")]
LOAN_RATE_RANGES = {
    "home_loan": "8-10%", "car_loan": "8.5-12%", "two_wheeler_loan": "9-20%", "education_loan": "8-13%",
    "gold_loan": "9-18%", "personal_loan": "10.5-24%", "business_loan": "11-20%", "mudra_loan": "8-12%",
    "agri_loan": "7-9% (4% effective with timely repayment under the Kisan Credit Card subvention)",
}
SLOT_LABELS = {"amount": "the amount", "rate": "the annual interest rate", "tenure": "the tenure (months or years)"}


@dataclass
class Thresholds:
    """Initial values from report §7.4, then tuned on the validation split by
    scripts/train_models.py (similarity thresholds): they are not safety guarantees."""
    confidence_ask: float = 0.70
    gap_ask: float = 0.15
    risky_min_confidence: float = 0.90
    very_low_confidence: float = 0.30
    handoff_negativity: float = 0.75
    repeated_failures: int = 2
    min_intent_similarity: float = 0.20
    min_domain_similarity: float = 0.20
    ood_confidence: float = 0.50
    segment_confidence: float = 0.50

    def as_dict(self) -> dict:
        return asdict(self)


@dataclass
class Decision:
    action: str
    reply: str
    reason: str
    failure_category: str = NONE
    detected: list[str] = field(default_factory=list)     # every failure signal raised
    options: list[dict] = field(default_factory=list)     # clarification chips {label, intent?, text}
    intent: Optional[str] = None
    intent_label: Optional[str] = None
    # classifier | context | user_selected | slot_followup | confirmation
    intent_source: str = "classifier"
    topic: Optional[str] = None
    product: Optional[str] = None
    prediction: dict = field(default_factory=dict)
    similarity: dict = field(default_factory=dict)
    entities: dict = field(default_factory=dict)
    sentiment: dict = field(default_factory=dict)
    context: dict = field(default_factory=dict)
    multi_intent: dict = field(default_factory=dict)
    validation: dict = field(default_factory=dict)
    masked_text: str = ""
    resolved_text: Optional[str] = None
    pending_confirmation: Optional[str] = None
    awaiting_slots: Optional[str] = None
    slot_values: dict = field(default_factory=dict)
    counts_as_failure: bool = False
    timings_ms: dict = field(default_factory=dict)

    @property
    def confidence(self) -> float:
        return float(self.prediction.get("confidence", 0.0))

    def as_dict(self) -> dict:
        d = asdict(self)
        d["confidence"] = round(self.confidence, 4)
        return d

    def memory(self) -> dict:
        """The compact slice stored with the chat turn and fed back as context."""
        return {k: getattr(self, k) for k in ("action", "intent", "topic", "product", "pending_confirmation",
                                              "awaiting_slots", "slot_values", "counts_as_failure",
                                              "failure_category")}


class FailureHandlingEngine:
    def __init__(self, classifier: IntentClassifier, index: SemanticIndex, sentiment: SentimentAnalyzer,
                 thresholds: Thresholds | None = None):
        self.clf = classifier
        self.index = index
        self.sentiment = sentiment
        self.t = thresholds or Thresholds()
        self.labels = set(classifier.labels)
        # Model outputs are pure functions of the text: cache them so repeated messages
        # (suggestion chips, retries, "yes"/"no") skip the models entirely.
        self._classify = lru_cache(maxsize=4096)(lambda text: self.clf.predict([text])[0])
        self._similar = lru_cache(maxsize=4096)(self.index.query)
        self._sentiment = lru_cache(maxsize=4096)(self.sentiment.analyze)

    def clear_caches(self) -> None:
        """Used by the evaluation harness so latency is measured without cache hits."""
        for f in (self._classify, self._similar, self._sentiment):
            f.cache_clear()

    # ------------------------------------------------------------------ public
    def analyze(self, text: str, history: list[dict] | None = None, intent_hint: str | None = None,
                use_context: bool = True) -> Decision:
        timer = _Timer()
        raw = normalize(text)
        if not raw or not tokens(raw):
            return self._finish(Decision(ASK, "Please type your question about banking or money: for example "
                                              "\"How do I check my balance?\"", "The message was empty.",
                                         EMPTY_INPUT, [EMPTY_INPUT], counts_as_failure=True), timer)

        masked, mask_types = mask_sensitive(raw)
        state = build_state(history) if use_context else ContextState()
        timer.lap("preprocess")
        ents = extract(masked, mask_types)
        timer.lap("entities")

        # A follow-up-shaped message that names its own subject is self-contained
        # ("I was charged a card fee, what's up with that?").
        follow_up = is_follow_up(masked) and not ents.product and not names_topic(masked)
        resolved = resolve(masked, state) if (use_context and follow_up and state.has_topic) else None
        classify_text = model_input(resolved or masked)
        pred = self._predict(classify_text, intent_hint)
        source = "user_selected" if intent_hint in self.labels else ("context" if resolved else "classifier")
        timer.lap("intent")

        sim = self._similar(classify_text, pred.intent)
        timer.lap("similarity")
        senti = self._sentiment(masked)
        timer.lap("sentiment")

        d = Decision(ANSWER, "", "", masked_text=masked, resolved_text=resolved, intent=pred.intent,
                     intent_source=source, prediction=pred.as_dict(), similarity=sim.as_dict(),
                     entities=ents.as_dict(), sentiment=senti.as_dict(),
                     context={"used": use_context, "follow_up": follow_up, "resolved": bool(resolved),
                              "state": state.as_dict()})
        self._policy(d, raw, masked, pred, sim, ents, senti, state, follow_up, use_context, intent_hint)
        # Repeated failure is judged on the outcome: if this turn would fail *again*, escalate
        # instead of asking a third time. A clear question after earlier misses is simply answered.
        if use_context and d.counts_as_failure and self._is_repeated_failure(masked, state):
            d.detected.append(REPEATED_FAILURE)
            self._handoff(d, REPEATED_FAILURE, "I haven't been able to resolve this for you yet.")
        timer.lap("decision")
        return self._finish(d, timer)

    def confidence_only(self, text: str) -> Decision:
        """Baseline from report §7.2: answer whenever top-1 confidence >= 0.70."""
        timer = _Timer()
        masked, _ = mask_sensitive(normalize(text))
        pred = self._predict(model_input(masked), None)
        if pred.confidence >= self.t.confidence_ask:
            entry = kb.info(pred.intent)
            d = Decision(ANSWER, entry.answer if entry else "", "Confidence above threshold.", intent=pred.intent,
                         prediction=pred.as_dict())
        else:
            d = Decision(ASK, "Could you rephrase your question?", "Confidence below threshold.",
                         UNCERTAIN_INTENT, [UNCERTAIN_INTENT], intent=pred.intent, prediction=pred.as_dict())
        return self._finish(d, timer)

    # ------------------------------------------------------------------ policy
    def _policy(self, d: Decision, raw: str, masked: str, pred: IntentPrediction, sim, ents: Entities,
                senti, state: ContextState, follow_up: bool, use_context: bool, intent_hint: str | None) -> None:
        t = self.t
        info = kb.info(pred.intent)
        d.topic = info.topic if info else None
        d.product = ents.product or (state.last_product if d.resolved_text else None)

        # Collect every signal first (for transparency), then decide by priority.
        prohibited = detect_prohibited_advice(masked)
        human = pred.intent == "human_agent_request" and pred.confidence >= t.ood_confidence
        very_negative = senti.negativity >= t.handoff_negativity
        ood = self._is_out_of_domain(masked, pred, sim)
        # A confident reading of the whole message as one request beats splitting it.
        whole_is_single = pred.confidence >= t.risky_min_confidence
        segments = self._segments(masked) if not (intent_hint or whole_is_single) else []
        multi = len({s["intent"] for s in segments}) >= 2
        ambiguous = None if intent_hint else _ambiguous_term(d.resolved_text or masked, ents)
        uncertain = pred.confidence < t.confidence_ask or pred.score_gap < t.gap_ask
        calculator_with_values = pred.intent in ("emi_calculation", "fixed_deposit") and _has_slot_values(ents)
        mismatch = (sim.intent_similarity < t.min_intent_similarity and source_is_model(d)
                    and not calculator_with_values)
        content = [w for w in tokens(masked) if w not in _STOPWORDS]
        underspecified = (source_is_model(d) and not has_banking_cue(masked) and not ents.product
                          and len(content) <= 4 and pred.intent not in _NON_TOPICAL)
        for flag, cat in ((prohibited, UNSUPPORTED_ADVICE), (human, HUMAN_REQUESTED),
                          (very_negative, NEGATIVE_SENTIMENT),
                          (follow_up and not d.resolved_text and not intent_hint, CONTEXT_FAILURE),
                          (ood, DOMAIN_MISMATCH), (multi, MULTI_INTENT), (bool(ambiguous), AMBIGUOUS_QUERY),
                          (uncertain and source_is_model(d), UNCERTAIN_INTENT), (mismatch, SEMANTIC_MISMATCH),
                          (underspecified, AMBIGUOUS_QUERY),
                          (bool(ents.issues), INVALID_ENTITY)):
            if flag:
                d.detected.append(cat)
        if multi:
            d.multi_intent = {"detected": True, "segments": segments}

        # 1. prohibited advice: never answered, whatever the confidence
        if prohibited:
            return self._limits(d, UNSUPPORTED_ADVICE,
                                "I can't recommend specific investments or predict prices: nobody can do that "
                                "reliably, and anyone who promises it is a red flag. I can explain how stocks, "
                                "mutual funds, SIPs, risk and diversification work so you can decide for yourself.",
                                "Personalised or predictive investment advice is out of scope.")
        # 2. human hand-off triggers
        if human:
            return self._handoff(d, HUMAN_REQUESTED, "You asked to speak with a person.")
        if very_negative:
            return self._handoff(d, NEGATIVE_SENTIMENT, "I can tell this has been frustrating.")

        # 3. pending risky-action confirmation
        if use_context and state.pending_confirmation and not intent_hint:
            if is_affirmation(raw):
                return self._confirmed(d, state.pending_confirmation)
            if is_denial(raw):
                d.intent = state.pending_confirmation
                return self._answer(d, "Okay, I've cancelled that: nothing was changed. "
                                       "Is there anything else I can help with?", "User declined the action.")

        # 4. slot follow-up: the user is supplying details we asked for
        if use_context and state.awaiting_slots and not intent_hint and _has_slot_values(ents):
            d.intent, d.intent_source = state.awaiting_slots, "slot_followup"
            d.topic = kb.info(d.intent).topic
            return self._slots_or_answer(d, ents, state.known_entities)

        # 5. context-dependent message with no usable context
        if follow_up and not d.resolved_text and not intent_hint:
            # Each chip re-asks the user's own question with a product filled in.
            options = [{"label": lbl, "text": resolve(masked, ContextState(last_topic=topic))}
                       for lbl, topic in CONTEXT_PRODUCTS]
            return self._ask(d, CONTEXT_FAILURE, "I'm not sure what this refers to. Which product are you asking "
                                                 "about: a loan, savings account, fixed deposit or card?",
                             "The message depends on earlier context that isn't available.", options=options)

        # 6. domain scope
        if ood:
            return self._limits(d, DOMAIN_MISMATCH, kb.KB["out_of_domain"].answer +
                                " Could you ask me something about your money or banking?",
                                "The query is outside the supported banking and finance domain.")

        # 7. small talk (only when the message is nothing else)
        if pred.intent in kb.SMALL_TALK and pred.confidence >= t.ood_confidence and not multi:
            return self._answer(d, kb.KB[pred.intent].answer, "Small talk.")

        # 8. too vague to act on, however confident the classifier is ("something is wrong")
        if underspecified and not multi:
            return self._ask(d, UNCERTAIN_INTENT, "I'd like to help, but I need a little more detail. What is it "
                                                  "about: a card, a transfer, a loan, savings, or something else?",
                             "The message has no banking detail to act on.", options=GENERIC_OPTIONS)

        # 8b. multi-intent
        if multi:
            return self._multi(d, segments)

        # 9. ambiguous financial term ("interest", "charges") with no product
        if ambiguous:
            term = kb.AMBIGUOUS_TERMS[ambiguous]
            return self._ask(d, AMBIGUOUS_QUERY, term["question"],
                             f"'{ambiguous}' could refer to several products.",
                             options=[_opt(lbl, it) for lbl, it in term["options"]])

        # 10. intent uncertainty (confidence / score gap / entropy)
        if uncertain and source_is_model(d):
            top = [x["intent"] for x in d.prediction["top_k"] if x["intent"] not in _NON_TOPICAL][:3]
            if pred.confidence < t.very_low_confidence or not top:
                return self._ask(d, UNCERTAIN_INTENT,
                                 "I didn't quite understand. Could you describe what you need in a bit more detail? "
                                 "For example, which product (card, transfer, loan, savings) and what happened.",
                                 f"Intent confidence {pred.confidence:.2f} is very low.",
                                 options=GENERIC_OPTIONS)
            reason = (f"Confidence {pred.confidence:.2f} < {t.confidence_ask}" if pred.confidence < t.confidence_ask
                      else f"Top-2 score gap {pred.score_gap:.2f} < {t.gap_ask}")
            return self._ask(d, UNCERTAIN_INTENT, "I want to make sure I help with the right thing. Did you mean:",
                             reason, options=[_opt(kb.label(i), i) for i in top])

        # 11. semantic mismatch: confident, but unlike any known example of that intent
        if mismatch:
            alt = [x["intent"] for x in d.prediction["top_k"][1:3] if x["intent"] not in _NON_TOPICAL]
            return self._ask(d, SEMANTIC_MISMATCH, f"Just to check: is your question about "
                                                   f"\"{kb.label(pred.intent)}\"?",
                             f"Similarity to known examples {sim.intent_similarity:.2f} is below "
                             f"{t.min_intent_similarity:.2f}.",
                             options=[_opt(kb.label(i), i) for i in [pred.intent] + alt])

        # 12. entity validation
        if ents.issues:
            return self._ask(d, INVALID_ENTITY, "Some of the numbers don't look right (" +
                             ", ".join(i.replace("_", " ") for i in ents.issues) + "). Could you check them?",
                             "Entity validation failed.")

        # 13. missing information / calculators
        if d.intent in ("emi_calculation", "fixed_deposit"):
            return self._slots_or_answer(d, ents, {})

        # 14. risky actions need high confidence + explicit confirmation
        if info and info.risky:
            if pred.confidence < t.risky_min_confidence:
                alt = [x["intent"] for x in d.prediction["top_k"] if x["intent"] not in _NON_TOPICAL][:3]
                return self._ask(d, UNCERTAIN_INTENT, "This would change something on your account, so I need to "
                                                      "be sure. Which of these do you mean?",
                                 f"Risky action needs confidence >= {t.risky_min_confidence}; got "
                                 f"{pred.confidence:.2f}.", options=[_opt(kb.label(i), i) for i in alt])
            d.pending_confirmation = d.intent
            return self._ask(d, RISKY_ACTION, f"Just to confirm: you want to {info.action_phrase}? This changes "
                                              "something on your account, so I need a clear yes before continuing.",
                             "Risky action requires explicit confirmation.",
                             options=[{"label": "Yes, continue", "text": "yes"}, {"label": "No, cancel", "text": "no"}],
                             counts=False)

        # 15. knowledge availability
        if not info:
            return self._limits(d, UNAVAILABLE_KNOWLEDGE, "I don't have reliable information on that yet. A human "
                                                          "mentor or your bank's official helpline can help.",
                                "No knowledge-base entry for the detected intent.")

        # 16. answer (+ validation)
        reply = self._tailor(d.intent, info.answer, ents)
        if info.urgent:
            d.options = [{"label": "Talk to a human mentor", "intent": "human_agent_request",
                          "text": "I want to talk to a human"}]
        elif senti.label == "negative":
            reply += " If you'd like, I can also connect you with a human mentor."
            d.options = [{"label": "Talk to a human mentor", "intent": "human_agent_request",
                          "text": "I want to talk to a human"}]
        self._answer(d, reply, "The query is clear, supported and the response passed validation.",
                     reference=info.answer)

    # ------------------------------------------------------------------ helpers
    def _predict(self, text: str, intent_hint: str | None) -> IntentPrediction:
        if intent_hint in self.labels:
            return IntentPrediction(intent_hint, 1.0, 1.0, 0.0, [(intent_hint, 1.0)])
        return self._classify(text)

    def _is_repeated_failure(self, masked: str, state: ContextState) -> bool:
        if state.consecutive_failures >= self.t.repeated_failures:
            return True
        # The same message again after a failed turn means the user is stuck.
        return state.consecutive_failures >= 1 and any(_same(masked, p) for p in state.previous_user_texts[-2:])

    def _is_out_of_domain(self, masked: str, pred: IntentPrediction, sim) -> bool:
        if has_finance_vocabulary(masked):
            # A finance word lowers trust in an OOD prediction; only a confident one wins.
            return pred.intent == "out_of_domain" and pred.confidence >= self.t.confidence_ask
        if has_off_topic_cue(masked):
            return True
        if pred.intent == "out_of_domain" and pred.confidence >= self.t.very_low_confidence:
            return True
        return sim.domain_similarity < self.t.min_domain_similarity

    def _segments(self, masked: str) -> list[dict]:
        pieces = _DELIM_RE.split(masked)          # [seg, delim, seg, delim, seg, ...]
        parts = []
        for i in range(0, len(pieces), 2):
            seg = pieces[i].strip(" ,.")
            if len(tokens(seg)) < 3:
                continue
            before = pieces[i - 1].strip().lower() if i > 0 else ""
            after = pieces[i + 1].strip().lower() if i + 1 < len(pieces) else ""
            is_request = (_REQUEST_RE.match(seg) or after.startswith("?")
                          or before in _STRONG_DELIM or after in _STRONG_DELIM)
            # "How much does it cost?" leans on the previous sentence: only segments that
            # name their own subject are separate requests.
            if is_request and names_topic(seg):
                parts.append(seg)
        if len(parts) < 2:
            return []
        out = []
        for part, p in zip(parts, self.clf.predict([model_input(x) for x in parts]), strict=True):
            if p.confidence >= self.t.segment_confidence and p.intent not in _NON_TOPICAL:
                out.append({"text": part, "intent": p.intent, "label": kb.label(p.intent),
                            "confidence": round(p.confidence, 3)})
        # Keep one segment per intent; a single distinct intent is not multi-intent.
        uniq = {s["intent"]: s for s in out}
        return list(uniq.values()) if len(uniq) >= 2 else []

    def _multi(self, d: Decision, segments: list[dict]) -> None:
        infos = [kb.info(s["intent"]) for s in segments]
        needs_ask = any(i is None or i.risky or i.slots for i in infos) or len(segments) > 3
        options = [_opt(s["label"], s["intent"]) for s in segments]
        if needs_ask:
            return self._ask(d, MULTI_INTENT, "You've asked about a few things. Which one should we start with?",
                             "Multiple requests, at least one needs its own follow-up.", options=options)
        d.intent = segments[0]["intent"]
        reply = "You asked about a few things:\n" + "\n".join(
            f"{n}. {s['label']}: {i.answer}" for n, (s, i) in enumerate(zip(segments, infos, strict=True), 1))
        reference = " ".join(i.answer for i in infos)
        d.failure_category = MULTI_INTENT
        return self._answer(d, reply, "Multiple clear requests: answered each one.", reference=reference,
                            keep_category=True)

    def _slots_or_answer(self, d: Decision, ents: Entities, known: dict) -> None:
        values = dict(known)
        if ents.amounts:
            values["amount"] = ents.amounts[0]["value"]
        if ents.rates:
            values["rate"] = ents.rates[0]
        if ents.tenures_months:
            values["tenure"] = ents.tenures_months[0]
        info = kb.info(d.intent)
        calc_request = (d.intent == "emi_calculation" and (values or not _CONCEPTUAL_RE.search(d.masked_text))) or \
                       (d.intent == "fixed_deposit" and (_FD_CALC_RE.search(d.masked_text) or values))
        if not calc_request:
            return self._answer(d, info.answer, "Conceptual question: no calculation needed.", reference=info.answer)
        missing = [s for s in ("amount", "rate", "tenure") if s not in values]
        if missing:
            d.awaiting_slots, d.slot_values = d.intent, values
            what = "your EMI" if d.intent == "emi_calculation" else "your FD maturity amount"
            have = ", ".join(f"{k} = {_fmt_slot(k, v)}" for k, v in values.items())
            return self._ask(d, MISSING_INFORMATION,
                             f"To calculate {what} I need {_join(SLOT_LABELS[m] for m in missing)}."
                             + (f" I have: {have}." if have else "") +
                             " For example: \"5 lakh at 10% for 3 years\".",
                             "Required details missing: " + ", ".join(missing), counts=False)
        p, r, n = values["amount"], values["rate"], values["tenure"]
        if d.intent == "emi_calculation":
            e = emi(p, r, n)
            total = e * round(n)
            reply = (f"For a loan of {_inr(p)} at {r:g}% a year for {_months(n)}, the EMI is about {_inr(e)} "
                     f"per month. You would repay about {_inr(total)} in total, of which {_inr(total - p)} is "
                     "interest. This is an estimate: the lender's final figure can differ slightly because of "
                     "fees and rounding.")
        else:
            m = fd_maturity(p, r, n)
            reply = (f"A fixed deposit of {_inr(p)} at {r:g}% a year for {_months(n)} (compounded quarterly) "
                     f"would mature to about {_inr(m)}, earning {_inr(m - p)} in interest. Interest on FDs is "
                     "taxable, and TDS may apply above the yearly limit.")
        d.slot_values = values
        return self._answer(d, reply, "All required details provided; calculated the answer.",
                            reference=reply)

    def _confirmed(self, d: Decision, intent: str) -> None:
        info = kb.info(intent)
        d.intent, d.intent_source, d.topic = intent, "confirmation", info.topic
        reply = ("Confirmed. FinBuddy is a practice environment, so nothing on a real account has been changed. "
                 "Here's how you would do this with your bank: " + info.answer)
        self._answer(d, reply, "User explicitly confirmed the risky action.", reference=info.answer)

    def _tailor(self, intent: str, answer: str, ents: Entities) -> str:
        if intent == "loan_interest_rate" and ents.loan_types:
            lt = ents.loan_types[0]
            if lt in LOAN_RATE_RANGES:
                return (f"Typical {lt.replace('_', ' ')} interest rates in India are around {LOAN_RATE_RANGES[lt]} a "
                        "year, depending on your credit score, income and the lender. " + answer)
        return answer

    # ------------------------------------------------------------------ action builders
    def _answer(self, d: Decision, reply: str, reason: str, reference: str | None = None,
                keep_category: bool = False) -> None:
        result = validate(reply, reference)
        d.validation = result.as_dict()
        if not result.valid:
            d.detected.append(RESPONSE_UNRELIABLE)
            return self._limits(d, RESPONSE_UNRELIABLE, "I'm not confident I can answer that reliably. Please check "
                                                        "with your bank's official channels, or I can connect you "
                                                        "with a human mentor.",
                                "Generated response failed validation: " + result.reason)
        d.action, d.reply, d.reason = ANSWER, reply, reason
        if not keep_category:
            d.failure_category = NONE
        d.intent_label = kb.label(d.intent) if d.intent else None

    def _ask(self, d: Decision, category: str, reply: str, reason: str, options: list[dict] | None = None,
             counts: bool = True) -> None:
        d.action, d.reply, d.reason, d.failure_category = ASK, reply, reason, category
        d.options = options or []
        d.counts_as_failure = counts
        d.intent_label = kb.label(d.intent) if d.intent else None

    def _limits(self, d: Decision, category: str, reply: str, reason: str) -> None:
        d.action, d.reply, d.reason, d.failure_category = LIMITS, reply, reason, category
        d.counts_as_failure = True
        d.intent_label = kb.label(d.intent) if d.intent else None

    def _handoff(self, d: Decision, category: str, reason: str) -> None:
        d.action, d.failure_category, d.reason = HAND_OFF, category, reason
        d.options, d.counts_as_failure = [], False
        d.pending_confirmation = d.awaiting_slots = None
        d.reply = (f"{reason} I'm connecting you with a human mentor who can look at this with you. "
                   "Open the Mentor tab to continue: your recent conversation is shared so you won't need to "
                   "repeat yourself.")
        d.intent_label = kb.label(d.intent) if d.intent else None

    def _finish(self, d: Decision, timer: _Timer) -> Decision:
        d.timings_ms = timer.result()
        if d.failure_category != NONE and d.failure_category not in d.detected:
            d.detected.insert(0, d.failure_category)
        return d


# ---------------------------------------------------------------------- utilities
class _Timer:
    def __init__(self):
        self.start = self.last = time.perf_counter()
        self.stages: dict[str, float] = {}

    def lap(self, name: str) -> None:
        now = time.perf_counter()
        self.stages[name] = round((now - self.last) * 1000, 3)
        self.last = now

    def result(self) -> dict:
        return {**self.stages, "total": round((time.perf_counter() - self.start) * 1000, 3)}


def source_is_model(d: Decision) -> bool:
    return d.intent_source in ("classifier", "context")


def _opt(label: str, intent: str) -> dict:
    return {"label": label, "intent": intent, "text": label}


def _same(a: str, b: str) -> bool:
    ta, tb = set(tokens(a)), set(tokens(b))
    return bool(ta) and len(ta & tb) / len(ta | tb) >= 0.8


def _ambiguous_term(text: str, ents: Entities) -> str | None:
    if ents.product:
        return None
    for term, spec in kb.AMBIGUOUS_TERMS.items():
        if re.search(rf"\b{term}\b", text, re.I) and not re.search(spec["resolvers"], text, re.I):
            return term
    return None


def _has_slot_values(ents: Entities) -> bool:
    return bool(ents.amounts or ents.rates or ents.tenures_months)


def _inr(x: float) -> str:
    """Indian digit grouping: 1234567.8 → ₹12,34,568."""
    n = int(round(x))
    s = str(abs(n))
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        head = ",".join([head[max(0, i - 2):i] for i in range(len(head), 0, -2)][::-1])
        s = f"{head},{tail}"
    return ("-₹" if n < 0 else "₹") + s


def _months(n: float) -> str:
    n = round(n)
    if n % 12 == 0:
        y = n // 12
        return f"{y} year{'s' if y != 1 else ''}"
    return f"{n} months"


def _fmt_slot(k: str, v: float) -> str:
    return _inr(v) if k == "amount" else f"{v:g}%" if k == "rate" else _months(v)


def _join(items) -> str:
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]
