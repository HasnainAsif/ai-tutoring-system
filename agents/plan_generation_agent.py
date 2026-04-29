from typing import List

from langchain_openai import ChatOpenAI
from pydantic import BaseModel

from config import PLAN_GENERATION_MODEL
from graph.state import TutoringState


class DailyTask(BaseModel):
    day: str  # "Monday" through "Friday"
    task: str
    resource_url: str
    duration_minutes: int = 45


class WeekPlan(BaseModel):
    week: int
    theme: str # A short descriptive theme; e.g. "Foundations: Algebraic Expressions"
    topics: List[str]
    daily_tasks: List[DailyTask]  # one per weekday
    check_in_questions: List[str]  # minimum 3
    learning_objectives: List[str]


class StudyPlan(BaseModel):
    weeks: List[WeekPlan]


def plan_generation_node(state: TutoringState) -> dict:
    """Generate a 4-week personalized study plan from sequenced topics and sourced resources."""
    sequenced_topics = state["sequenced_topics"]
    sourced_resources = state["sourced_resources"]
    diagnosed_gaps = state["diagnosed_gaps"]

    severity_map = {g["topic"]: g["severity"] for g in diagnosed_gaps}

    topics_info = "\n".join(
        f"- order={t['order']}, topic={t['topic']}, week={t['week_assignment']}, "
        f"hours={t['estimated_hours']}, severity={severity_map.get(t['topic'], 'unknown')}"
        for t in sequenced_topics
    )

    # Group resources by topic for easy reference in the prompt
    resources_by_topic: dict[str, list] = {}
    for r in sourced_resources:
        resources_by_topic.setdefault(r["topic"], []).append(r)

    resources_info = "\n".join(
        f"- topic={topic}: " + ", ".join(f"{r['title']} ({r['url']})" for r in res_list)
        for topic, res_list in resources_by_topic.items()
    )

    prompt = f"""You are a curriculum planning agent for Punjab Text Board (PTB) tutoring.

Build a 4-week personalized study plan using the topics, sequencing, and resources below.

SEQUENCED TOPICS (with week assignment):
{topics_info}

AVAILABLE RESOURCES (free, online):
{resources_info}

RULES:
- Create exactly 4 weeks (week 1 to week 4)
- Week 1: severe gaps (foundational topics)
- Weeks 2-3: moderate gaps
- Week 4: mild gaps or synthesis
- Each week must have:
  - A short descriptive theme (e.g. "Foundations: Algebraic Expressions")
  - List of topics covered that week
  - Daily tasks for Monday through Friday (45 minutes each), each with a real resource_url from the resources above
  - At least 3 check-in questions to test understanding at the end of the week
  - 2-4 clear learning objectives for the week
- If a topic has no resource, use a relevant free URL like https://www.khanacademy.org or https://www.ilmkidunya.com
- Tasks should be specific (e.g. "Watch Khan Academy video on Logarithm Laws and solve 10 practice problems")

Generate the full 4-week plan now.
"""

    llm = ChatOpenAI(model=PLAN_GENERATION_MODEL).with_structured_output(StudyPlan)
    result: StudyPlan = llm.invoke(prompt)

    reasoning_entry = (
        f"PlanGenerationAgent: Generated 4-week plan covering "
        f"{len(sequenced_topics)} topics across {len(result.weeks)} weeks."
    )

    return {
        "study_plan": result.model_dump(), # serialize the Pydantic model to a dict for storage in the graph state
        "reasoning_trace": state["reasoning_trace"] + [reasoning_entry],
    }