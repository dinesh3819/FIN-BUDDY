"""LangGraph agent graphs.

Branching, stateful graphs (not linear chains):

  AssessmentGraph:  profile_analyzer -> question_selector -> (needs_more? loop) -> finalize
  ScoringGraph:     grade -> classify --(tier branch)--> tier-specific recommendation node
  LearningGraph:    context_loader -> struggle_checker --branch--> remedial_planner | standard_planner -> personalize
  PlannerGraph:     goal_analyzer -> affordability --branch--> archetype builders (parallel-ish) -> disclaimer_gate
"""
import random
from typing import TypedDict

from langgraph.graph import END, StateGraph

from ..content import (
    INCOME_BRACKET_MIDPOINTS,
    LESSONS,
    PLAN_ARCHETYPES,
    PLANNER_DISCLAIMER,
    QUESTION_BANK,
    TIER_MODULES,
)
from .llm import complete

NUM_QUESTIONS = 8


# ===================================================================== assessment
class AssessState(TypedDict, total=False):
    profession: str
    income_bracket: str
    income_stability: str
    tags: list
    questions: list
    done: bool


def _profile_analyzer(state: AssessState) -> AssessState:
    tags = {"general"}
    prof = (state.get("profession") or "").lower()
    if "student" in prof:
        tags.add("student")
    elif any(k in prof for k in ("farm", "labour", "labor", "daily", "vendor", "driver")):
        tags.update({"low_income", "unbanked"})
    elif any(k in prof for k in ("business", "shop", "trader", "self")):
        tags.add("business")
    else:
        tags.add("salaried")
    if state.get("income_bracket") in ("<10k", "10k-30k"):
        tags.add("low_income")
    stability = state.get("income_stability", "")
    if stability == "irregular":
        tags.add("irregular_income")
    elif stability == "seasonal":
        tags.add("seasonal")
    state["tags"] = sorted(tags)
    return state


def _question_selector(state: AssessState) -> AssessState:
    tags = set(state["tags"])
    chosen = state.get("questions", [])
    chosen_ids = {q["id"] for q in chosen}
    # rank remaining questions by tag overlap, stable-shuffled for variety
    remaining = [q for q in QUESTION_BANK if q["id"] not in chosen_ids]
    random.shuffle(remaining)
    remaining.sort(key=lambda q: -len(tags & set(q["tags"])))
    if remaining:
        chosen.append(dict(remaining[0]))  # copy: never mutate the shared bank
    state["questions"] = chosen
    state["done"] = len(chosen) >= NUM_QUESTIONS or not remaining
    return state


def _needs_more(state: AssessState) -> str:
    return "finalize" if state["done"] else "select"


def _finalize(state: AssessState) -> AssessState:
    for q in state["questions"]:
        q.pop("tags", None)
    return state


_assess = StateGraph(AssessState)
_assess.add_node("analyze", _profile_analyzer)
_assess.add_node("select", _question_selector)
_assess.add_node("finalize", _finalize)
_assess.set_entry_point("analyze")
_assess.add_edge("analyze", "select")
_assess.add_conditional_edges("select", _needs_more, {"select": "select", "finalize": "finalize"})
_assess.add_edge("finalize", END)
assessment_graph = _assess.compile()


def generate_assessment(profession: str, income_bracket: str, income_stability: str) -> list:
    out = assessment_graph.invoke({
        "profession": profession, "income_bracket": income_bracket,
        "income_stability": income_stability, "questions": [],
    })
    return out["questions"]


# ===================================================================== scoring
class ScoreState(TypedDict, total=False):
    questions: list
    answers: list
    score_pct: float
    tier: str
    recommendation: str


def _grade(state: ScoreState) -> ScoreState:
    total_w = sum(q["weight"] for q in state["questions"]) or 1.0
    got = 0.0
    for q, a in zip(state["questions"], state["answers"], strict=False):
        if a == q["correct"]:
            got += q["weight"]
    state["score_pct"] = round(100.0 * got / total_w, 1)
    return state


def _classify(state: ScoreState) -> ScoreState:
    s = state["score_pct"]
    state["tier"] = "low" if s < 40 else "intermediate" if s < 65 else "advanced" if s < 85 else "expert"
    return state


def _tier_branch(state: ScoreState) -> str:
    return state["tier"]


def _rec(msg: str):
    def node(state: ScoreState) -> ScoreState:
        state["recommendation"] = msg
        return state
    return node


_score = StateGraph(ScoreState)
_score.add_node("grade", _grade)
_score.add_node("classify", _classify)
_score.add_node("rec_low", _rec("Start with Money Foundations: budgeting, saving, and fraud safety."))
_score.add_node("rec_intermediate", _rec("Focus on interest, borrowing safely, and beating inflation."))
_score.add_node("rec_advanced", _rec("Investing foundations unlocked, plus the stock market simulator."))
_score.add_node("rec_expert", _rec("Expert track: market mastery practice and mentoring content."))
_score.set_entry_point("grade")
_score.add_edge("grade", "classify")
_score.add_conditional_edges("classify", _tier_branch,
                             {t: f"rec_{t}" for t in ("low", "intermediate", "advanced", "expert")})
for t in ("low", "intermediate", "advanced", "expert"):
    _score.add_edge(f"rec_{t}", END)
scoring_graph = _score.compile()


def score_assessment(questions: list, answers: list) -> dict:
    out = scoring_graph.invoke({"questions": questions, "answers": answers})
    return {"score": out["score_pct"], "tier": out["tier"], "recommendation": out["recommendation"]}


# ===================================================================== learning plan
class LearnState(TypedDict, total=False):
    tier: str
    language: str
    goals: list
    struggles: list        # [{"concept": str, "attempts": int}]
    modules: list
    reason: str


