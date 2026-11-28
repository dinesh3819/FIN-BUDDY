"""Text normalisation, sensitive-data masking, entity extraction and calculators."""
import pytest

from app.nlu.entities import emi, extract, fd_maturity
from app.nlu.text import mask_sensitive, model_input, normalize, tokens


# ------------------------------------------------------------------ normalisation
def test_normalize_collapses_whitespace_and_controls():
    assert normalize("  hello\t\u0000 world \n ") == "hello world"


@pytest.mark.parametrize("value", [None, "", "   "])
def test_normalize_empty(value):
    assert normalize(value) == ""


def test_normalize_unicode_nfkc():
    assert normalize("ｆｕｌｌｗｉｄｔｈ") == "fullwidth"


# ------------------------------------------------------------------ masking
@pytest.mark.parametrize("text,label,secret", [
    ("my card 4111 1111 1111 1111 is lost", "CARD_NUMBER", "4111"),
    ("card no 4111111111111111", "CARD_NUMBER", "4111111111111111"),
    ("my otp is 482913", "SECRET", "482913"),
    ("PIN: 1234 please", "SECRET", "1234"),
    ("cvv=123", "SECRET", "123"),
    ("aadhaar 1234 5678 9012", "ID_NUMBER", "9012"),
    ("my PAN is ABCDE1234F", "ID_NUMBER", "ABCDE1234F"),
    ("call me on 9876543210", "PHONE", "9876543210"),
    ("call +91 9876543210", "PHONE", "9876543210"),
    ("mail me at asha.devi@example.com", "EMAIL", "asha.devi@example.com"),
    ("account 12345678901", "ACCOUNT_NUMBER", "12345678901"),
    ("ref 123456789012345 (ambiguous 15 digits: still masked)", "CARD_NUMBER", "123456789012345"),
])
def test_masks_sensitive_values(text, label, secret):
    masked, applied = mask_sensitive(text)
    assert secret not in masked
    assert label in applied


def test_masking_keeps_ordinary_numbers():
    masked, applied = mask_sensitive("emi for 500000 at 9% for 60 months")
    assert masked == "emi for 500000 at 9% for 60 months"
    assert applied == []


def test_model_input_drops_placeholders():
    masked, _ = mask_sensitive("my card 4111 1111 1111 1111 was used and otp 123456 shared")
    out = model_input(masked)
    assert "[" not in out and "4111" not in out
    assert out.startswith("my card was used")


def test_tokens_lowercase_words_only():
    assert tokens("What's my EMI?!") == ["what's", "my", "emi"]


# ------------------------------------------------------------------ entities
@pytest.mark.parametrize("text,value,currency", [
    ("₹5,00,000 loan", 500000, "INR"),
    ("Rs. 2500", 2500, "INR"),
    ("10 lakh", 1_000_000, "INR"),
    ("2 crore", 20_000_000, "INR"),
    ("2k", 2000, "INR"),
    ("500 dollars", 500, "USD"),
    ("$40", 40, "USD"),
    ("€15", 15, "EUR"),
    ("1,000 rupees", 1000, "INR"),
])
def test_amounts(text, value, currency):
    ents = extract(text)
    assert ents.amounts[0]["value"] == value
    assert ents.amounts[0]["currency"] == currency


def test_rate_and_tenure_are_not_amounts():
    ents = extract("emi for 10 lakh at 9 percent for 5 years")
    assert [a["value"] for a in ents.amounts] == [1_000_000]
    assert ents.rates == [9.0]
    assert ents.tenures_months == [60.0]


@pytest.mark.parametrize("text,months", [("24 months", 24), ("3 yrs", 36), ("90 days", 3), ("1.5 years", 18)])
def test_tenures(text, months):
    assert extract(text).tenures_months == [months]


def test_products_and_rails():
    ents = extract("home loan EMI from my savings account via UPI, my debit card was used yesterday")
    assert ents.loan_types == ["home_loan"]
    assert ents.account_types == ["savings_account"]
    assert ents.card_types == ["debit_card"]
    assert ents.payment_rails == ["upi"]
    assert ents.dates == ["yesterday"]
    assert ents.product == "home_loan"


@pytest.mark.parametrize("text,issue", [
    ("interest 250%", "rate_implausible"),
    ("for 900 years", "tenure_implausible"),
    ("0 rupees", "amount_not_positive"),
])
def test_entity_validation(text, issue):
    assert issue in extract(text).issues


def test_no_entities_in_plain_text():
    assert extract("hello there").as_dict() == {}


# ------------------------------------------------------------------ calculators
def test_emi_known_value():
    # ₹10 lakh at 9% p.a. for 60 months → ₹20,758.36 (standard reducing-balance EMI)
    assert emi(1_000_000, 9, 60) == pytest.approx(20758.36, abs=0.01)


def test_emi_zero_rate_is_straight_division():
    assert emi(12000, 0, 12) == 1000


def test_fd_maturity_quarterly_compounding():
    # ₹1,00,000 at 7% for 3 years, quarterly: 100000 * (1.0175)^12
    assert fd_maturity(100000, 7, 36) == pytest.approx(123143.9, abs=0.1)
