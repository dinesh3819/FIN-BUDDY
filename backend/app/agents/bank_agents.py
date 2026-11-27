"""Bank operations sub-agents.

The bank simulator is modelled as a back-office with specialist agents, not a
set of screens. Each agent owns one real banking responsibility:

  DocumentVerificationAgent  — back-office KYC checks (clarity, name/DOB match, expiry)
  ComplianceAgent            — legal/AML rules (PAN, nominee, large-cash declaration, age)
  LoanAssessmentAgent        — income/DTI/EMI affordability (a branching LangGraph)
  ScenarioManagerAgent       — the "game director": difficulty, queue mood, event rolls
  (fraud events live in content_bank; the Behavior agent scores reactions)

They return structured verdicts WITH a human explanation, so the simulator can
teach *why* something happens, not just that it did.
"""
import random
from typing import TypedDict

from langgraph.graph import END, StateGraph


# ============================================================ Document agent
def document_agent(doc_type: str, defect: str | None) -> dict:
    """Simulates back-office document verification. `defect` is decided by the
    Scenario Manager; the agent 'discovers' it and reports with confidence."""
    if not defect:
        return {"status": "verified", "reason": "All checks passed.", "confidence": 0.98,
                "correct_action": "accept"}
    catalog = {
        "blurry": ("warning", f"The {doc_type} image is blurry and unreadable.", 0.93, "reupload"),
        "name_mismatch": ("warning", f"The name on the {doc_type} does not match other documents.", 0.96, "clarify"),
        "dob_mismatch": ("warning", f"The date of birth on the {doc_type} is inconsistent.", 0.90, "clarify"),
        "expired": ("rejected", f"The {doc_type} has expired.", 0.99, "reject"),
        "photo_cropped": ("warning", f"The photograph on the {doc_type} is cropped and unclear.", 0.88, "reupload"),
        "signature_missing": ("warning", "The signature specimen is missing.", 0.95, "reupload"),
    }
    status, reason, conf, action = catalog.get(defect, ("warning", "Unusual document.", 0.8, "clarify"))
    return {"status": status, "reason": reason, "confidence": conf, "correct_action": action}


# ============================================================ Compliance agent
def compliance_agent(data: dict) -> dict:
    """Legal-department view: regulatory compliance over customer convenience.
    Returns the compliance decision plus what the customer must do next."""
    findings = []
    amount = float(data.get("deposit_amount") or data.get("cash_amount") or 0)
    if amount >= 50000:
        findings.append({
            "rule": "PAN for large cash", "severity": "action",
            "message": "Cash transactions of ₹50,000 or more require PAN quotation.",
            "correct_action": "provide_pan",
        })
    if amount >= 1000000:  # ₹10 lakh+ triggers extra scrutiny in the sim
        findings.append({
            "rule": "AML large-cash", "severity": "action",
            "message": "Large cash deposits require a source-of-funds declaration (AML).",
            "correct_action": "declare_source",
        })
    if data.get("account_type") in ("savings", "current") and not data.get("pan"):
        findings.append({
            "rule": "KYC PAN", "severity": "warning",
            "message": "PAN is required to complete KYC for this account.",
            "correct_action": "provide_pan",
        })
    if not data.get("nominee"):
        findings.append({
            "rule": "Nomination", "severity": "info",
            "message": "No nominee added. Nomination is optional but strongly recommended.",
            "correct_action": "add_nominee",
        })
    age = int(data.get("age") or 30)
    if age < 18 and data.get("account_type") != "minor":
        findings.append({
            "rule": "Age", "severity": "action",
            "message": "Applicant is a minor — a guardian-operated minor account is required.",
            "correct_action": "switch_minor",
        })
    status = "cleared" if not any(f["severity"] == "action" for f in findings) else "conditions"
    return {"status": status, "findings": findings}


# ============================================================ Loan assessment (LangGraph)
class LoanState(TypedDict, total=False):
    income: float
    rent: float
    existing_emi: float
    other_expenses: float
    credit_score: int
    requested_amount: float
    tenure_years: int
    # computed
    disposable: float
    dti: float
    risk: str
    max_emi: float
    eligible_amount: float
    rate: float
    offers: list
    explanation: str


# Approx EMI factor per lakh for a given annual rate & tenure (simplified, flat-ish).
def _emi_per_lakh(rate: float, years: int) -> float:
    r = rate / 12 / 100
    n = years * 12
    if r == 0:
        return 100000 / n
    factor = (r * (1 + r) ** n) / ((1 + r) ** n - 1)
    return 100000 * factor


def _loan_income(state: LoanState) -> LoanState:
    expenses = state.get("rent", 0) + state.get("existing_emi", 0) + state.get("other_expenses", 0)
    state["disposable"] = max(0.0, state["income"] - expenses)
    # DTI = obligations / income
    obligations = state.get("rent", 0) + state.get("existing_emi", 0)
    state["dti"] = round(obligations / state["income"], 3) if state.get("income") else 1.0
    return state


def _loan_risk(state: LoanState) -> LoanState:
    score = state.get("credit_score", 650)
    dti = state["dti"]
    if score >= 750 and dti < 0.4:
        state["risk"] = "low"
    elif score >= 680 and dti < 0.55:
        state["risk"] = "medium"
    else:
        state["risk"] = "high"
    return state


def _risk_router(state: LoanState) -> str:
    return state["risk"]


