import operator
from typing import Annotated, Any, Dict, List, Optional, TypedDict

from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages


# Raw test score entered by the tutor for a single topic
class TestResult(TypedDict):
    topic: str
    score: float
    max_score: float


# A topic where the student is weak, classified by severity and ranked for prioritization
class DiagnosedGap(TypedDict):
    topic: str
    score: float
    severity: str  # "severe" (<40%), "moderate" (40-70%), "mild" (70-80%)
    priority: int


# A gap topic matched to its official PTB curriculum chapter with learning outcomes
class AlignedStandard(TypedDict):
    topic: str
    chapter_ref: str  # e.g. PTB.MATH.9.CH3
    chapter_title: str
    learning_outcomes: List[str]
    prerequisite_chapters: List[str]  # chapter_refs that must come first
    subject: str
    ptb_class: int


# A curriculum-aligned topic ordered by prerequisites and assigned to a study week
class SequencedTopic(TypedDict):
    order: int
    topic: str
    chapter_ref: str
    prerequisites: List[str]
    estimated_hours: float
    week_assignment: int  # 1-4


# A free online resource (Khan Academy, ilmkidunya, etc.) found for a specific topic
class SourcedResource(TypedDict):
    topic: str
    title: str
    url: str
    source: str
    resource_type: str


# Full graph state passed between all agents throughout the pipeline
class TutoringState(TypedDict):
    ptb_class: int
    subject: str
    test_results: List[TestResult]
    diagnosed_gaps: List[DiagnosedGap]
    aligned_standards: List[AlignedStandard]
    sequenced_topics: List[SequencedTopic]
    sourced_resources: Annotated[List[SourcedResource], operator.add]  # reducer merges results from parallel resource agents
    study_plan: Dict[str, Any]
    validation_result: Dict[str, Any]
    reasoning_trace: List[str]
    iteration_count: int
    error_message: Optional[str]
    messages: Annotated[List[BaseMessage], add_messages]
