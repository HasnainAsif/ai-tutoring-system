from typing import List

from langchain_openai import ChatOpenAI
from pydantic import BaseModel

from config import DIAGNOSTIC_MODEL
from graph.state import DiagnosedGap, TutoringState


class DiagnosticOutput(BaseModel):
    diagnosed_gaps: List[DiagnosedGap]
    reasoning: str


def diagnostic_node(state: TutoringState) -> dict:
    """Analyze test results, classify gaps by severity, exclude mastered topics (>=80%)."""
    test_results = state["test_results"]

    # Pre-compute mastery percentages to pass to LLM
    scored = [
        {
            "topic": r["topic"],
            "mastery_percentage": round(r["score"] / r["max_score"] * 100, 1),
        }
        for r in test_results
    ]

    prompt = f"""
You are a diagnostic tutor agent. Given a student's test results, identify learning gaps.

Rules:
- Exclude topics with mastery_percentage >= 80% (student has mastered these)
- Severity: severe if mastery_percentage < 40%, moderate if 40-70%, mild if 70-80%
- Priority: severe=1, moderate=2, mild=3
- Return gaps sorted by priority (ascending), then by mastery_percentage ascending within same priority

Student results:
{scored}

Return all gap topics (mastery_percentage < 80%) with topic, score (mastery_percentage as float), severity, and priority.
"""

    llm = ChatOpenAI(model=DIAGNOSTIC_MODEL).with_structured_output(DiagnosticOutput)
    result: DiagnosticOutput = llm.invoke(prompt)

    reasoning_entry = (
        f"DiagnosticAgent: found {len(result.diagnosed_gaps)} gaps. "
        f"Internal Reasoning: {result.reasoning}"
    )

    return {
        "diagnosed_gaps": result.diagnosed_gaps,
        "reasoning_trace": state["reasoning_trace"] + [reasoning_entry],
    }