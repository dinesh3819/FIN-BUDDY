"""Intent calibration maths, context tracking, validation, sentiment and scope."""
import numpy as np
import pytest

from app.nlu.context import build_state, is_affirmation, is_denial, is_follow_up, resolve
from app.nlu.intent import fit_temperature, predictions_from_proba, softmax
from app.nlu.scope import detect_prohibited_advice, has_finance_vocabulary
from app.nlu.sentiment import lexicon_score
from app.nlu.validation import grounding_score, has_unsafe_claim, validate


# ------------------------------------------------------------------ calibration maths
def test_softmax_rows_sum_to_one_and_temperature_sharpens():
    logits = np.array([[2.0, 1.0, 0.0]])
    p1, p_sharp = softmax(logits, 1.0), softmax(logits, 0.5)
    assert p1.sum() == pytest.approx(1.0)
    assert p_sharp[0, 0] > p1[0, 0]


def test_prediction_gap_and_entropy():
    proba = np.array([[0.7, 0.2, 0.1], [1 / 3, 1 / 3, 1 / 3]])
    confident, uniform = predictions_from_proba(proba, ["a", "b", "c"])
    assert confident.intent == "a" and confident.score_gap == pytest.approx(0.5)
    assert uniform.entropy == pytest.approx(1.0)
    assert confident.entropy < uniform.entropy
    assert [i for i, _ in confident.top_k] == ["a", "b", "c"]


def test_fit_temperature_recovers_overconfidence():
    rng = np.random.default_rng(0)
    y = rng.integers(0, 3, 600)
    logits = rng.normal(0, 1, (600, 3))
    logits[np.arange(600), y] += 1.0
    logits *= 6  # artificially over-confident
    assert fit_temperature(logits, y) > 2.0


# ------------------------------------------------------------------ context
@pytest.mark.parametrize("text,expected", [
    ("what about the interest?", True),
    ("And what about fees", True),
    ("how about for a fixed deposit?", True),
    ("is it free?", True),
    ("what is the interest on it?", True),
    ("that one", True),
    ("Is it safe to keep money in a fixed deposit for five years?", False),
    ("how do I open an account", False),
    ("what is a credit score", False),
])
def test_follow_up_detection(text, expected):
    assert is_follow_up(text) is expected


def test_resolve_uses_product_then_topic():
    state = build_state([{"role": "assistant", "analysis": {"intent": "loan_information", "topic": "loan",
                                                            "product": "home_loan", "action": "ANSWER"}}])
    assert resolve("what about the interest?", state) == "what about the interest for home loan"
    state.last_product = None
    assert "loan" in resolve("is it expensive?", state)


def test_resolve_without_context_returns_none():
    assert resolve("what about it", build_state([])) is None


@pytest.mark.parametrize("text", ["yes", "Yes, go ahead", "ok", "confirm", "sure!", "haan"])
def test_affirmations(text):
    assert is_affirmation(text)


@pytest.mark.parametrize("text", ["yes but what are the fees", "yesterday", "no"])
def test_not_affirmations(text):
    assert not is_affirmation(text)


@pytest.mark.parametrize("text", ["no", "No, cancel", "cancel", "don't", "never mind"])
def test_denials(text):
    assert is_denial(text)


def test_build_state_counts_consecutive_failures_and_resets():
    fail = {"action": "ASK", "counts_as_failure": True}
    ok = {"action": "ANSWER", "counts_as_failure": False}
    hist = [{"role": "assistant", "analysis": a} for a in (fail, fail, ok, fail)]
    assert build_state(hist).consecutive_failures == 1
    hist = [{"role": "assistant", "analysis": a} for a in (ok, fail, fail)]
    assert build_state(hist).consecutive_failures == 2


def test_build_state_tracks_pending_confirmation_only_from_last_turn():
    pending = {"action": "ASK", "pending_confirmation": "terminate_account"}
    later = {"action": "ANSWER", "intent": "card_arrival", "topic": "card"}
    assert build_state([{"role": "assistant", "analysis": pending}]).pending_confirmation == "terminate_account"
    hist = [{"role": "assistant", "analysis": pending}, {"role": "assistant", "analysis": later}]
    assert build_state(hist).pending_confirmation is None


# ------------------------------------------------------------------ validation
def test_validation_passes_grounded_reply():
    ref = "UPI and IMPS are near-instant; NEFT settles in batches."
    assert validate("UPI and IMPS are near-instant.", ref).valid


@pytest.mark.parametrize("reply,check", [
    ("", "non_empty"),
    ("x" * 5000, "length_ok"),
    ("Your card 4111 1111 1111 1111 is fine", "no_sensitive_data"),
    ("This fund gives guaranteed returns of 20%", "no_unsafe_claims"),
    ("You should buy Reliance shares now", "no_unsafe_claims"),
])
def test_validation_rejects(reply, check):
    result = validate(reply)
    assert not result.valid and not result.checks[check]


def test_validation_rejects_ungrounded_reply():
    result = validate("Bananas are rich in potassium and grow in tropical climates.",
                      "UPI transfers are instant and free for savings accounts.")
    assert not result.valid and not result.checks["grounded"]


def test_cautionary_mentions_are_not_unsafe_claims():
    assert not has_unsafe_claim("Avoid anything promising guaranteed high returns.")
    assert not has_unsafe_claim("Anyone who claims risk-free profits is a red flag.")
    assert has_unsafe_claim("We offer guaranteed returns.")


def test_grounding_score_bounds():
    assert grounding_score("loan interest rate", "loan interest rate") == 1.0
    assert grounding_score("", "anything") == 0.0


# ------------------------------------------------------------------ scope & sentiment
@pytest.mark.parametrize("text", [
    "Which stock should I buy?", "should i invest in bitcoin", "will gold price go up next month",
    "recommend the best mutual fund", "give me a hot tip", "double my money fast",
])
def test_prohibited_advice_detected(text):
    assert detect_prohibited_advice(text)


@pytest.mark.parametrize("text", ["what is a mutual fund", "how do stocks work", "what is SIP"])
def test_educational_investing_questions_allowed(text):
    assert not detect_prohibited_advice(text)


def test_finance_vocabulary():
    assert has_finance_vocabulary("my loan emi")
    assert not has_finance_vocabulary("cook rice")


def test_lexicon_scores():
    assert lexicon_score("I'm furious and fed up")[0] >= 0.9
    assert lexicon_score("THIS IS COMPLETELY UNACCEPTABLE BEHAVIOUR")[0] >= 0.6
    assert lexicon_score("how do I check my balance")[0] == 0.0
