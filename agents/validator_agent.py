from typing import List

from langchain_openai import ChatOpenAI
from pydantic import BaseModel

from config import VALIDATOR_MODEL
from graph.state import TutoringState


class ValidationResult(BaseModel):
    is_valid: bool
    score: float  # 0.0 – 1.0
    issues: List[str]
    suggestions: List[str]


def validator_node(state: TutoringState) -> dict:
    """Validate the generated study plan against curriculum and quality rules."""
    study_plan = state["study_plan"]
    diagnosed_gaps = state["diagnosed_gaps"]
    sourced_resources = state["sourced_resources"]

    gap_topics = [g["topic"] for g in diagnosed_gaps]
    resource_topics = [r["topic"] for r in sourced_resources]

    weeks_summary = "\n".join(
        f"  Week {w['week']} ({w['theme']}): topics={w['topics']}, "
        f"daily_tasks={len(w['daily_tasks'])}, check_in_questions={len(w['check_in_questions'])}"
        for w in study_plan.get("weeks", [])
    )

    prompt = f"""You are a curriculum quality validator for a Punjab Text Board (PTB) tutoring system.

Validate this 4-week study plan against the following rules:

RULES:
1. All diagnosed gap topics must appear somewhere in the plan.
2. Difficulty must progress logically — no advanced/synthesis topics in Week 1.
3. Each week must have at least 3 check-in questions.
4. Resources must be present for all gap topics.

DIAGNOSED GAP TOPICS: {gap_topics}
RESOURCE TOPICS AVAILABLE: {resource_topics}

PLAN SUMMARY:
{weeks_summary}

Return:
- is_valid: true only if ALL 4 rules pass
- score: float 0.0–1.0 (fraction of rules that pass)
- issues: list of rule violations found (empty if none)
- suggestions: list of concrete improvements (empty if none)
"""

    llm = ChatOpenAI(model=VALIDATOR_MODEL).with_structured_output(ValidationResult)
    result: ValidationResult = llm.invoke(prompt)

    reasoning_entry = (
        f"ValidatorAgent: is_valid={result.is_valid}, score={result.score:.2f}, "
        f"issues={len(result.issues)}"
    )

    return {
        "validation_result": result.model_dump(), # convert Pydantic model to dict for storage in graph state
        "iteration_count": state.get("iteration_count", 0) + 1,
        "reasoning_trace": state["reasoning_trace"] + [reasoning_entry],
    }