def _context_loader(state: LearnState) -> LearnState:
    state.setdefault("struggles", [])
    return state


def _struggle_router(state: LearnState) -> str:
    return "remedial" if any(s["attempts"] >= 2 for s in state["struggles"]) else "standard"


def _standard_planner(state: LearnState) -> LearnState:
    tier = state.get("tier") or "low"
    state["modules"] = [dict(m) for m in TIER_MODULES.get(tier, TIER_MODULES["low"])]
    state["reason"] = "standard plan for tier"
    return state


def _remedial_planner(state: LearnState) -> LearnState:
    """Prepend a remedial module targeting the struggled concepts, then the
    standard tier plan. This is the Behavior->Learning feedback loop."""
    _standard_planner(state)
    weak = [s["concept"] for s in state["struggles"] if s["attempts"] >= 2]
    remedial_lessons = [lid for lid, lesson in LESSONS.items() if lesson["concept"] in weak]
    if remedial_lessons:
        state["modules"].insert(0, {
            "id": "m_remedial", "title": "Focus Review (based on your recent attempts)",
            "lessons": remedial_lessons[:3],
        })
        state["reason"] = f"remedial plan targeting: {', '.join(weak[:3])}"
    return state


def _personalize(state: LearnState) -> LearnState:
    """LLM enrichment hook: rewrites module titles around the user's goals
    when a key is configured; otherwise pass-through."""
    goals = state.get("goals") or []
    if goals:
        text = complete(
            "You rename financial-literacy learning modules to connect with a user's goal. "
            "Return one short title per line, same count and order as given. No numbering.",
            f"Goal: {goals[0].get('goal', '')}\nTitles:\n" + "\n".join(m["title"] for m in state["modules"]),
            max_tokens=200,
        )
        if text:
            lines = [line.strip() for line in text.strip().splitlines() if line.strip()]
            if len(lines) == len(state["modules"]):
                for m, title in zip(state["modules"], lines, strict=False):
                    m["title"] = title[:150]
    return state


_learn = StateGraph(LearnState)
_learn.add_node("context", _context_loader)
_learn.add_node("standard", _standard_planner)
_learn.add_node("remedial", _remedial_planner)
_learn.add_node("personalize", _personalize)
_learn.set_entry_point("context")
_learn.add_conditional_edges("context", _struggle_router, {"standard": "standard", "remedial": "remedial"})
_learn.add_edge("standard", "personalize")
_learn.add_edge("remedial", "personalize")
_learn.add_edge("personalize", END)
learning_graph = _learn.compile()


def generate_learning_plan(tier: str, language: str, goals: list, struggles: list) -> dict:
    out = learning_graph.invoke({"tier": tier, "language": language, "goals": goals, "struggles": struggles})
    return {"modules": out["modules"], "reason": out["reason"]}


# ===================================================================== planner (suggestions only)
class PlanState(TypedDict, total=False):
    goals: list
    income_bracket: str
    income_stability: str
    monthly_income: float
    plans: list
    disclaimer: str


def _goal_analyzer(state: PlanState) -> PlanState:
    state["monthly_income"] = float(INCOME_BRACKET_MIDPOINTS.get(state.get("income_bracket", ""), 15000))
    if not state.get("goals"):
        state["goals"] = [{"goal": "Build general financial security", "horizon_years": 3}]
    return state


def _affordability_router(state: PlanState) -> str:
    # Irregular earners get conservative+balanced; stable earners get all three.
    return "two_plans" if state.get("income_stability") in ("irregular", "seasonal") else "three_plans"


def _build_plans(state: PlanState, archetypes: list) -> PlanState:
    income = state["monthly_income"]
    goal = state["goals"][0]
    plans = []
    for key in archetypes:
        a = PLAN_ARCHETYPES[key]
        monthly = int(income * a["save_pct"] / 100)
        emergency = int(income * 0.6 * a["months"])
        steps = [s.format(emergency=f"₹{emergency:,}", months=a["months"],
                          save_pct=a["save_pct"], monthly=f"₹{monthly:,}") for s in a["steps"]]
        plans.append({
            "archetype": key, "title": a["title"], "steps": steps,
            "monthly_target": monthly, "goal": goal.get("goal", ""),
        })
    state["plans"] = plans
    return state


def _two_plans(state: PlanState) -> PlanState:
    return _build_plans(state, ["conservative", "balanced"])


def _three_plans(state: PlanState) -> PlanState:
    return _build_plans(state, ["conservative", "balanced", "growth_oriented"])


def _disclaimer_gate(state: PlanState) -> PlanState:
    state["disclaimer"] = PLANNER_DISCLAIMER
    return state


_plan = StateGraph(PlanState)
_plan.add_node("analyze", _goal_analyzer)
_plan.add_node("two_plans", _two_plans)
_plan.add_node("three_plans", _three_plans)
_plan.add_node("disclaimer_gate", _disclaimer_gate)
_plan.set_entry_point("analyze")
_plan.add_conditional_edges("analyze", _affordability_router,
                            {"two_plans": "two_plans", "three_plans": "three_plans"})
_plan.add_edge("two_plans", "disclaimer_gate")
_plan.add_edge("three_plans", "disclaimer_gate")
_plan.add_edge("disclaimer_gate", END)
planner_graph = _plan.compile()


def generate_plan_suggestions(goals: list, income_bracket: str, income_stability: str) -> dict:
    out = planner_graph.invoke({
        "goals": goals, "income_bracket": income_bracket, "income_stability": income_stability,
    })
    return {"plans": out["plans"], "disclaimer": out["disclaimer"]}