def _make_rate(base):
    def node(state: LoanState) -> LoanState:
        state["rate"] = base
        # Bank lets you commit ~50% of disposable income to a new EMI.
        state["max_emi"] = round(state["disposable"] * 0.5, 0)
        tenure = state.get("tenure_years", 5)
        per_lakh = _emi_per_lakh(base, tenure)
        eligible = (state["max_emi"] / per_lakh) * 100000 if per_lakh else 0
        state["eligible_amount"] = round(min(eligible, state.get("requested_amount", eligible)), -3)
        # Build 3 comparable offers over different tenures.
        offers = []
        for t in sorted({max(1, tenure - 2), tenure, tenure + 2}):
            pl = _emi_per_lakh(base, t)
            amt = state["eligible_amount"]
            emi = round(amt / 100000 * pl, 0)
            total = round(emi * t * 12, 0)
            offers.append({"tenure_years": t, "rate": base, "amount": amt,
                           "emi": emi, "total_repayment": total,
                           "total_interest": round(total - amt, 0)})
        state["offers"] = offers
        if state["risk"] == "high" and state["max_emi"] <= 0:
            state["explanation"] = ("Your current obligations already use most of your income, so we "
                                    "cannot responsibly add a new EMI. Reducing existing debt first would help.")
        else:
            state["explanation"] = (
                f"With ₹{int(state['disposable']):,} disposable each month and a "
                f"{state['risk']} risk profile (credit score {state.get('credit_score')}), we can offer up to "
                f"₹{int(state['eligible_amount']):,} at {base}% — capping the EMI near ₹{int(state['max_emi']):,} "
                "so repayment stays affordable.")
        return state
    return node


_loan = StateGraph(LoanState)
_loan.add_node("analyze_income", _loan_income)
_loan.add_node("assess_risk", _loan_risk)
_loan.add_node("rate_low", _make_rate(10.5))
_loan.add_node("rate_medium", _make_rate(13.5))
_loan.add_node("rate_high", _make_rate(17.0))
_loan.set_entry_point("analyze_income")
_loan.add_edge("analyze_income", "assess_risk")
_loan.add_conditional_edges("assess_risk", _risk_router,
                            {"low": "rate_low", "medium": "rate_medium", "high": "rate_high"})
for n in ("rate_low", "rate_medium", "rate_high"):
    _loan.add_edge(n, END)
loan_graph = _loan.compile()


def assess_loan(income, rent, existing_emi, other_expenses, credit_score, requested_amount, tenure_years):
    out = loan_graph.invoke({
        "income": float(income), "rent": float(rent), "existing_emi": float(existing_emi),
        "other_expenses": float(other_expenses), "credit_score": int(credit_score),
        "requested_amount": float(requested_amount), "tenure_years": int(tenure_years),
    })
    return {k: out[k] for k in ("disposable", "dti", "risk", "max_emi", "eligible_amount",
                                "rate", "offers", "explanation")}


# ============================================================ Scenario Manager
class ScenarioManager:
    """The game director. Decides difficulty, branch 'mood', and which optional
    operational/fraud events fire — so no two runs feel identical, but events
    stay realistic and are rolled once at session start (reproducible path)."""

    MOODS = [
        ("morning", "The branch just opened — it's calm and the staff are attentive."),
        ("midday", "It's busy; there's a short queue and the teller is brisk."),
        ("rainy", "Rain has slowed the network a little; some steps may lag."),
    ]

    @staticmethod
    def roll_context(difficulty: str = "easy") -> dict:
        mood, note = random.choice(ScenarioManager.MOODS)
        return {"difficulty": difficulty, "mood": mood, "mood_note": note}

    @staticmethod
    def activate_events(stages: list, difficulty: str) -> list:
        """Return the list of stage ids to include: all core stages, plus each
        optional event stage kept with a difficulty-scaled probability."""
        p = {"easy": 0.5, "medium": 0.7, "hard": 0.9}.get(difficulty, 0.6)
        active = []
        for st in stages:
            if not st.get("optional"):
                active.append(st["id"])
            elif random.random() < p:
                active.append(st["id"])
        return active


# ============================================================ Behavior assessment
# Maps a bank-sim stage category to a learning concept, so wrong reactions
# curate remedial + story lessons via the normal struggle mechanism.
CATEGORY_TO_CONCEPT = {
    "documentation": "kyc",
    "compliance": "banking_basics",
    "fraud": "fraud_awareness",
    "affordability": "loans_emi",
    "process": "banking_basics",
    "deposit": "deposits_withdrawals",
    "interest": "interest",
}


def assess_reaction(category: str, correct: bool, difficulty: str = "easy") -> dict:
    """The Behavior agent's per-action judgement: coins/xp + a short note that
    also seeds the learning loop. Fraud mistakes cost the most (real-world stakes)."""
    weight = {"easy": 1.0, "medium": 1.3, "hard": 1.6}.get(difficulty, 1.0)
    base = {
        "fraud": (40, 20), "compliance": (25, 15), "affordability": (30, 18),
        "documentation": (20, 12), "deposit": (20, 12), "process": (15, 10), "interest": (20, 12),
    }.get(category, (15, 10))
    coins, xp = base
    if correct:
        return {"coins": int(coins * weight), "xp": int(xp * weight),
                "concept": CATEGORY_TO_CONCEPT.get(category), "struggle": False}
    # wrong: penalty; fraud/compliance sting harder
    penalty_mult = 1.5 if category in ("fraud", "compliance") else 1.0
    return {"coins": -int(coins * penalty_mult), "xp": -int(xp * 0.6),
            "concept": CATEGORY_TO_CONCEPT.get(category), "struggle": True}
