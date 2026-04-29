from typing import List

from langchain_openai import ChatOpenAI
from pydantic import BaseModel

from config import SEQUENCING_MODEL
from graph.state import SequencedTopic, TutoringState


class SequencedTopicItem(BaseModel):
    order: int
    topic: str
    chapter_ref: str
    prerequisites: List[str]  # chapter_refs that must be studied first
    estimated_hours: float
    week_assignment: int  # 1-4
    reasoning: str  # plain-English explanation for this ordering decision


class SequencingOutput(BaseModel):
    sequenced_topics: List[SequencedTopicItem]


def sequencing_node(state: TutoringState) -> dict:
    """Order aligned topics by prerequisites and assign each to a study week."""
    aligned = state["aligned_standards"]
    gaps = state["diagnosed_gaps"]

    # Build severity map for week assignment guidance
    severity_map = {g["topic"]: g["severity"] for g in gaps}

    topics_info = "\n".join(
        f"- topic={std['topic']}, chapter_ref={std['chapter_ref']}, "
        f"prerequisites={std['prerequisite_chapters']}, severity={severity_map.get(std['topic'], 'unknown')}"
        for std in aligned
    )

    prompt = f"""You are a curriculum sequencing agent for Punjab Text Board (PTB).

Order these topics into a 4-week study plan based on prerequisites and severity.

Topics:
{topics_info}

Rules:
- A topic must come after all its prerequisite chapters
- Week 1: severe gaps (mastery <40%) — foundational topics
- Weeks 2-3: moderate gaps (40-70%)
- Week 4: mild gaps (70-80%) or synthesis topics
- Estimate study hours per topic (2-8 hours is typical)
- Write plain-English reasoning for each topic's placement, e.g.
  "We cover Algebraic Expressions before Logarithms because logarithms require algebraic fluency per PTB Class 9 syllabus."

Return topics ordered by `order` (starting at 1), with week_assignment 1-4 and clear reasoning per topic.
"""

    llm = ChatOpenAI(model=SEQUENCING_MODEL).with_structured_output(SequencingOutput)
    result: SequencingOutput = llm.invoke(prompt)

    sequenced_topics: List[SequencedTopic] = [
        SequencedTopic(
            order=item.order,
            topic=item.topic,
            chapter_ref=item.chapter_ref,
            prerequisites=item.prerequisites,
            estimated_hours=item.estimated_hours,
            week_assignment=item.week_assignment,
        )
        for item in result.sequenced_topics
    ]

    per_topic_reasoning = " | ".join(
        f"{item.topic}: {item.reasoning}" for item in result.sequenced_topics
    )
    reasoning_entry = f"SequencingAgent: {per_topic_reasoning}"

    return {
        "sequenced_topics": sequenced_topics,
        "reasoning_trace": state["reasoning_trace"] + [reasoning_entry],
    }
